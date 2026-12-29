"""Que faire quand Dual Momentum + tendance et la zone de bruit QQQ ne gagnent pas ? N'envoie aucun ordre.

Règles fixées avant de voir les résultats, sans réglage. Référence = robot actuel + 95 % de zone de bruit.
Critères : +1 point/an au total sur CHACUNE des deux moitiés de la période, perte maximale pas pire de plus d'un point,
et toujours utile avec des frais doublés.
Un emprunt de nuit coûte BIL + 2,5 %/an, compté en jours calendaires. Un emprunt de journée ne coûte rien.
"""
import base64
import gzip
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
from alpaca.data.historical import CryptoHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest
from alpaca.data.timeframe import TimeFrame

import backtest_combine as bc
import base_strategy as bs
import bot_zone as bz
import zone_strategy as zs

AUTRES = ["SPY", "IWM", "GLD", "TLT", "USO", "EEM"]          # zone de bruit appliquée telle quelle à d'autres marchés
REFUGES = ["IEF", "GLD", "DBC", "UUP", "BIL"]
TENDANCE = ["TLT", "GLD", "DBC", "UUP", "EEM"]
F = 0.0001


def journalier():
    _, dc = bz.clients()
    t = sorted(set(bs.SIGNAL_TICKERS + bs.HOLDABLE + REFUGES + TENDANCE + ["QQQ", "SPY"]))
    d = dc.get_stock_bars(bz.StockBarsRequest(symbol_or_symbols=t, timeframe=TimeFrame.Day, start=datetime(2016, 1, 1, tzinfo=timezone.utc),
                                              end=datetime.now(timezone.utc) - timedelta(days=1), adjustment=bz.Adjustment.ALL, feed=bz.DataFeed.SIP)).df
    x = {k: d[k].unstack(0) for k in ("open", "high", "low", "close")}
    for v in x.values():
        v.index = pd.to_datetime(v.index.tz_convert("America/New_York").date)
    ok = x["close"].dropna().index.intersection(x["open"].dropna().index)
    return {k: v.loc[ok] for k, v in x.items()}


