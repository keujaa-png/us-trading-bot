"""Deux façons de prendre du levier, comparées à SPY Buy & Hold.

1) Tendance à levier (hebdomadaire) : SPY > SMA200 -> SSO (2x S&P 500) ; QQQ > SMA200 -> QLD (2x Nasdaq-100).
   Sinon la poche passe sur IEF si IEF bat SHY sur 6 mois, sinon SHY. Signaux calculés sur les indices 1x.
2) Dual Momentum sectoriel avec marge 1,5x sur les slots offensifs (coût = taux sans risque + 2,5 %/an).
"""
import sys

import numpy as np
import pandas as pd
import yfinance as yf

import backtest_momentum as dm

FEE = 0.0005
OOS = pd.Timestamp("2019-01-01")
START = "2006-07-03"


def metrics(r):
    eq = (1 + r).cumprod()
    years = max((r.index[-1] - r.index[0]).days / 365.25, 0.01)
    return (eq.iloc[-1] ** (1 / years) - 1) * 100, r.mean() / r.std() * np.sqrt(252), (eq / eq.cummax() - 1).min() * 100, r.std() * np.sqrt(252) * 100


def line(label, r):
    parts = ["%5.1f%% / %.2f / %6.1f%%" % metrics(x)[:3] for x in (r, r[r.index < OOS], r[r.index >= OOS])]
    print(f"{label:<44} " + " | ".join(parts) + f" | vol {metrics(r)[3]:.0f}%")


def simulate_weights(op, cl, decisions, cols, model="A", fee=FEE, start=START):
    """decisions : {date: poids cibles décidés à la clôture de cette date}. Poids dérivants entre deux décisions."""
    idx = cl.index[cl.index >= pd.Timestamp(start)]
    C, O = cl[cols].values, op[cols].values
    pos = {d: i for i, d in enumerate(cl.index)}
    w = np.zeros(len(cols))
    w[cols.index("SHY")] = 1.0
    pending, out, n_trades = None, [], 0
    for d in idx[1:]:
        i = pos[d]
        if model == "B" and pending is not None:
            g_on = O[i] / C[i - 1]
            r_on = float(w @ (g_on - 1))
            w_open = w * g_on / (1 + r_on)
            cost = np.abs(pending - w_open).sum() * fee
            g_day = C[i] / O[i]
            r_day = float(pending @ (g_day - 1))
            r = (1 + r_on) * (1 + r_day) - 1 - cost
            w = pending * g_day / (1 + r_day)
            pending = None
            n_trades += 1
        else:
            g = C[i] / C[i - 1]
            r = float(w @ (g - 1))
            w = w * g / (1 + r)
        if d in decisions:
            tgt = decisions[d]
            if model == "A":
                r -= np.abs(tgt - w).sum() * fee
                w = tgt.copy()
                n_trades += 1
            else:
                pending = tgt.copy()
        out.append(r)
    return pd.Series(out, index=idx[1:]), n_trades


def trend_decisions(cl, pockets, sma=200, freq="W", cols=None):
    """pockets : liste de (indice 1x, ETF à levier). Décisions quand une poche change d'état, ou en fin de mois."""
    idx = cl.index
    if freq == "W":
        evals = set(pd.Series(idx, index=idx).groupby([idx.isocalendar().year.values, idx.isocalendar().week.values]).tail(1).index)
    elif freq == "M":
        evals = set(pd.Series(idx, index=idx).groupby(idx.to_period("M")).tail(1).index)
    else:
        evals = set(idx)
    month_ends = set(pd.Series(idx, index=idx).groupby(idx.to_period("M")).tail(1).index)
    month_ends.discard(idx[-1])
    ief_better = cl["IEF"].pct_change(126) > cl["SHY"].pct_change(126)
    state = {p: "SHY" for p in pockets}
    decisions = {}
    for d in idx:
        changed = False
        if d in evals:
            for base, lev in pockets:
                new = lev if cl[base][d] > SMA[(base, sma)][d] else ("IEF" if ief_better[d] else "SHY")
                if new != state[(base, lev)]:
                    state[(base, lev)], changed = new, True
        if changed or d in month_ends:
            w = np.zeros(len(cols))
            for p in pockets:
                w[cols.index(state[p])] += 1.0 / len(pockets)
            decisions[d] = w
    return decisions


