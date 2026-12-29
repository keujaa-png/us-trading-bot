"""Comment augmenter le rendement ? Dual Momentum + tendance (robot actuel) seul, avec la zone de bruit, ou avec marge.

Données Alpaca (2016-2026), même période pour toutes les variantes. N'envoie aucun ordre.
- Robot actuel : règles de base_strategy.py, ordres à l'ouverture du lendemain, 0,05 % de frais.
- Zone de bruit : ajoutée en journée seulement, donc sans intérêts d'emprunt ; 0,01 % de frais par ordre.
- Marge : emprunt au taux de BIL + 2,5 % par an.
"""
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from alpaca.data.timeframe import TimeFrame

import backtest_zone as z
import base_strategy as bs
import bot_zone as bz

FRAIS = 0.0005


def quotidien():
    _, dc = bz.clients()
    tick = sorted(set(bs.SIGNAL_TICKERS + bs.HOLDABLE))
    d = dc.get_stock_bars(bz.StockBarsRequest(symbol_or_symbols=tick, timeframe=TimeFrame.Day, start=datetime(2016, 1, 1, tzinfo=timezone.utc),
                                              end=datetime.now(timezone.utc) - timedelta(days=1), adjustment=bz.Adjustment.ALL, feed=bz.DataFeed.SIP)).df
    c, o = d.close.unstack(0), d.open.unstack(0)
    for x in (c, o):
        x.index = pd.to_datetime(x.index.tz_convert("America/New_York").date)
    ok = c.dropna().index.intersection(o.dropna().index)
    return c.loc[ok], o.loc[ok]


def robot(c, o):
    """Rendements quotidiens du robot actuel."""
    idx = c.index; s = pd.Series(idx, index=idx); iso = idx.isocalendar()
    sem = set(s.groupby([iso.year.values, iso.week.values]).tail(1)); mois = set(s.groupby(idx.to_period("M")).tail(1))
    pos, cash, attente, tend, dm, out = {}, 1.0, None, None, None, {}
    valeur = 1.0
    for i in range(bs.MIN_HISTORY, len(idx)):
        j = idx[i]
        if attente is not None:
            v = cash + sum(q * o.at[j, k] for k, q in pos.items())
            flux = sum(abs(attente.get(k, 0) * v - pos.get(k, 0) * o.at[j, k]) for k in set(attente) | set(pos))
            v -= flux * FRAIS
            pos = {k: w * v / o.at[j, k] for k, w in attente.items()}
            cash = v - sum(q * o.at[j, k] for k, q in pos.items()); attente = None
        v = cash + sum(q * c.at[j, k] for k, q in pos.items())
        if pos:
            out[j] = v / valeur - 1
        valeur = v
        if j in sem or j in mois:
            nt = bs.trend_weights(c, j) if j in sem else tend
            nd = bs.dm_weights(c, j) if j in mois else dm
            if nd is not None and nt is not None and (j in mois or nt != tend):
                attente = bs.merge(nd, nt)
            tend, dm = nt, nd
    return pd.Series(out)


def zone():
    d = z.telecharger(2016); tous = {j: g.set_index("minute") for j, g in d.groupby("jour")}
    cles = sorted(tous); prec = {j: float(tous[i].close.iloc[-1]) for i, j in zip(cles, cles[1:])}
    ok = [j for j in cles if j in prec and z.zs.seance(tous[j])]; O, C, V = [], [], []
    for j in ok:
        g = tous[j].reindex(range(390)); v = g.volume.fillna(0); tp = ((g.high + g.low + g.close) / 3).fillna(0)
        O.append(float(tous[j].open.iloc[0])); C.append(g.close.ffill().bfill().to_numpy())
        V.append(((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy())
    a = (ok, np.array(O), np.array(C), np.array(V), np.array([prec[j] for j in ok]))
    return z.simuler(*a)[0], z.simuler(*a, frais=2 * z.FRAIS)[0]


def m(nom, r):
    eq = (1 + r).cumprod(); an = len(r) / 252; dd = eq / eq.cummax().clip(lower=1) - 1
    a = (1 + r).groupby(r.index.year).prod() - 1
    print(f"{nom:40s} {eq.iloc[-1] ** (1 / an) - 1:+6.1%}/an  Sharpe {r.mean() / r.std() * 252 ** .5:.2f}  perte max {dd.min():.1%}  vol {r.std() * 252 ** .5:.0%}  pire annee {a.min():+.1%} ({a.idxmin()})  annees<0 {(a < 0).sum()}")


if __name__ == "__main__":
    c, o = quotidien(); b = robot(c, o); zo, zo2 = zone()
    i = b.index; zo, zo2 = zo.reindex(i).fillna(0), zo2.reindex(i).fillna(0)
    bil = c.BIL.pct_change().reindex(i).fillna(0); emprunt = bil + 0.025 / 252
    spy = c.SPY.pct_change().reindex(i); qqq = c.QQQ.pct_change().reindex(i)
    print(f"{i[0].date()} -> {i[-1].date()}, {len(i)} seances | correlation robot/zone {b.corr(zo):+.2f}, robot/SPY {b.corr(spy):+.2f}")
    m("S&P 500", spy); m("QQQ", qqq); m("Robot actuel", b); m("Zone de bruit seule", zo)
    for w in (0.25, 0.5, 0.75, 1.0):
        m(f"Robot + {w:.0%} zone", b + w * zo)
    for w in (0.5, 1.0):
        m(f"Robot + {w:.0%} zone, frais zone x2", b + w * zo2)
    for l in (1.25, 1.5, 1.75):
        m(f"Robot a marge x{l}", l * b - (l - 1) * emprunt)
    pires = b.groupby([b.index.year, b.index.quarter]).apply(lambda r: (1 + r).prod() - 1).nsmallest(6)
    print("pires trimestres du robot, et la zone au meme moment :")
    for k, v in pires.items():
        x = zo[(zo.index.year == k[0]) & (zo.index.quarter == k[1])]; print(f"  T{k[1]} {k[0]} robot {v:+.1%} zone {(1 + x).prod() - 1:+.1%}")
    t = pd.DataFrame({"robot": b, "zone": zo, "robot+50%": b + .5 * zo, "robot+100%": b + zo, "SPY": spy})
    print((1 + t).groupby(i.year).prod().sub(1).map(lambda v: f"{v:+.1%}").to_string())
