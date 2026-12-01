"""Backtest « local bottoms / local tops » sur SOXL (données journalières OHLC).

Signaux (calculés à la clôture, sans look-ahead) :
- LOCAL BOTTOM (long SOXL) : RSI2 < 10, IBS < 0.25, Close < EMA10 - 0.5 * ATR14
- LOCAL TOP (short SOXL ou long SOXS) : Close < SMA200, RSI2 > 85, IBS > 0.75, Close > EMA10
Sorties : stop à 1.5 x ATR14 d'entrée (gaps exécutés à l'ouverture), retour à la SMA5, ou 5 jours max.
Taille : w = min(25 %, 1 % / ATR14_pct) du capital.
"""
import numpy as np
import pandas as pd
import yfinance as yf

FEE = 0.0010          # 0,10 % par jambe (ETF x3 en période agitée)
BORROW = 0.05         # 5 %/an de frais d'emprunt pour le short direct
STOP_ATR = 1.5
MAX_HOLD = 5
W_CAP, RISK_UNIT = 0.25, 0.01
OOS_SPLIT = "2020-01-01"


def wilder_rsi(close, period=2):
    d = close.diff()
    g = d.clip(lower=0).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    l = (-d.clip(upper=0)).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    return (100 - 100 / (1 + g / l.replace(0, np.nan))).fillna(100.0)


def indicators(df):
    o = df.copy()
    c = o["Close"]
    tr = pd.concat([o["High"] - o["Low"], (o["High"] - c.shift()).abs(), (o["Low"] - c.shift()).abs()], axis=1).max(axis=1)
    o["ATR"] = tr.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    o["ATR_pct"] = o["ATR"] / c
    o["SMA5"] = c.rolling(5).mean()
    o["EMA10"] = c.ewm(span=10, adjust=False, min_periods=10).mean()
    o["SMA200"] = c.rolling(200).mean()
    o["RSI2"] = wilder_rsi(c, 2)
    rng = o["High"] - o["Low"]
    o["IBS"] = ((c - o["Low"]) / rng.replace(0, np.nan)).fillna(0.5)
    return o


def load(ticker):
    d = yf.download(ticker, start="2010-01-01", auto_adjust=True, progress=False)
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = d.columns.get_level_values(0)
    return indicators(d[["Open", "High", "Low", "Close"]].dropna())


def simulate(sig, tp, px, side, model="A", borrow=0.0):
    """sig / tp : booléens alignés sur px.index. side = +1 (achat) ou -1 (short). Renvoie la liste des trades."""
    O, H, L, C = (px[k].values for k in ("Open", "High", "Low", "Close"))
    atr, atr_pct, idx = px["ATR"].values, px["ATR_pct"].values, px.index
    n, trades, i = len(px), [], 0
    while i < n - 1:
        if not sig[i] or np.isnan(atr[i]):
            i += 1
            continue
        if model == "A":
            entry_day, entry = i, C[i]
            k = i + 1
        else:  # B : entrée à l'ouverture du lendemain
            entry_day, entry = i + 1, O[i + 1]
            k = i + 1
        stop = entry - side * STOP_ATR * atr[i]
        w = min(W_CAP, RISK_UNIT / atr_pct[i])
        exit_px = exit_day = reason = None
        while k < n:
            hit_gap = (O[k] <= stop) if side == 1 else (O[k] >= stop)
            hit_intraday = (L[k] <= stop) if side == 1 else (H[k] >= stop)
            if hit_gap and k > entry_day:
                exit_px, exit_day, reason = O[k], k, "stop (gap)"
            elif hit_intraday:
                exit_px, exit_day, reason = stop, k, "stop"
            else:
                held = k - entry_day + (1 if model == "B" else 0)
                why = "retour SMA5" if tp[k] else ("5 jours" if held >= MAX_HOLD else None)
                if why:
                    if model == "A" or k + 1 >= n:
                        exit_px, exit_day, reason = C[k], k, why
                    else:
                        exit_px, exit_day, reason = O[k + 1], k + 1, why
            if reason:
                break
            k += 1
        if reason is None:  # trade encore ouvert en fin d'historique
            exit_px, exit_day, reason = C[n - 1], n - 1, "ouvert"
        days = (idx[exit_day] - idx[entry_day]).days
        ret = side * (exit_px / entry - 1) - 2 * FEE - borrow * days / 365
        trades.append({
            "signal": idx[i], "entry": idx[entry_day], "exit": idx[exit_day], "ret": ret, "w": w,
            "R": ret / (STOP_ATR * atr_pct[i]), "bars": exit_day - entry_day, "reason": reason,
        })
        i = exit_day if model == "B" else exit_day + 1
    return pd.DataFrame(trades)


def stats(t, label):
    if t.empty:
        print(f"{label:<44} aucun trade")
        return
    wins, losses = t.ret[t.ret > 0].sum(), -t.ret[t.ret <= 0].sum()
    pf = wins / losses if losses > 0 else float("inf")
    contrib = (t.w * t.ret)
    eq = (1 + contrib).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    stops = t.reason.str.startswith("stop").mean() * 100
    print(f"{label:<44} n={len(t):>3} | gagnants {100 * (t.ret > 0).mean():4.0f}% | moy {100 * t.ret.mean():+6.2f}% "
          f"({t.R.mean():+.2f}R) | PF {pf:4.2f} | pire {100 * t.ret.min():+6.1f}% | stops {stops:3.0f}% | "
          f"durée {t.bars.mean():.1f}j | capital {100 * (eq.iloc[-1] - 1):+6.1f}% (DD {100 * dd:5.1f}%)")


