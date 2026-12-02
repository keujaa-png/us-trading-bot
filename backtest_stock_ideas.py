"""Trois stratégies actions sur le S&P 500 historique (prix Yahoo), règles et critères fixés à l'avance.

Usage : python backtest_stock_ideas.py <csv composition historique> <cache OHLCV .pkl>
  Idée 1 : momentum résiduel au marché (mensuel, Top 20, buffer 40)
  Idée 3 : cassure près du plus haut d'un an après contraction de volatilité (quotidien, 15 positions)
  Idée 4 : repli court terme sur les leaders en momentum (quotidien, 10 positions)
Frais 0,10 % par ordre. Cash placé en SHY. Yahoo n'a pas les sociétés radiées : résultats flattés
(biais mesuré : +2,3 %/an sur 2006-2018, +0,9 %/an sur 2019-2026).
"""
import sys

import numpy as np
import pandas as pd
import yfinance as yf

START, OOS = pd.Timestamp("2006-01-03"), pd.Timestamp("2019-01-01")
FEE = 0.0010


def metrics(r):
    eq = (1 + r).cumprod()
    years = max((r.index[-1] - r.index[0]).days / 365.25, 0.01)
    return (eq.iloc[-1] ** (1 / years) - 1) * 100, r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else 0.0, (eq / eq.cummax() - 1).min() * 100


def line(label, r):
    parts = ["%5.2f%% / %.2f / %6.1f%%" % metrics(x) for x in (r, r[r.index < OOS], r[r.index >= OOS])]
    print(f"{label:<46} " + " | ".join(parts))


def load(csv, cache):
    d = pd.read_csv(csv)
    d["date"] = pd.to_datetime(d["date"])
    d = d[d.date >= "2004-01-01"].sort_values("date")
    mdates = d.date.values
    msets = [frozenset(t.strip().replace(".", "-") for t in row.split(",") if t.strip()) for row in d.tickers]
    data = pd.read_pickle(cache)
    cols = sorted(set(data["Close"].columns))
    D = {k: data[k].loc[:, ~data[k].columns.duplicated()].reindex(columns=cols) for k in data}
    idx = D["Close"].index
    pos = np.searchsorted(mdates, idx.values, side="right") - 1
    member = np.zeros((len(idx), len(cols)), dtype=bool)
    col_i = {c: i for i, c in enumerate(cols)}
    for p in np.unique(pos):
        row = np.zeros(len(cols), dtype=bool)
        if p >= 0:
            row[[col_i[t] for t in msets[p] if t in col_i]] = True
        member[pos == p] = row
    D["member"] = pd.DataFrame(member, index=idx, columns=cols)
    ext = yf.download(["SPY", "SHY"], start="2003-06-01", auto_adjust=True, progress=False)["Close"].reindex(idx).ffill()
    return D, ext


