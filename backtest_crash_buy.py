"""Acheter les crashs sur ETF 3x (type SPXL / TQQQ) après une bougie de volume énorme.

Signal (sur l'indice 1x, SPY ou QQQ) : clôture au moins DD % sous son plus haut d'un an ET volume >= K fois
sa moyenne 50 jours. Achat du 3x à l'ouverture du lendemain, conservation N jours de bourse, sans stop.
Le 3x est reconstitué depuis 2000 (3 x rendement quotidien - financement - frais) pour inclure 2000-2002 et 2008.
"""
import sys

import numpy as np
import pandas as pd
import yfinance as yf


def load():
    raw = yf.download(["SPY", "QQQ", "SPXL", "TQQQ", "^IRX"], start="1999-06-01", auto_adjust=True, progress=False)
    cl, op, vol = raw["Close"], raw["Open"], raw["Volume"]
    rf = (cl["^IRX"] / 100).ffill().fillna(0.02)
    out = {}
    for base, real in (("SPY", "SPXL"), ("QQQ", "TQQQ")):
        c, o, v = cl[base].dropna(), op[base].dropna(), vol[base].dropna()
        drag = (2 * (rf.reindex(c.index) + 0.005) + 0.0095) / 252
        r3 = 3 * c.pct_change().fillna(0) - drag
        c3 = 100 * (1 + r3).cumprod()
        o3 = (c3.shift(1) * (1 + 3 * (o / c.shift(1) - 1))).fillna(c3)
        rr = cl[real].dropna()
        common = rr.index.intersection(c3.index)[1:]
        chk = ((rr[common[-1]] / rr[common[0]]) ** (252 / len(common)) - 1, (c3[common[-1]] / c3[common[0]]) ** (252 / len(common)) - 1)
        out[base] = dict(c=c, o=o, v=v, c3=c3, o3=o3, real=real, chk=chk)
    return out


def signals(d, dd=0.15, k=2.5):
    c, v = d["c"], d["v"]
    drawdown = c / c.rolling(252).max() - 1
    vol_ratio = v / v.rolling(50).mean().shift(1)
    return (drawdown <= -dd) & (vol_ratio >= k), drawdown, vol_ratio


def trades(d, dd=0.15, k=2.5, hold=60, entry_delay=1):
    sig, drawdown, vr = signals(d, dd, k)
    idx, c3, o3, c = d["c"].index, d["c3"], d["o3"], d["c"]
    rows, i, n = [], 252, len(idx)
    while i < n - 1:
        if not sig.iloc[i]:
            i += 1
            continue
        e = i + entry_delay
        x = min(e + hold, n - 1)
        entry = o3.iloc[e]
        path = c3.iloc[e:x + 1] / entry - 1
        rows.append(dict(signal=idx[i].date(), dd_indice=round(drawdown.iloc[i] * 100, 1), vol_x=round(vr.iloc[i], 1),
                         ret3x=round((c3.iloc[x] / entry - 1) * 100, 1), pire_pendant=round(path.min() * 100, 1),
                         ret1x=round((c.iloc[x] / d["o"].iloc[e] - 1) * 100, 1), jours=x - e, ouvert=x == n - 1 and e + hold > n - 1))
        i = x + 1
    return pd.DataFrame(rows)


def summary(t):
    if t.empty:
        return "aucun signal"
    return (f"n={len(t):>2} | gagnants {100 * (t.ret3x > 0).mean():3.0f}% | moyenne {t.ret3x.mean():+6.1f}% | médiane {t.ret3x.median():+6.1f}% | "
            f"pire résultat {t.ret3x.min():+6.1f}% | pire creux en cours de route {t.pire_pendant.min():+6.1f}%")


def baseline(d, hold):
    """Rendement moyen du 3x sur N jours pour un achat un jour quelconque (référence sans signal)."""
    c3 = d["c3"]
    f = (c3.shift(-hold) / c3 - 1).dropna() * 100
    return f.mean(), f.median(), (f > 0).mean() * 100


def main():
    D = load()
    for base, d in D.items():
        print(f"\n================ {base} -> 3x type {d['real']} (validation : réel {d['chk'][0] * 100:.1f}%/an, reconstitué {d['chk'][1] * 100:.1f}%/an) ================")
        t = trades(d)
        print("Règle de référence : indice à -15 % ou pire de son plus haut d'un an, volume >= 2,5x sa moyenne 50 j, achat à l'ouverture suivante, 60 jours.")
        print(t.drop(columns=["ouvert"]).to_string(index=False))
        print("Bilan :", summary(t))
        b = baseline(d, 60)
        print(f"Référence sans signal (achat un jour quelconque, 60 j) : moyenne {b[0]:+.1f}%, médiane {b[1]:+.1f}%, gagnant {b[2]:.0f}%")
        if "--sensitivity" in sys.argv:
            print("\nSensibilité :")
            for dd in (0.10, 0.15, 0.20, 0.30):
                for k in (2.0, 2.5, 3.0):
                    for hold in (20, 60, 120, 250):
                        tt = trades(d, dd, k, hold)
                        print(f"  baisse >= {dd:.0%}, volume >= {k}x, {hold:>3} j : {summary(tt)}")


if __name__ == "__main__":
    main()