def split_report(t, label):
    stats(t, label)
    if t.empty:
        return
    oos = pd.Timestamp(OOS_SPLIT)
    stats(t[t.signal < oos], "    In-Sample (2010-2019)")
    stats(t[t.signal >= oos], "    Out-of-Sample (2020-2026)")


def main():
    soxl, soxs = load("SOXL"), load("SOXS")
    soxs = soxs.reindex(soxl.index).ffill()
    s = soxl
    bottom = ((s.RSI2 < 10) & (s.IBS < 0.25) & (s.Close < s.EMA10 - 0.5 * s.ATR)).values
    top_raw = ((s.RSI2 > 85) & (s.IBS > 0.75) & (s.Close > s.EMA10)).values
    below = (s.Close < s.SMA200).values
    above = (s.Close > s.SMA200).values
    tp_long = (s.Close > s.SMA5).values
    tp_short = (s.Close < s.SMA5).values

    print(f"SOXL {s.index[0].date()} -> {s.index[-1].date()} | frais {FEE * 100:.2f}%/jambe | borrow short {BORROW * 100:.0f}%/an")
    print(f"Signaux bruts : {bottom.sum()} local bottoms, {(top_raw & below).sum()} local tops sous SMA200, {top_raw.sum()} tops sans filtre")
    print("Colonne 'capital' = effet cumulé sur le capital total avec la taille de position prévue (hors rémunération du cash)\n")

    legs = {}
    for model, name in (("A", "MODÈLE A — exécution à la clôture du signal"), ("B", "MODÈLE B — exécution à l'ouverture du lendemain")):
        print(f"===== {name} =====")
        legs[model] = {
            "long": simulate(bottom, tp_long, soxl, +1, model),
            "long_up": simulate(bottom & above, tp_long, soxl, +1, model),
            "long_dn": simulate(bottom & below, tp_long, soxl, +1, model),
            "short": simulate(top_raw & below, tp_short, soxl, -1, model, BORROW),
            "soxs": simulate(top_raw & below, tp_short, soxs, +1, model),
            "short_nofilter": simulate(top_raw, tp_short, soxl, -1, model, BORROW),
        }
        L = legs[model]
        split_report(L["long"], "LONG local bottoms (tous régimes)")
        stats(L["long_up"], "  dont Close > SMA200")
        stats(L["long_dn"], "  dont Close < SMA200")
        split_report(L["short"], "SHORT SOXL local tops (< SMA200)")
        split_report(L["soxs"], "ACHAT SOXS local tops (< SMA200)")
        stats(L["short_nofilter"], "SHORT SOXL sans filtre SMA200")
        print()

    # Répartition des sorties + années de forte volatilité (modèle A)
    L = legs["A"]
    for key, label in (("long", "LONG"), ("soxs", "ACHAT SOXS"), ("short", "SHORT SOXL")):
        t = L[key]
        print(f"Sorties {label:<11}: " + ", ".join(f"{r} {100 * v:.0f}%" for r, v in t.reason.value_counts(normalize=True).items()))
    print("\nEffet sur le capital par année (modèle A, long + achat SOXS, en % du capital) :")
    combo = pd.concat([L["long"].assign(leg="long"), L["soxs"].assign(leg="soxs")]).sort_values("exit")
    by_year = (combo.w * combo.ret).groupby([combo.exit.dt.year, combo.leg]).sum().unstack(fill_value=0) * 100
    by_year["total"] = by_year.sum(axis=1)
    print(by_year.round(2).to_string())
    eq = (1 + combo.w * combo.ret).cumprod()
    years = (s.index[-1] - s.index[200]).days / 365.25
    print(f"\nCombiné (long + achat SOXS), modèle A : capital {100 * (eq.iloc[-1] - 1):+.1f}% sur {years:.1f} ans "
          f"= {100 * (eq.iloc[-1] ** (1 / years) - 1):.2f}%/an, DD {100 * (eq / eq.cummax() - 1).min():.1f}% (aux sorties de trade)")
    bh = s.Close.iloc[-1] / s.Close.iloc[200]
    print(f"SOXL Buy & Hold sur la même période : {100 * (bh ** (1 / years) - 1):.1f}%/an, "
          f"DD {100 * (s.Close / s.Close.cummax() - 1).min():.0f}%")

    print("\nDerniers trades (modèle A) :")
    print(combo.tail(8)[["leg", "entry", "exit", "ret", "w", "reason"]].assign(ret=lambda d: (d.ret * 100).round(1), w=lambda d: (d.w * 100).round(1)).to_string(index=False))
    last = s.iloc[-1]
    print(f"\nÉtat au {s.index[-1].date()} : Close {last.Close:.2f} | RSI2 {last.RSI2:.0f} | IBS {last.IBS:.2f} | EMA10 {last.EMA10:.2f} | "
          f"SMA5 {last.SMA5:.2f} | SMA200 {last.SMA200:.2f} | ATR14 {100 * last.ATR_pct:.1f}% -> taille {100 * min(W_CAP, RISK_UNIT / last.ATR_pct):.1f}% | "
          f"signal bottom={bool(bottom[-1])} top={bool(top_raw[-1] and below[-1])}")


if __name__ == "__main__":
    main()