def intrajournalier(sym):
    """Positions et rendements de la zone de bruit sur les 12 intervalles de 30 min de chaque séance."""
    bz.SYMBOLE = sym
    _, dc = bz.clients(); fin = datetime.now(bz.NY) - bz.RETARD_SIP; a, lots = datetime(2016, 1, 1, tzinfo=bz.NY), []
    while a < fin:
        b = min(a + timedelta(days=92), fin); lots.append(bz.minutes(dc, a, b, bz.DataFeed.SIP)); a = b; time.sleep(0.5)
    d = pd.concat(lots); d = d[~d.index.duplicated()]
    tous = {j: g.set_index("minute") for j, g in d.groupby("jour")}; cles = sorted(tous)
    prec = {j: float(tous[i].close.iloc[-1]) for i, j in zip(cles, cles[1:])}
    seuil = 380 if sym in ("QQQ", "SPY", "IWM", "GLD", "TLT", "USO", "EEM") else 380
    ok = [j for j in cles if j in prec and tous[j].close.notna().sum() >= seuil and 0 in tous[j].index]
    O, C, V = [], [], []
    for j in ok:
        g = tous[j].reindex(range(390)); v = g.volume.fillna(0); tp = ((g.high + g.low + g.close) / 3).fillna(0)
        O.append(float(g.open.iloc[0])); C.append(g.close.ffill().bfill().to_numpy()); V.append(((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy())
    O, C, V = np.array(O), np.array(C), np.array(V); pc = np.array([prec[j] for j in ok]); e = np.abs(C / O[:, None] - 1)
    P, R = np.zeros((len(ok), 12)), np.zeros((len(ok), 12))
    for k in range(14, len(ok)):
        z = e[k - 14:k].mean(0); h, b, pos = max(O[k], pc[k]) * (1 + z), min(O[k], pc[k]) * (1 - z), 0
        for i, m in enumerate(zs.CONTROLES):
            pos = zs.decider(pos, C[k, m - 1], h[m - 1], b[m - 1], V[k, m - 1]); P[k, i] = pos
            R[k, i] = C[k, (m + 29) if i < 11 else 389] / C[k, m - 1] - 1
    i = pd.to_datetime(ok)[14:]
    return pd.DataFrame(P[14:], i), pd.DataFrame(R[14:], i)


def net(W, Rs, frais):
    """Rendement quotidien de poids W[sym] (jour x 12), frais sur chaque variation de poids, à plat le soir."""
    r = 0
    for s, w in W.items():
        x = w.to_numpy(); tour = np.abs(np.diff(np.c_[np.zeros(len(x)), x, np.zeros(len(x))], axis=1)).sum(1)
        r = r + (x * Rs[s].to_numpy()).sum(1) - tour * frais
    return pd.Series(r, index=next(iter(W.values())).index)


def nuit(x, sym, signal, bil, frais):
    """Achat à la clôture si signal, vente à l'ouverture suivante, entièrement emprunté."""
    c, o = x["close"][sym], x["open"][sym]; jours = pd.Series(c.index, c.index).diff().dt.days
    r = o / c.shift(1) - 1 - (0.025 / 360 * jours) - bil - 2 * frais
    return (r * signal.shift(1).fillna(False).astype(float)).fillna(0)


def refuge(c, o):
    """Robot actuel, mais les poches à l'abri (IEF/BIL) vont vers le meilleur de IEF, GLD, DBC, UUP, BIL (moyenne 3/6/12 mois)."""
    dw, tw = bs.dm_weights, bs.trend_weights

    def meilleur(cl, asof):
        k = cl.loc[:asof, REFUGES]; return (sum(k.iloc[-1] / k.iloc[-1 - n] - 1 for n in bs.LOOKBACKS) / 3).idxmax()

    def change(w, cl, asof):
        r = {k: v for k, v in w.items() if k not in ("IEF", "BIL")}; reste = sum(v for k, v in w.items() if k in ("IEF", "BIL"))
        if reste > 0:
            m = meilleur(cl, asof); r[m] = r.get(m, 0) + reste
        return r
    bs.dm_weights = lambda cl, a, l=1.0: change(dw(cl, a), cl, a); bs.trend_weights = lambda cl, a: change(tw(cl, a), cl, a)
    try:
        return bc.robot(c, o)
    finally:
        bs.dm_weights, bs.trend_weights = dw, tw


def tendance_ls(c, frais=0.0005):
    """Suivi de tendance achat/vente sur obligations, or, matières premières, dollar, émergents. Mensuel, risque égal, 10 %/an visés."""
    p = c[TENDANCE]; r = p.pct_change(); sc = sum(p / p.shift(n) - 1 for n in bs.LOOKBACKS); vol = r.rolling(63).std() * 252 ** .5
    w = np.sign(sc) * (0.10 / len(TENDANCE) ** .5) / vol; fin = pd.Series(c.index, c.index).groupby(c.index.to_period("M")).tail(1).index
    w = w.where(w.index.isin(fin)).ffill().shift(1); return ((w * r).sum(axis=1) - w.diff().abs().sum(axis=1) * frais)[w.notna().all(axis=1)]


def btc(frais=0.0025):
    d = CryptoHistoricalDataClient().get_crypto_bars(CryptoBarsRequest(symbol_or_symbols="BTC/USD", timeframe=TimeFrame.Day, start=datetime(2020, 10, 1, tzinfo=timezone.utc))).df.xs("BTC/USD", level=0)
    c = d.close; c.index = pd.to_datetime(c.index.tz_convert("UTC").date); c = c[~c.index.duplicated()].asfreq("D").ffill()
    h, b, pos, P = c.rolling(40).max().shift(1), c.rolling(20).min().shift(1), 0, []
    for j in c.index:
        pos = 1 if c[j] > h[j] else 0 if c[j] < b[j] else pos; P.append(pos)
    P = pd.Series(P, c.index).shift(1).fillna(0); return (P * c.pct_change() - P.diff().abs() * frais).iloc[41:]


def s(r):
    e = (1 + r).cumprod(); return e.iloc[-1] ** (252 / len(r)) - 1, r.mean() / r.std() * 252 ** .5, (e / e.cummax().clip(lower=1) - 1).min()


if __name__ == "__main__":
    x = journalier(); c, o = x["close"], x["open"]; base = bc.robot(c, o)
    Z = {k: intrajournalier(k) for k in ["QQQ"] + AUTRES}
    idx = base.index; P = {k: v[0].reindex(idx).fillna(0) for k, v in Z.items()}; R = {k: v[1].reindex(idx).fillna(0) for k, v in Z.items()}
    zq = net({"QQQ": P["QQQ"]}, R, F); ref = base + .95 * zq; bil = c.BIL.pct_change().reindex(c.index).fillna(0); mi = idx[len(idx) // 2]
    print(f"{idx[0].date()} -> {idx[-1].date()}, {len(idx)} seances, coupure des moities {mi.date()}")
    print("== QUAND LES DEUX NE GAGNENT PAS")
    plat = (P["QQQ"] == 0); print(f"zone QQQ : aucun trade {plat.all(axis=1).mean():.0%} des jours, a plat {plat.to_numpy().mean():.0%} du temps de seance")
    sma = pd.DataFrame({k: c[k] > c[k].rolling(200).mean() for k in ("SPY", "QQQ")}).reindex(idx); print(f"tendance coupee : SPY {1 - sma.SPY.mean():.0%} des jours, QQQ {1 - sma.QQQ.mean():.0%}, les deux {(~sma.SPY & ~sma.QQQ).mean():.0%}")
    M = lambda r: (1 + r).groupby(r.index.to_period("M")).prod() - 1
    mr, mb, mz = M(ref), M(base), M(.95 * zq); mal = mr[mr < 0].index; deux = mr[(mb < 0) & (mz <= 0)].index
    print(f"mois perdants du duo {len(mal)}/{len(mr)}, moyenne {mr[mal].mean():+.1%} ; les deux perdent ensemble {len(deux)} mois")
    print("pires mois du duo : " + ", ".join(f"{k} {v:+.1%} (robot {mb[k]:+.1%}, zone {mz[k]:+.1%})" for k, v in mr.nsmallest(8).items()))

    baisse = c.QQQ < o.QQQ; ibs = (c.QQQ - x["low"].QQQ) / (x["high"].QQQ - x["low"].QQQ) < 0.2
    toujours = pd.Series(True, c.index)

    def panier(f):
        actifs = pd.concat([(P[k] != 0).stack() for k in AUTRES], axis=1).sum(axis=1).unstack().reindex(idx)
        libre = plat.astype(float); W = {k: P[k] * libre * (1 / actifs.clip(lower=1)).clip(upper=.5) * .95 for k in AUTRES}
        return net(W, R, f)
    bt = btc(); btj = (1 + bt).cumprod().reindex(pd.date_range(bt.index[0], idx[-1])).ffill().reindex(idx).pct_change().dropna()
    tl = tendance_ls(c).reindex(idx).fillna(0)
    ajouts = {}                                    # nom : (serie seule, serie ajoutee a la reference, idem frais x2)
    for nom, sig in (("Nuit QQQ, chaque soir", toujours), ("Nuit QQQ apres une seance en baisse", baisse), ("Nuit QQQ apres cloture pres du plus bas", ibs)):
        a, b2 = (nuit(x, "QQQ", sig, bil, f * F).reindex(idx).fillna(0) for f in (1, 2)); ajouts[nom] = (a, a, b2)
    rf = refuge(c, o).reindex(idx).fillna(0); ajouts["Refuge = meilleur de IEF/GLD/DBC/UUP/BIL"] = (rf, rf - base, rf - base)
    for k in AUTRES:
        a = net({k: P[k]}, R, F); w = net({k: P[k] * plat.astype(float) * .95}, R, F); w2 = net({k: P[k] * plat.astype(float) * .95}, R, 2 * F); ajouts[f"Zone {k} quand QQQ est a plat"] = (a, w, w2)
    ajouts["Zone panier (6 marches) quand QQQ est a plat"] = (panier(F), panier(F), panier(2 * F))
    ajouts["20 % du robot vers tendance long/short"] = (tl, .2 * (tl + bil.reindex(idx) - base), .2 * (tl + bil.reindex(idx) - base) - 1e-5)
    ajouts["10 % du robot vers BTC tendance (2021->)"] = (btj, (.1 * (btj - base.reindex(btj.index))).reindex(idx).fillna(0), (.1 * (btj - base.reindex(btj.index))).reindex(idx).fillna(0) - 1e-5)
    A, B = idx < mi, idx >= mi; r0, ra, rb = s(ref), s(ref[A]), s(ref[B])
    print("== REFERENCE robot + 95 % zone : %+.1f%%/an Sharpe %.2f perte max %.1f%% | moitie 1 %+.1f%% | moitie 2 %+.1f%%" % (100 * r0[0], r0[1], 100 * r0[2], 100 * ra[0], 100 * rb[0]))
    print(f"{'':46s} | seule: an, Sharpe, perte | corr duo | mois perdants du duo: moy, % gagnants | avec le duo: an, Sharpe, perte | gain M1, M2 | frais x2")
    for nom, (seule, plus, plus2) in ajouts.items():
        u = s(seule); t = ref + plus; v = s(t); g1, g2 = s(t[A])[0] - ra[0], s(t[B])[0] - rb[0]; g3 = s(ref + plus2)[0] - r0[0]; mm = M(plus).reindex(mal)
        ok = g1 >= .01 and g2 >= .01 and v[2] >= r0[2] - .01 and g3 >= .01
        print(f"{nom:46s} | {u[0]:+6.1%} {u[1]:+.2f} {u[2]:6.1%} | {seule.corr(ref.reindex(seule.index)):+.2f} | {mm.mean():+.2%} {(mm > 0).mean():4.0%} | {v[0]:+6.1%} {v[1]:.2f} {v[2]:6.1%} | {100 * g1:+5.1f} {100 * g2:+5.1f} | {100 * g3:+5.1f} {'<<< PASSE' if ok else ''}")
    print("== PAR ANNEE"); t = pd.DataFrame({"duo": ref, **{n[:26]: a for n, (_, a, _) in ajouts.items()}})
    print((1 + t).groupby(idx.year).prod().sub(1).map(lambda v: f"{v:+.1%}").T.to_string())
    d = pd.DataFrame({"base": base, "zone": zq, **{n: a for n, (_, a, _) in ajouts.items()}}).astype("float32")
    print("SERIES " + base64.b64encode(gzip.compress(d.to_csv(float_format="%.6g").encode())).decode())
