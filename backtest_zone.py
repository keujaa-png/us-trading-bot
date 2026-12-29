"""Backtest de la zone de bruit sur QQQ avec l'historique d'Alpaca (barres 1 min, flux complet). N'envoie aucun ordre.

    python backtest_zone.py [année de début]
Règles de zone_strategy.py, sans levier. Frais : 1 point de base par côté (0,01 %), soit bien plus que l'écart habituel sur QQQ.
"""
import sys
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

import bot_zone as bz
import zone_strategy as zs

FRAIS = 0.0001


def telecharger(debut: int) -> pd.DataFrame:
    _, dc = bz.clients()
    fin = datetime.now(timezone.utc) - bz.RETARD_SIP
    a, lots = datetime(debut, 1, 1, tzinfo=bz.NY), []
    while a < fin:
        b = min(a + timedelta(days=92), fin.astimezone(bz.NY))
        lots.append(bz.minutes(dc, a, b, bz.DataFeed.SIP))
        a = b
        time.sleep(1)
    d = pd.concat(lots)
    return d[~d.index.duplicated()]


def simuler(jours, O, C, V, veille, frais=FRAIS, memoire=zs.MEMOIRE, largeur=1.0):
    n = len(O); ecart = np.abs(C / O[:, None] - 1); r = np.full(n, np.nan); nb = 0; gains = []
    for k in range(memoire, n):
        z = ecart[k - memoire:k].mean(0) * largeur
        haut, bas = max(O[k], veille[k]) * (1 + z), min(O[k], veille[k]) * (1 - z)
        pos, entree, g = 0, 0.0, 0.0
        for m in zs.CONTROLES:
            px = C[k, m - 1]
            c = zs.decider(pos, px, haut[m - 1], bas[m - 1], V[k, m - 1])
            if c != pos:
                if pos:
                    x = pos * (px / entree - 1) - 2 * frais; g += x; gains.append(x)
                if c:
                    entree = px; nb += 1
                pos = c
        if pos:
            x = pos * (C[k, -1] / entree - 1) - 2 * frais; g += x; gains.append(x)
        r[k] = g
    return pd.Series(r, index=pd.to_datetime(jours)).dropna(), nb, np.array(gains)


def ligne(nom, r):
    eq = (1 + r).cumprod(); an = len(r) / 252
    print(f"{nom:28s} {eq.iloc[-1] ** (1 / an) - 1:+7.1%}/an  Sharpe {r.mean() / r.std() * 252 ** .5:+.2f}  perte max {(1 - eq / eq.cummax().clip(lower=1)).max():.0%}")


if __name__ == "__main__":
    d = telecharger(int(sys.argv[1]) if len(sys.argv) > 1 else 2016)
    tous = {j: g.set_index("minute") for j, g in d.groupby("jour")}
    cles = sorted(tous); prec = {j: float(tous[i].close.iloc[-1]) for i, j in zip(cles, cles[1:])}
    ok = [j for j in cles if j in prec and zs.seance(tous[j])]
    O, C, V = [], [], []
    for j in ok:
        g = tous[j].reindex(range(zs.MINUTES)); v = g.volume.fillna(0); tp = ((g.high + g.low + g.close) / 3).fillna(0)
        O.append(float(tous[j].open.iloc[0])); C.append(g.close.ffill().bfill().to_numpy()); V.append(((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy())
    O, C, V = np.array(O), np.array(C), np.array(V); veille = np.array([prec[j] for j in ok])
    print(f"QQQ : {len(ok)} séances complètes, du {ok[0]} au {ok[-1]}")
    r, nb, g = simuler(ok, O, C, V, veille)
    ligne("Zone de bruit", r)
    ligne("  avant publication", r[r.index < "2024-05-15"]); ligne("  après publication", r[r.index >= "2024-05-15"])
    bh = pd.Series(C[:, -1] / veille - 1, index=pd.to_datetime(ok)).loc[r.index]
    ligne("QQQ acheté et gardé", bh)
    print(f"{nb} trades ({nb / len(r) * 252:.0f}/an), {(g > 0).mean():.0%} gagnants, gain moyen {g[g > 0].mean():+.2%}, perte moyenne {g[g <= 0].mean():+.2%}")
    print(f"corrélation avec QQQ {r.corr(bh):+.2f} | sans les 1 % meilleurs jours : {(1 + r.sort_values().iloc[:-max(1, len(r) // 100)]).prod() ** (252 / len(r)) - 1:+.1%}/an")
    t = pd.DataFrame({"zone": (1 + r).groupby(r.index.year).prod() - 1, "QQQ": (1 + bh).groupby(bh.index.year).prod() - 1})
    print(t.map(lambda x: f"{x:+.1%}").to_string())
    print("-- sensibilité")
    for f in (0, 2, 3):
        ligne(f"frais x{f}", simuler(ok, O, C, V, veille, frais=FRAIS * f)[0])
    for m in (7, 30, 60):
        ligne(f"mémoire {m} jours", simuler(ok, O, C, V, veille, memoire=m)[0])
    for l in (0.8, 1.2):
        ligne(f"largeur x{l}", simuler(ok, O, C, V, veille, largeur=l)[0])
