"""Momentum sur actions individuelles du S&P 500 (composition historique point-in-time, prix Yahoo).

Usage : python backtest_stocks.py <csv composition historique> <cache prix .pkl> [--sensitivity]
Le CSV vient du dépôt public github.com/fja05680/sp500
("S&P 500 Historical Components & Changes (Updated).csv").

Règles (fin de mois) :
- Univers : membres du S&P 500 à la date t, avec 252 jours d'historique.
- Score : rendement 12-1 (on saute les 21 derniers jours) / volatilité 252 jours.
- Éligible si rendement 12-1 > 0 et cours > SMA200.
- Top 20 équipondéré ; un titre détenu est gardé tant qu'il reste dans le Top 40.
- Régime : SPY > SMA200, sinon tout en IEF (si IEF bat SHY sur 6 mois) ou SHY.
ATTENTION : Yahoo n'a pas les sociétés radiées -> biais de survivance, mesuré plus bas.
"""
import sys
import time

import numpy as np
import pandas as pd
import yfinance as yf

IS_START, OOS = pd.Timestamp("2006-01-01"), pd.Timestamp("2019-01-01")
EXTRA = ["SPY", "IEF", "SHY", "RSP", "MTUM"]


def load_membership(path):
    d = pd.read_csv(path)
    d["date"] = pd.to_datetime(d["date"])
    d = d[d.date >= "2004-01-01"].sort_values("date")
    return d.date.values, [frozenset(t.strip().replace(".", "-") for t in row.split(",") if t.strip()) for row in d.tickers]


def load_prices(tickers, cache):
    try:
        return pd.read_pickle(cache)
    except Exception:
        pass
    frames, tickers = [], sorted(tickers)
    for i in range(0, len(tickers), 100):
        for _ in range(3):
            try:
                raw = yf.download(tickers[i:i + 100], start="2003-06-01", auto_adjust=True, progress=False, threads=True)
                frames.append(raw["Close"].dropna(axis=1, how="all"))
                break
            except Exception:
                time.sleep(5)
    px = pd.concat(frames, axis=1)
    px = px.loc[:, ~px.columns.duplicated()]
    px.to_pickle(cache)
    return px


def metrics(r):
    eq = (1 + r).cumprod()
    years = max((r.index[-1] - r.index[0]).days / 365.25, 0.01)
    return (eq.iloc[-1] ** (1 / years) - 1) * 100, r.mean() / r.std() * np.sqrt(252), (eq / eq.cummax() - 1).min() * 100


def line(label, r):
    r = r[r.index >= IS_START]
    parts = ["%5.1f%% / %.2f / %6.1f%%" % metrics(x) for x in (r, r[r.index < OOS], r[r.index >= OOS])]
    print(f"{label:<50} " + " | ".join(parts))


class Data:
    def __init__(self, px, ext, mdates, msets):
        self.px, self.ext = px, ext.reindex(px.index).ffill()
        self.idx = px.index
        self.rets = px.pct_change(fill_method=None)
        bad = (self.rets > 1.0) | (self.rets < -0.9)
        self.n_bad = int(bad.sum().sum())
        self.rets = self.rets.mask(bad).fillna(0.0)
        self.sma200 = px.rolling(200).mean()
        self.vol252 = px.pct_change(fill_method=None).rolling(252).std() * np.sqrt(252)
        self.r12_1 = px.shift(21) / px.shift(252) - 1
        self.r12_0 = px / px.shift(252) - 1
        self.spy_up = self.ext["SPY"] > self.ext["SPY"].rolling(200).mean()
        self.ief_better = self.ext["IEF"].pct_change(126) > self.ext["SHY"].pct_change(126)
        self.ext_rets = self.ext.pct_change().fillna(0.0)
        self.mdates, self.msets = mdates, msets
        me = pd.Series(self.idx, index=self.idx).groupby(self.idx.to_period("M")).tail(1).index
        self.month_ends = [d for d in me if d != self.idx[-1]]

    def members(self, d):
        i = np.searchsorted(self.mdates, np.datetime64(d), side="right") - 1
        return self.msets[max(i, 0)]


