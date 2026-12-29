"""Les trois stratégies ensemble (robot + 95 % zone de bruit + 95 % achat du soir) : achat du soir réaliste, et périodes non couvertes.
Achat du soir : signal au prix de 15h58-15h59, achat au prix de 15h59-16h00, vente à la première minute du lendemain. Aucun ordre envoyé."""
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

import backtest_combine as bc
import backtest_complement as k
import bot_zone as bz

lots, _tel = [], bz.minutes
def garde(*a):
    x = _tel(*a); lots.append(x); return x
bz.minutes = garde
x = k.journalier(); c, o = x["close"], x["open"]; base = bc.robot(c, o); P, R = k.intrajournalier("QQQ"); bz.minutes = _tel
d = pd.concat(lots); d = d[~d.index.duplicated()]; idx = base.index
z = .95 * k.net({"QQQ": P.reindex(idx).fillna(0)}, {"QQQ": R.reindex(idx).fillna(0)}, k.F); bil = c.BIL.pct_change()
lig = []
for j, g in d.groupby("jour"):
    g = g.sort_values("minute")
    if len(g) < 100: continue
    s = g.iloc[:-1]; lig.append((pd.Timestamp(j), float(g.open.iloc[0]), float(s.close.iloc[-1]), float(s.high.max()), float(s.low.min()), float(g.close.iloc[-1])))
m = pd.DataFrame(lig, columns=["j", "ouv", "px", "h", "b", "achat"]).set_index("j"); sig = (m.px - m.b) / (m.h - m.b) < .2
def nuit(f):
    dt = pd.Series(m.index, m.index).diff().dt.days; r = m.ouv / m.achat.shift(1) - 1 - .025 / 360 * dt - bil.reindex(m.index).fillna(0) - 2 * f
    return r.where(sig.shift(1).fillna(False).astype(bool), 0).reindex(idx).fillna(0)
parfait = k.nuit(x, "QQQ", (c.QQQ - x["low"].QQQ) / (x["high"].QQQ - x["low"].QQQ) < .2, bil.fillna(0), k.F).reindex(idx).fillna(0)
f = lambda n, r: print(f"{n:44s} {k.s(r)[0]:+.1%}/an Sharpe {k.s(r)[1]:.2f} perte max {k.s(r)[2]:.1%}")
n = .95 * nuit(k.F); duo = base + z; trio = duo + n
print(f"{idx[0].date()} -> {idx[-1].date()} | nuits {(n != 0).sum()} | meme signal que le test parfait {((n != 0) == (parfait != 0)).mean():.1%}")
f("achat du soir, cours parfaits (100 %)", parfait); f("achat du soir realiste (100 %)", n / .95); f("  frais x2", nuit(2 * k.F)); f("  frais x3", nuit(3 * k.F))
f("robot", base); f("robot + zone", duo); f("robot + zone + soir", trio); f("  zone et soir, frais x2", base + .95 * k.net({"QQQ": P.reindex(idx).fillna(0)}, {"QQQ": R.reindex(idx).fillna(0)}, 2 * k.F) + .95 * nuit(2 * k.F))
M = lambda r: (1 + r).groupby(r.index.to_period("M")).prod() - 1
spy, qqq = c.SPY.pct_change().reindex(idx), c.QQQ.pct_change().reindex(idx); t = pd.DataFrame({"robot": M(base), "zone": M(z), "soir": M(n), "trio": M(trio), "spy": M(spy), "vol": qqq.groupby(qqq.index.to_period("M")).std() * 252 ** .5})
def groupe(titre, cle):
    print("== " + titre)
    for g, y in t.groupby(cle, observed=True):
        print(f"{str(g):30s} {len(y):3d} mois | trio {y.trio.mean():+.1%} par mois, {(y.trio < 0).mean():4.0%} perdants, pire {y.trio.min():+.1%} | robot {y.robot.mean():+.1%} zone {y.zone.mean():+.1%} soir {y.soir.mean():+.1%} | SPY {y.spy.mean():+.1%}")
groupe("SELON LE S&P 500 DU MOIS", pd.cut(t.spy, [-1, -.05, -.02, 0, .02, .05, 1], labels=["1 chute > 5 %", "2 baisse 2 a 5 %", "3 baisse 0 a 2 %", "4 hausse 0 a 2 %", "5 hausse 2 a 5 %", "6 hausse > 5 %"]))
groupe("SELON L'AGITATION DU MOIS", pd.qcut(t.vol, 3, labels=["calme", "moyen", "agite"]))
on = (c.SPY > c.SPY.rolling(200).mean()).reindex(idx).groupby(idx.to_period("M")).mean(); groupe("TENDANCE DE FOND (SPY / moyenne 200 j)", pd.cut(on, [-.1, .01, .99, 1.1], labels=["sous toute le mois", "ca change dans le mois", "au-dessus tout le mois"]))
print(f"== mois perdants : robot {(t.robot < 0).sum()}, duo {(M(duo) < 0).sum()}, trio {(t.trio < 0).sum()} sur {len(t)} ; les trois <= 0 ensemble : {((t.robot < 0) & (t.zone <= 0) & (t.soir <= 0)).sum()}")
print("pires mois du trio :"); print(t.nsmallest(12, "trio").map(lambda v: f"{v:+.1%}").to_string())
e = (1 + trio).cumprod(); dd = e / e.cummax() - 1; ep = (dd == 0).cumsum(); print("creux de plus de 8 % :")
for _, y in dd.groupby(ep):
    if y.min() < -.08: print(f"  {y.index[0].date()} -> {y.index[-1].date()} ({len(y)} seances), creux {y.min():.1%} le {y.idxmin().date()}")
print("pires jours du trio : " + ", ".join(f"{i.date()} {v:+.1%}" for i, v in trio.nsmallest(8).items()))
print("par an :"); print((1 + pd.DataFrame({"robot": base, "zone": z, "soir": n, "trio": trio, "SPY": spy})).groupby(idx.year).prod().sub(1).map(lambda v: f"{v:+.1%}").to_string())
print(f"jours ou aucune des trois ne prend de risque actions : tendance coupee et zone a plat et pas de nuit = {((~(c.SPY > c.SPY.rolling(200).mean()).reindex(idx)) & (z == 0) & (n == 0)).mean():.0%}")
import base64, gzip
print("SERIES " + base64.b64encode(gzip.compress(pd.DataFrame({"robot": base, "zone": z / .95, "soir": n / .95, "SPY": spy}).to_csv(float_format="%.7g").encode())).decode())