# --------------------------------------------------------------------------- Idée 1
def idea1(D, ext, n=20, keep=40, delay=1):
    cl = D["Close"]
    r = cl.pct_change(fill_method=None)
    r = r.mask((r > 1.0) | (r < -0.9))
    spy = ext["SPY"].pct_change()
    cov = r.rolling(252, min_periods=200).cov(spy)
    beta = cov.div(spy.rolling(252).var(), axis=0)
    # fenêtre 12-1 : jours t-251 .. t-21 (231 jours)
    w = 231
    sum_r, sum_m = r.rolling(w, min_periods=180).sum().shift(21), spy.rolling(w).sum().shift(21)
    var_r, var_m = r.rolling(w, min_periods=180).var().shift(21), spy.rolling(w).var().shift(21)
    cov_w = r.rolling(w, min_periods=180).cov(spy).shift(21)
    sum_e = sum_r - beta.mul(sum_m, axis=0)
    var_e = var_r + (beta ** 2).mul(var_m, axis=0) - 2 * beta * cov_w
    score = sum_e / (np.sqrt(var_e.clip(lower=1e-12)) * np.sqrt(w))
    ok = (score > 0) & (cl > cl.rolling(200).mean()) & D["member"] & (cl.notna().rolling(252).sum() >= 252)
    idx = cl.index
    month_ends = [d for d in pd.Series(idx, index=idx).groupby(idx.to_period("M")).tail(1).index if d != idx[-1] and d >= START - pd.Timedelta(days=40)]
    decisions, held = {}, []
    for d in month_ends:
        ranked = list(score.loc[d][ok.loc[d]].sort_values(ascending=False).index)
        kept = [t for t in held if t in ranked[:keep]][:n]
        held = kept + [t for t in ranked[:n] if t not in kept][: n - len(kept)]
        decisions[d] = list(held)
    R, shy = r.fillna(0.0), ext["SHY"].pct_change().fillna(0.0)
    cpos = {c: i for i, c in enumerate(cl.columns)}
    Rv = R.values
    w_s, w_c, pending, out, turn = {}, 1.0, None, [], 0.0
    start_i = idx.searchsorted(START)
    for i in range(start_i, len(idx)):
        d = idx[i]
        ret = sum(wt * Rv[i, cpos[t]] for t, wt in w_s.items()) + w_c * shy.iloc[i]
        tot = 1 + ret
        w_s = {t: wt * (1 + Rv[i, cpos[t]]) / tot for t, wt in w_s.items()}
        w_c = w_c * (1 + shy.iloc[i]) / tot
        if pending is not None and pending[0] == i:
            new = {t: 1.0 / n for t in pending[1]}
            to = sum(abs(new.get(t, 0) - w_s.get(t, 0)) for t in set(new) | set(w_s))
            ret -= to * FEE
            turn += to
            w_s, w_c, pending = new, 1.0 - len(new) / n, None
        if d in decisions:
            pending = (i + delay, decisions[d])
        out.append(ret)
    ser = pd.Series(out, index=idx[start_i:])
    years = (ser.index[-1] - ser.index[0]).days / 365.25
    return ser, turn / years, decisions


# --------------------------------------------------------------------------- moteur quotidien (idées 3 et 4)
def wilder_rsi(close, period):
    d = close.diff()
    g = d.clip(lower=0).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    l = (-d.clip(upper=0)).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    return 100 - 100 / (1 + g / l.replace(0, np.nan))


def atr(D, n):
    c1 = D["Close"].shift(1)
    tr = np.maximum(D["High"] - D["Low"], np.maximum((D["High"] - c1).abs(), (D["Low"] - c1).abs()))
    return tr.ewm(alpha=1 / n, min_periods=n, adjust=False).mean()