SMA = {}


def run_trend(op, cl):
    cols = ["SSO", "QLD", "SPY", "QQQ", "IEF", "SHY"]
    for base in ("SPY", "QQQ"):
        for n in (150, 200, 250):
            SMA[(base, n)] = cl[base].rolling(n).mean()
    P_SSO, P_QLD = ("SPY", "SSO"), ("QQQ", "QLD")
    ref = cl.index[cl.index >= pd.Timestamp(START)][1:]
    years = (ref[-1] - ref[0]).days / 365.25
    print(f"=== TENDANCE À LEVIER — {ref[0].date()} -> {ref[-1].date()} | CAGR / Sharpe / MaxDD : complet | 2006-2018 | 2019-2026 ===")
    for label, pockets in (("SSO seul", [P_SSO]), ("50 % SSO + 50 % QLD", [P_SSO, P_QLD]), ("QLD seul", [P_QLD])):
        for model in ("A", "B"):
            r, n = simulate_weights(op, cl, trend_decisions(cl, pockets, cols=cols), cols, model)
            line(f"{label}, modèle {model} ({n / years:.0f} ordres/an)", r)
    print("--- références ---")
    bh = lambda t: cl[t].pct_change().reindex(ref).fillna(0)
    for t in ("SPY", "QQQ", "SSO", "QLD"):
        line(f"{t} Buy & Hold", bh(t))
    line("50 % SPY + 50 % QQQ Buy & Hold", 0.5 * bh("SPY") + 0.5 * bh("QQQ"))
    line("Même règle sans levier (SPY/QQQ 1x), modèle B", simulate_weights(op, cl, trend_decisions(cl, [("SPY", "SPY"), ("QQQ", "QQQ")], cols=cols), cols, "B")[0])
    main_r = simulate_weights(op, cl, trend_decisions(cl, [P_SSO, P_QLD], cols=cols), cols, "B")[0]
    sso_r = simulate_weights(op, cl, trend_decisions(cl, [P_SSO], cols=cols), cols, "B")[0]
    yr = pd.DataFrame({k: ((1 + v).groupby(v.index.year).prod() - 1) * 100 for k, v in
                       {"SSO+QLD": main_r, "SSO seul": sso_r, "SPY": bh("SPY"), "QQQ": bh("QQQ")}.items()}).round(1)
    print("\nRendements par année (modèle B) :\n" + yr.to_string())
    if "--sensitivity" in sys.argv:
        print("\n--- SENSIBILITÉ (modèle B) ---")
        for label, pockets in (("SSO seul", [P_SSO]), ("SSO+QLD", [P_SSO, P_QLD])):
            for sma in (150, 200, 250):
                for freq, fl in (("D", "quotidien"), ("W", "hebdo"), ("M", "mensuel")):
                    dec = trend_decisions(cl, pockets, sma, freq, cols)
                    line(f"{label} SMA{sma} {fl}", simulate_weights(op, cl, dec, cols, "B")[0])
    return main_r, sso_r


def run_dm_margin(leverage=1.5, spread=0.025):
    prices = dm.load_prices()
    irx = yf.download("^IRX", start=dm.START_DOWNLOAD, auto_adjust=True, progress=False)["Close"].squeeze()
    rf = (irx / 100).reindex(prices.index).ffill().fillna(0.02)
    rets = prices.pct_change().fillna(0.0)
    scores = sum(prices.pct_change(lb) for lb in dm.LOOKBACKS) / len(dm.LOOKBACKS)
    month_ends = set(prices.groupby(prices.index.to_period("M")).tail(1).index)
    month_ends.discard(prices.index[-1])
    start = max(dm.LOOKBACKS)
    dates = prices.index[start:]

    def lev_target(dt):
        w = dm.target_weights(scores.loc[dt], dm.TOP_N)
        w[dm.OFFENSIVE] *= leverage
        return w

    nav, V = 1.0, lev_target(prices.index[start - 1]) * 1.0
    out, gross_exp = [], []
    for dt in dates:
        debt = max(V.sum() - nav, 0.0) * (1 + (rf[dt] + spread) / 252)
        V = V * (1 + rets.loc[dt, dm.TRADABLE])
        new_nav = V.sum() - debt
        if dt in month_ends:
            tgt = lev_target(dt) * new_nav
            new_nav -= float((tgt - V).abs().sum()) * dm.FEE_RATE
            V = lev_target(dt) * new_nav
        out.append(new_nav / nav - 1)
        gross_exp.append(V.sum() / new_nav)
        nav = new_nav
    return pd.Series(out, index=dates), pd.Series(gross_exp, index=dates), prices