def simulate(D, n=20, keep=40, vol_adj=True, skip=True, regime=True, fee=0.0010, delay=0, start="2005-12-01", shock=False):
    cols = list(D.px.columns)
    cpos = {c: i for i, c in enumerate(cols)}
    R = D.rets.values
    XR = D.ext_rets
    start_i = D.idx.searchsorted(pd.Timestamp(start))
    mom = D.r12_1 if skip else D.r12_0
    decisions = {}
    held = []
    for d in D.month_ends:
        if d < pd.Timestamp(start):
            continue
        mem = [t for t in D.members(d) if t in cpos]
        m, s200, v, p = mom.loc[d, mem], D.sma200.loc[d, mem], D.vol252.loc[d, mem], D.px.loc[d, mem]
        ok = m.notna() & v.notna() & p.notna() & (m > 0) & (p > s200)
        score = (m / v if vol_adj else m)[ok].sort_values(ascending=False)
        ranked = list(score.index)
        defensive = "IEF" if D.ief_better[d] else "SHY"
        if regime and not D.spy_up[d]:
            held = []
        else:
            kept = [t for t in held if t in ranked[:keep]] if keep else []
            kept = kept[:n]
            held = kept + [t for t in ranked[:n] if t not in kept][: n - len(kept)]
        decisions[d] = (list(held), defensive)

    out, w_s, w_d, dname, pending, turn, shock_i = [], {}, 1.0, "SHY", None, 0.0, 0
    for i in range(start_i + 1, len(D.idx)):
        d = D.idx[i]
        r = sum(w * R[i, cpos[t]] for t, w in w_s.items()) + w_d * XR[dname].iloc[i]
        tot = 1 + r
        w_s = {t: w * (1 + R[i, cpos[t]]) / tot for t, w in w_s.items()}
        w_d = w_d * (1 + XR[dname].iloc[i]) / tot
        if pending is not None and pending[0] == i:
            stocks, defn = pending[1]
            new = {t: 1.0 / n for t in stocks}
            new_d = 1.0 - len(stocks) / n
            to = sum(abs(new.get(t, 0) - w_s.get(t, 0)) for t in set(new) | set(w_s))
            to += abs(new_d - w_d) if defn == dname else (new_d + w_d)
            r -= to * fee
            turn += to
            w_s, w_d, dname, pending = new, new_d, defn, None
            if shock:
                shock_i += 1
                if shock_i % 36 == 0 and stocks:
                    r -= 0.80 / n
        if d in decisions:
            pending = (i + delay, decisions[d]) if delay else None
            if not delay:
                stocks, defn = decisions[d]
                new = {t: 1.0 / n for t in stocks}
                new_d = 1.0 - len(stocks) / n
                to = sum(abs(new.get(t, 0) - w_s.get(t, 0)) for t in set(new) | set(w_s))
                to += abs(new_d - w_d) if defn == dname else (new_d + w_d)
                r -= to * fee
                turn += to
                w_s, w_d, dname = new, new_d, defn
                if shock:
                    shock_i += 1
                    if shock_i % 36 == 0 and stocks:
                        r -= 0.80 / n
        out.append(r)
    ser = pd.Series(out, index=D.idx[start_i + 1:])
    years = (ser.index[-1] - ser.index[0]).days / 365.25
    return ser, turn / years, decisions


def equal_weight_universe(D, start="2005-12-01"):
    """Tous les membres présents dans Yahoo, équipondérés, rééquilibrés chaque mois."""
    rets, cur = [], []
    me = set(D.month_ends)
    cols = set(D.px.columns)
    start_i = D.idx.searchsorted(pd.Timestamp(start))
    for i in range(start_i, len(D.idx)):
        d = D.idx[i]
        if cur:
            rets.append((d, float(D.rets.loc[d, cur].mean())))
        if d in me or not cur:
            cur = [t for t in D.members(d) if t in cols and not np.isnan(D.px.at[d, t])]
    return pd.Series(dict(rets))