def run_engine(D, ext, entry_sig, priority, max_pos, exit_close_sig, stop_fn, max_hold=None):
    """entry_sig / exit_close_sig : matrices booléennes (signal à la clôture, exécution à l'ouverture suivante).
    stop_fn(i, j, pos) -> niveau de stop pour le jour i (ou None). priority : plus grand = prioritaire."""
    O, H, L, C = (D[k].values for k in ("Open", "High", "Low", "Close"))
    idx = D["Close"].index
    shy = ext["SHY"].pct_change().fillna(0.0).values
    E, X, P = entry_sig.values, exit_close_sig.values, priority.values
    start_i = idx.searchsorted(START)
    cash, positions, equity = 1.0, {}, 1.0
    pend_exit, pend_entry = set(), []
    out, expo, trades = [], [], []

    def close_pos(j, price, i, why):
        nonlocal cash
        p = positions.pop(j)
        cash += p["sh"] * price * (1 - FEE)
        trades.append((price * (1 - FEE) / (p["px"] * (1 + FEE)) - 1, i - p["i"], why))

    for i in range(start_i, len(idx)):
        cash *= 1 + shy[i]
        # 1) à l'ouverture : sorties programmées, stops franchis en gap, puis entrées
        for j in list(positions):
            p = positions[j]
            o = O[i, j]
            if np.isnan(o):  # plus de cotation : sortie au dernier cours connu
                close_pos(j, p["last"], i, "radiée")
                continue
            if j in pend_exit:
                close_pos(j, o, i, p.get("why", "signal"))
                continue
            st = stop_fn(i, j, p)
            if st is not None and o <= st:
                close_pos(j, o, i, "stop (gap)")
        pend_exit.clear()
        for j in pend_entry:
            if len(positions) >= max_pos or j in positions or np.isnan(O[i, j]):
                continue
            budget = min(equity / max_pos, cash)
            if budget <= equity * 0.01:
                break
            sh = budget / (O[i, j] * (1 + FEE))
            cash -= budget
            positions[j] = {"sh": sh, "px": O[i, j], "i": i, "hi": O[i, j], "last": O[i, j]}
        pend_entry = []
        # 2) en séance : stops
        for j in list(positions):
            p = positions[j]
            st = stop_fn(i, j, p)
            if st is not None and not np.isnan(L[i, j]) and L[i, j] <= st:
                close_pos(j, min(st, O[i, j]) if p["i"] != i else st, i, "stop")
        # 3) à la clôture : valorisation, signaux pour demain
        val = 0.0
        for j, p in positions.items():
            c = C[i, j]
            if not np.isnan(c):
                p["last"] = c
                p["hi"] = max(p["hi"], c)
            val += p["sh"] * p["last"]
            held = i - p["i"] + 1
            if X[i, j]:
                pend_exit.add(j)
                p["why"] = "signal"
            elif max_hold and held >= max_hold:
                pend_exit.add(j)
                p["why"] = "durée max"
        new_eq = cash + val
        out.append(new_eq / equity - 1)
        expo.append(val / new_eq)
        equity = new_eq
        free = max_pos - (len(positions) - len(pend_exit))
        if free > 0:
            cand = [j for j in np.flatnonzero(E[i]) if j not in positions]
            cand.sort(key=lambda j: -P[i, j] if not np.isnan(P[i, j]) else np.inf)
            pend_entry = cand[:free]
    ser = pd.Series(out, index=idx[start_i:])
    t = pd.DataFrame(trades, columns=["ret", "bars", "why"])
    return ser, pd.Series(expo, index=ser.index), t


def trade_stats(t):
    wins, losses = t.ret[t.ret > 0].sum(), -t.ret[t.ret <= 0].sum()
    return (f"{len(t)} trades | gagnants {100 * (t.ret > 0).mean():.0f}% | moyenne {100 * t.ret.mean():+.2f}% | profit factor {wins / losses:.2f} | "
            f"durée moy. {t.bars.mean():.0f} j | sorties : " + ", ".join(f"{k} {v * 100:.0f}%" for k, v in t.why.value_counts(normalize=True).items()))


def idea3(D, ext):
    C, H = D["Close"], D["High"]
    a10, a50, a14 = atr(D, 10), atr(D, 50), atr(D, 14)
    sig = ((C > C.rolling(200).mean()) & (C >= 0.90 * H.rolling(252).max().shift(1)) & (a10.shift(1) < 0.80 * a50.shift(1))
           & (C > H.rolling(20).max().shift(1)) & D["member"] & (C.notna().rolling(252).sum() >= 252))
    exit_sig = (C < C.rolling(50).mean()) | ~D["member"]
    A = a14.shift(1).values
    stop = lambda i, j, p: p["hi"] - 2.5 * A[i, j] if not np.isnan(A[i, j]) else None
    return run_engine(D, ext, sig, C.pct_change(126, fill_method=None), 15, exit_sig, stop)


def idea4(D, ext):
    C = D["Close"]
    s50, s200 = C.rolling(50).mean(), C.rolling(200).mean()
    r126 = C.pct_change(126, fill_method=None).where(D["member"])
    top100 = r126.rank(axis=1, ascending=False) <= 100
    rng = D["High"] - D["Low"]
    ibs = ((C - D["Low"]) / rng.replace(0, np.nan)).fillna(0.5)
    rsi3 = wilder_rsi(C, 3)
    sig = (C > s50) & (s50 > s200) & top100 & (rsi3 < 25) & (ibs < 0.30) & D["member"] & (C.notna().rolling(252).sum() >= 252)
    exit_sig = C > C.rolling(5).mean()
    stop = lambda i, j, p: p["px"] * 0.90
    return run_engine(D, ext, sig, -rsi3, 10, exit_sig, stop, max_hold=10)


