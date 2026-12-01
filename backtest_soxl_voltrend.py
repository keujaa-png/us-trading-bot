"""SOXL piloté par la tendance de SOXX + ciblage de volatilité.

- Tendance : Close SOXX > SMA(200) de SOXX (calculée sur le sous-jacent, pas sur SOXL).
- Si tendance OK : poids SOXL = min(1, vol cible / vol réalisée 20 j de SOXL) ; sinon 0 %. Le reste en SHY.
- On ne retouche la position que si l'écart au poids cible dépasse 10 points, ou si la tendance casse.
"""
import sys

import numpy as np
import pandas as pd
import yfinance as yf

FEE_RISKY, FEE_CASH = 0.0010, 0.0005
OOS_SPLIT = "2020-01-01"


def load():
    raw = yf.download(["SOXL", "SOXX", "SHY", "SPY"], start="2009-01-01", auto_adjust=True, progress=False)
    return raw["Open"], raw["Close"]


def metrics(r):
    eq = (1 + r).cumprod()
    years = max((r.index[-1] - r.index[0]).days / 365.25, 0.01)
    cagr = eq.iloc[-1] ** (1 / years) - 1
    dd = (eq / eq.cummax() - 1).min()
    return cagr * 100, r.mean() / r.std() * np.sqrt(252), dd * 100


def simulate(op, cl, target_vol=0.35, sma=200, vol_win=20, band=0.10, model="A", lev_ticker="SOXL", cap=1.0):
    trend = (cl["SOXX"] > cl["SOXX"].rolling(sma).mean())
    vol = cl[lev_ticker].pct_change().rolling(vol_win).std() * np.sqrt(252)
    target = (target_vol / vol).clip(upper=cap).where(trend, 0.0)
    idx = cl.index[cl[lev_ticker].notna() & vol.notna() & cl["SOXX"].rolling(sma).mean().notna()]
    c_l, o_l, c_c, o_c = cl[lev_ticker], op[lev_ticker], cl["SHY"], op["SHY"]
    w, pending, out, ws, n_trades = 0.0, None, [], [], 0
    for i in range(1, len(idx)):
        d, p = idx[i], idx[i - 1]
        cost = 0.0
        if model == "B" and pending is not None:
            # nuit avec l'ancien poids, puis séance avec le nouveau (échange à l'ouverture)
            r_on = w * (o_l[d] / c_l[p] - 1) + (1 - w) * (o_c[d] / c_c[p] - 1)
            w_open = w * (o_l[d] / c_l[p]) / (1 + r_on)
            cost = abs(pending - w_open) * (FEE_RISKY + FEE_CASH)
            r_day = pending * (c_l[d] / o_l[d] - 1) + (1 - pending) * (c_c[d] / o_c[d] - 1)
            r = (1 + r_on) * (1 + r_day) - 1 - cost
            w = pending * (c_l[d] / o_l[d]) / (1 + r_day)
            pending = None
            n_trades += 1
        else:
            r = w * (c_l[d] / c_l[p] - 1) + (1 - w) * (c_c[d] / c_c[p] - 1)
            w = w * (c_l[d] / c_l[p]) / (1 + r) if (1 + r) != 0 else 0.0
        # décision à la clôture du jour d
        tgt = float(target[d])
        if (tgt == 0.0 and w > 0) or abs(tgt - w) > band:
            if model == "A":
                r -= abs(tgt - w) * (FEE_RISKY + FEE_CASH)
                w = tgt
                n_trades += 1
            else:
                pending = tgt
        out.append(r)
        ws.append(w)
    return pd.Series(out, index=idx[1:]), pd.Series(ws, index=idx[1:]), n_trades


def line(label, r):
    oos = pd.Timestamp(OOS_SPLIT)
    parts = ["%5.1f%% / %.2f / %6.1f%%" % metrics(x) for x in (r, r[r.index < oos], r[r.index >= oos])]
    print(f"{label:<46} " + " | ".join(parts))


def main():
    op, cl = load()
    r, w, n = simulate(op, cl)
    years = (r.index[-1] - r.index[0]).days / 365.25
    print(f"Période {r.index[0].date()} -> {r.index[-1].date()} | CAGR / Sharpe / MaxDD : complet | 2010-2019 | 2020-2026")
    for model in ("A", "B"):
        for tv in (0.35, 0.40):
            rr, ww, nn = simulate(op, cl, target_vol=tv, model=model)
            line(f"SOXL vol-trend cible {tv:.0%}, modèle {model} ({nn / years:.0f} ordres/an)", rr)
    for t in ("SOXX", "SPY", "SOXL"):
        line(f"{t} Buy & Hold", cl[t].pct_change().reindex(r.index).fillna(0))
    print(f"\nPoids SOXL moyen {w.mean() * 100:.0f}% | jours investis {100 * (w > 0).mean():.0f}% | poids actuel {w.iloc[-1] * 100:.0f}%")
    yr = pd.DataFrame({k: ((1 + v).groupby(v.index.year).prod() - 1) * 100 for k, v in
                       {"Stratégie": simulate(op, cl, model="B")[0], "SOXX": cl["SOXX"].pct_change().reindex(r.index).fillna(0),
                        "SPY": cl["SPY"].pct_change().reindex(r.index).fillna(0)}.items()}).round(1)
    print("\nRendements par année (cible 35 %, modèle B) :\n" + yr.to_string())

    if "--sensitivity" in sys.argv:
        print("\n--- SENSIBILITÉ (modèle B, ouverture du lendemain) ---")
        for tv in (0.25, 0.35, 0.50, 0.60, 0.80):
            line(f"cible {tv:.0%}", simulate(op, cl, target_vol=tv, model="B")[0])
        for sma in (100, 150, 250):
            line(f"SMA {sma}", simulate(op, cl, sma=sma, model="B")[0])
        for vw in (10, 40, 60):
            line(f"fenêtre de vol {vw} j", simulate(op, cl, vol_win=vw, model="B")[0])
        for band in (0.05, 0.20):
            line(f"bande {band:.0%}", simulate(op, cl, band=band, model="B")[0])
        line("tendance seule (100 % SOXL si tendance)", simulate(op, cl, target_vol=99, model="B")[0])
        line("SOXX 1x avec même règle (cible 35 %)", simulate(op, cl, model="B", lev_ticker="SOXX")[0])


if __name__ == "__main__":
    main()