def main():
    csv, cache = sys.argv[1], sys.argv[2]
    mdates, msets = load_membership(csv)
    all_t = set().union(*msets)
    px = load_prices(all_t, cache)
    ext = yf.download(EXTRA, start="2003-06-01", auto_adjust=True, progress=False)["Close"]
    D = Data(px, ext, mdates, msets)
    print(f"Tickers historiques : {len(all_t)} | avec prix Yahoo : {px.shape[1]} | rendements journaliers aberrants neutralisés : {D.n_bad}")

    cov = pd.Series({d: np.mean([(t in px.columns and not np.isnan(px.at[d, t])) for t in D.members(d)]) for d in D.month_ends if d >= IS_START})
    print(f"Couverture (membres du S&P 500 présents dans Yahoo) : 2006-2018 {cov[cov.index < OOS].mean() * 100:.0f}% "
          f"(min {cov.min() * 100:.0f}%) | 2019-2026 {cov[cov.index >= OOS].mean() * 100:.0f}%")

    print("\nCAGR / Sharpe / MaxDD : complet (2006-2026) | 2006-2018 | 2019-2026")
    base, to, dec = simulate(D)
    line(f"Momentum Top 20, buffer 40 (turnover {to * 100:.0f}%/an)", base)
    line("  idem, exécution décalée d'un jour", simulate(D, delay=1)[0])
    line("  idem, avec choc -80 % sur 1 titre tous les 3 ans", simulate(D, shock=True)[0])
    spy = D.ext_rets["SPY"].reindex(base.index)
    line("SPY Buy & Hold", spy)
    ew = equal_weight_universe(D).reindex(base.index).fillna(0)
    rsp = D.ext_rets["RSP"].reindex(base.index)
    line("Univers équipondéré (Yahoo, survivants)", ew)
    line("RSP (S&P 500 équipondéré réel)", rsp)
    for lbl, sl in (("2006-2018", (base.index >= IS_START) & (base.index < OOS)), ("2019-2026", base.index >= OOS)):
        print(f"  Biais de survivance mesuré {lbl} : {metrics(ew[sl])[0] - metrics(rsp[sl])[0] - 0.2:+.1f} %/an "
              f"| avance du momentum sur son propre univers : {metrics(base[sl])[0] - metrics(ew[sl])[0]:+.1f} %/an")
    m_idx = base.index[base.index >= "2013-05-01"]
    print("\nDepuis mai 2013 : momentum %.1f%% / %.2f / %.1f%%  |  MTUM %.1f%% / %.2f / %.1f%%  |  SPY %.1f%% / %.2f / %.1f%%" % (
        *metrics(base.reindex(m_idx)), *metrics(D.ext_rets["MTUM"].reindex(m_idx)), *metrics(spy.reindex(m_idx))))

    yr = pd.DataFrame({k: ((1 + v[v.index >= IS_START]).groupby(v[v.index >= IS_START].index.year).prod() - 1) * 100
                       for k, v in {"Momentum": base, "SPY": spy, "Univers EW": ew}.items()}).round(1)
    print("\nRendements par année :\n" + yr.to_string())
    counts = pd.Series([t for s, _ in dec.values() for t in s]).value_counts()
    print("\nTitres les plus souvent détenus (mois) :", ", ".join(f"{t} {c}" for t, c in counts.head(15).items()))
    last_d = max(dec)
    print(f"Portefeuille cible au {last_d.date()} : {', '.join(dec[last_d][0]) or 'défensif (' + dec[last_d][1] + ')'}")

    if "--sensitivity" in sys.argv:
        print("\n--- SENSIBILITÉ ---")
        for label, kw in (("N=15 (buffer 30)", dict(n=15, keep=30)), ("N=30 (buffer 60)", dict(n=30, keep=60)),
                          ("Top 20 strict, sans buffer", dict(keep=0)), ("Score brut (sans ajustement de vol)", dict(vol_adj=False)),
                          ("Sans saut du dernier mois (12-0)", dict(skip=False)), ("Sans filtre de régime SPY", dict(regime=False)),
                          ("Frais 0,05 %", dict(fee=0.0005)), ("Frais 0,15 %", dict(fee=0.0015))):
            s, t, _ = simulate(D, **kw)
            line(f"{label} (turnover {t * 100:.0f}%)", s)


if __name__ == "__main__":
    main()