def main():
    raw = yf.download(["SSO", "QLD", "SPY", "QQQ", "IEF", "SHY"], start="2005-01-01", auto_adjust=True, progress=False)
    op, cl = raw["Open"].dropna(), raw["Close"].dropna()
    op = op.reindex(cl.index)
    main_r, sso_r = run_trend(op, cl)

    print("\n=== DUAL MOMENTUM SECTORIEL AVEC MARGE — CAGR / Sharpe / MaxDD : complet | 2005-2018 | 2019-2026 ===")
    for lev in (1.0, 1.5, 2.0):
        r, ge, prices = run_dm_margin(lev)
        line(f"DM sectoriel levier {lev:.1f}x (exposition moy. {ge.mean():.2f})", r)
    line("SPY Buy & Hold (même période)", prices["SPY"].pct_change().reindex(r.index).fillna(0))
    r15 = run_dm_margin(1.5)[0]
    common = r15.index.intersection(main_r.index)
    print("\n--- Même période pour tout (depuis juillet 2006) ---")
    line("DM sectoriel 1,5x", r15.reindex(common))
    line("SSO + QLD tendance (modèle B)", main_r.reindex(common))
    line("SSO seul tendance (modèle B)", sso_r.reindex(common))
    line("50 % DM 1,5x + 50 % SSO/QLD tendance", 0.5 * r15.reindex(common) + 0.5 * main_r.reindex(common))
    line("SPY Buy & Hold", cl["SPY"].pct_change().reindex(common).fillna(0))
    print(f"Corrélation DM 1,5x / SSO+QLD tendance : {r15.reindex(common).corr(main_r.reindex(common)):.2f}")

    series = {
        "50 % DM 1,5x + 50 % SSO/QLD tendance": 0.5 * r15.reindex(common) + 0.5 * main_r.reindex(common),
        "DM sectoriel 1,5x": r15.reindex(common),
        "SSO + QLD tendance": main_r.reindex(common),
        "SPY Buy & Hold": cl["SPY"].pct_change().reindex(common).fillna(0),
    }
    yr = pd.DataFrame({k: ((1 + v).groupby(v.index.year).prod() - 1) * 100 for k, v in series.items()}).round(1)
    yr.columns = ["Combiné", "DM 1,5x", "SSO+QLD", "SPY"]
    print("\nRendements par année :\n" + yr.to_string())

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    for k, v in series.items():
        eq = 100 * (1 + v).cumprod()
        ax1.plot(eq.index, eq, label=k, linewidth=2.0 if k.startswith("50") else 1.2, alpha=1.0 if k.startswith("50") or k.startswith("SPY") else 0.6)
        if k.startswith("50") or k.startswith("SPY"):
            ax2.plot(eq.index, (eq / eq.cummax() - 1) * 100, label=k, linewidth=1.1)
    ax1.axvline(OOS, color="red", linestyle="--", alpha=0.6, label="Début Out-of-Sample")
    ax1.set_yscale("log")
    ax1.set_title("Stratégies à levier vs SPY (base 100, échelle log, frais et financement inclus)")
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax2.set_ylabel("Drawdown (%)")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("backtest_leverage.png", dpi=150)
    print("\nGraphique sauvegardé dans : backtest_leverage.png")


if __name__ == "__main__":
    main()