def main():
    D, ext = load(sys.argv[1], sys.argv[2])
    spy = ext["SPY"].pct_change().fillna(0)
    print("CAGR / Sharpe / MaxDD : complet (2006-2026) | 2006-2018 | 2019-2026\n")

    r1, to1, dec = idea1(D, ext)
    spy_r = spy.reindex(r1.index)
    line("SPY Buy & Hold", spy_r)
    print("\n--- Idée 1 : momentum résiduel au marché ---")
    line(f"Top 20, buffer 40 (turnover {to1 * 100:.0f}%/an)", r1)
    f, i_, o = metrics(r1), metrics(r1[r1.index < OOS]), metrics(r1[r1.index >= OOS])
    print(f"   critères : CAGR {f[0]:.1f}% (>=14,0) et OOS {o[0]:.1f}% (>=15,5) : {'OK' if f[0] >= 14 and o[0] >= 15.5 else 'ÉCHEC'} | "
          f"Sharpe {f[1]:.2f} (>=0,80) et OOS {o[1]:.2f} (>=0,85) : {'OK' if f[1] >= 0.8 and o[1] >= 0.85 else 'ÉCHEC'} | "
          f"MaxDD {f[2]:.1f}% (pas pire que -35) : {'OK' if f[2] >= -35 else 'ÉCHEC'}")
    last = max(dec)
    print(f"   portefeuille au {last.date()} : {', '.join(dec[last])}")

    print("\n--- Idée 3 : cassure près du plus haut d'un an + contraction de volatilité ---")
    r3, e3, t3 = idea3(D, ext)
    line(f"15 positions (exposition moy. {e3.mean() * 100:.0f}%)", r3)
    print("   " + trade_stats(t3))
    f, o = metrics(r3), metrics(r3[r3.index >= OOS])
    print(f"   critères : CAGR {f[0]:.1f}% (>=14,5) et OOS {o[0]:.1f}% (>=15,5) : {'OK' if f[0] >= 14.5 and o[0] >= 15.5 else 'ÉCHEC'} | "
          f"Sharpe {f[1]:.2f} (>=0,80) et OOS {o[1]:.2f} (>=0,85) : {'OK' if f[1] >= 0.8 and o[1] >= 0.85 else 'ÉCHEC'} | "
          f"MaxDD {f[2]:.1f}% (pas pire que -30) et exposition {e3.mean() * 100:.0f}% (>=40) : {'OK' if f[2] >= -30 and e3.mean() >= 0.4 else 'ÉCHEC'}")

    print("\n--- Idée 4 : repli court terme sur les leaders en momentum ---")
    r4, e4, t4 = idea4(D, ext)
    line(f"10 positions (exposition moy. {e4.mean() * 100:.0f}%)", r4)
    print("   " + trade_stats(t4))
    f, o = metrics(r4), metrics(r4[r4.index >= OOS])
    pf = t4.ret[t4.ret > 0].sum() / -t4.ret[t4.ret <= 0].sum()
    print(f"   critères : CAGR {f[0]:.1f}% (>=14,5) et OOS {o[0]:.1f}% (>=15,5) : {'OK' if f[0] >= 14.5 and o[0] >= 15.5 else 'ÉCHEC'} | "
          f"Sharpe {f[1]:.2f} (>=0,85) et OOS {o[1]:.2f} (>=0,90) : {'OK' if f[1] >= 0.85 and o[1] >= 0.9 else 'ÉCHEC'} | "
          f"MaxDD {f[2]:.1f}% (pas pire que -25), exposition {e4.mean() * 100:.0f}% (>=35), profit factor {pf:.2f} (>=1,25) : "
          f"{'OK' if f[2] >= -25 and e4.mean() >= 0.35 and pf >= 1.25 else 'ÉCHEC'}")

    yr = pd.DataFrame({k: ((1 + v).groupby(v.index.year).prod() - 1) * 100 for k, v in
                       {"Idée 1": r1, "Idée 3": r3, "Idée 4": r4, "SPY": spy_r}.items()}).round(1)
    print("\nRendements par année :\n" + yr.to_string())


if __name__ == "__main__":
    main()
