"""BTC, ETH, SOL : long en hausse, short en chute, range quand ça stagne ? N'envoie aucun ordre.

Règles fixées avant de voir les résultats, réglages standards (aucune optimisation).
Prix Binance (30 min, UTC). Frais 0,07 % par côté (0,045 % de commission + 0,025 % de glissement).
Financement : taux réels des contrats perpétuels Binance, 0,01 % / 8 h avant leur existence. Une position décidée à la clôture d'une bougie
gagne à partir de la bougie suivante. Taille : 25 % de volatilité annuelle visée par actif (écart-type 90 j), 2x au plus ; un tiers par actif.
Critères : Sharpe >= 0,8 sur CHACUNE des deux moitiés, gagnant sur les 3 actifs, et toujours positif sur chaque moitié avec des frais doublés.
"""
import base64
import gzip
import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

A = {"BTC": "2017-08", "ETH": "2017-08", "SOL": "2020-08"}; FRAIS = 0.0007; URL = "https://data.binance.vision/data/"
FEN = [5, 10, 20, 30, 60, 90, 150, 250, 360]; S = requests.Session()


def zipcsv(chemin):
    for _ in range(4):
        r = S.get(URL + chemin, timeout=60)
        if r.status_code == 404: return None
        if r.ok:
            z = zipfile.ZipFile(io.BytesIO(r.content)); return pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
    raise RuntimeError(chemin)


def telecharger(a, debut):
    s = a + "USDT"; mois = [str(m) for m in pd.period_range(debut, pd.Timestamp.now(), freq="M")]; mc = mois[-1]
    jours = [str(d.date()) for d in pd.date_range(mc + "-01", pd.Timestamp.now() - pd.Timedelta(days=1))]
    ch = [f"spot/monthly/klines/{s}/30m/{s}-30m-{m}.zip" for m in mois[:-1]] + [f"spot/daily/klines/{s}/30m/{s}-30m-{d}.zip" for d in jours]
    with ThreadPoolExecutor(12) as ex:
        k = [x for x in ex.map(zipcsv, ch) if x is not None]; f = [x for x in ex.map(zipcsv, [f"futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip" for m in mois]) if x is not None]
    k = pd.concat(k)[[0, 1, 2, 3, 4, 5]].apply(pd.to_numeric, errors="coerce").dropna(); k.columns = list("tohlcv"); k["t"] = np.where(k.t > 1e14, k.t / 1000, k.t)
    k.index = pd.to_datetime(k.t.astype("int64"), unit="ms"); k = k[~k.index.duplicated()].sort_index().drop(columns="t")
    f = pd.concat(f)[[0, 2]].apply(pd.to_numeric, errors="coerce").dropna(); f = pd.Series(f[2].to_numpy(), pd.to_datetime(f[0].astype("int64"), unit="ms").dt.floor("h")); return k, f[~f.index.duplicated()].sort_index()


def agr(k, r): return k.resample(r).agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()


def adx(d, n=14):
    up, dn = d.h.diff(), -d.l.diff(); tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1); w = lambda x: x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    p, m = 100 * w(up.where((up > dn) & (up > 0), 0)) / w(tr), 100 * w(dn.where((dn > up) & (dn > 0), 0)) / w(tr); return w(100 * (p - m).abs() / (p + m))


def rsi(c, n=2):
    x = c.diff(); a, b = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 * a / (a + b)


def donchian(c, sens):
    """Moyenne de 9 modèles : entrée au plus haut de n jours, stop suiveur au milieu du canal (sens = -1 : miroir)."""
    x = c if sens > 0 else 1 / c; out = np.zeros(len(x))
    for n in FEN:
        h, l = x.rolling(n).max().to_numpy(), x.rolling(n).min().to_numpy(); mid = (h + l) / 2; pos, stop = 0, 0.0; v = x.to_numpy()
        for i in range(len(v)):
            if np.isnan(h[i]): continue
            if pos:
                stop = max(stop, mid[i])
                if v[i] <= stop: pos = 0
            elif v[i] >= h[i]: pos, stop = 1, mid[i]
            out[i] += pos
    return pd.Series(sens * out / len(FEN), c.index)


def range_boll(b, chop, n=20, e=2.0, s=3.0):
    """Contre les excès : vend au-dessus de la bande, achète en dessous, sort à la moyenne, coupe à 3 écarts-types ou si le marché ne stagne plus."""
    m, sd = b.c.rolling(n).mean(), b.c.rolling(n).std(); z = ((b.c - m) / sd).to_numpy(); ok = chop.reindex(b.index, method="ffill").fillna(False).to_numpy(bool); pos, out, bloc = 0, np.zeros(len(b)), 0
    for i in range(len(z)):
        if np.isnan(z[i]): continue
        if pos and (pos * z[i] >= 0 or abs(z[i]) >= s or not ok[i]): bloc = np.sign(z[i]) if abs(z[i]) >= s else 0; pos = 0
        if bloc and bloc * z[i] <= 0: bloc = 0
        if not pos and ok[i] and not bloc and e <= abs(z[i]) < s: pos = -int(np.sign(z[i]))
        out[i] = pos
    return pd.Series(out, b.index)


def range_boite(d, chop, n=20):
    """Boîte de 20 jours : achète dans le bas, vend dans le haut, sort au milieu ou si la boîte casse."""
    h, l = d.h.rolling(n).max().shift(1), d.l.rolling(n).min().shift(1); p = ((d.c - l) / (h - l)).to_numpy(); ok = chop.to_numpy(bool); pos, out = 0, np.zeros(len(d))
    for i in range(len(p)):
        if np.isnan(p[i]): continue
        if pos > 0 and (p[i] >= .5 or p[i] < 0) or pos < 0 and (p[i] <= .5 or p[i] > 1): pos = 0
        if not pos and ok[i]: pos = 1 if 0 <= p[i] <= .1 else -1 if .9 <= p[i] <= 1 else 0
        out[i] = pos
    return pd.Series(out, d.index)


def range_rsi(d, chop):
    r = rsi(d.c).to_numpy(); ok = chop.to_numpy(bool); pos, out = 0, np.zeros(len(d))
    for i in range(20, len(r)):
        if pos > 0 and r[i] >= 50 or pos < 0 and r[i] <= 50: pos = 0
        if not pos and ok[i]: pos = 1 if r[i] < 10 else -1 if r[i] > 90 else 0
        out[i] = pos
    return pd.Series(out, d.index)


def zone(k):
    """Zone de bruit de QQQ, journée UTC, contrôles toutes les 30 min, à plat à minuit."""
    j = k.index.normalize(); n = j.map(pd.Series(1, k.index).groupby(j).sum()) == 48; k = k[n]; g = k.index.normalize().unique(); C, O = k.c.to_numpy().reshape(-1, 48), k.o.to_numpy().reshape(-1, 48)[:, 0]
    tp = ((k.h + k.l + k.c) / 3 * k.v).to_numpy().reshape(-1, 48).cumsum(1) / np.maximum(k.v.to_numpy().reshape(-1, 48).cumsum(1), 1e-9); e = np.abs(C / O[:, None] - 1); P = np.zeros_like(C)
    for i in range(14, len(C)):
        z = e[i - 14:i].mean(0); h, b, p = max(O[i], C[i - 1, -1]) * (1 + z), min(O[i], C[i - 1, -1]) * (1 - z), 0
        for q in range(0, 47):
            sh, sb = max(h[q], tp[i, q]), min(b[q], tp[i, q])
            if p > 0 and C[i, q] < sh or p < 0 and C[i, q] > sb: p = 0
            if p == 0: p = 1 if C[i, q] > sh else -1 if C[i, q] < sb else 0
            P[i, q] = p
    return pd.Series(P.ravel(), k.index)


def rendement(pos, k, fund, taille, frais):
    """pos : position voulue à la clôture de chaque bougie (n'importe quelle échelle). Renvoie les rendements quotidiens nets."""
    pas = pos.index.to_series().diff().mode()[0]; w = pos.copy(); w.index = w.index + pas - pd.Timedelta(minutes=30)       # instant de la dernière bougie de 30 min
    w = w.reindex(k.index).ffill().fillna(0) * taille.reindex(k.index, method="ffill").fillna(0)
    q = w.shift(1).fillna(0); r = q * k.c.pct_change().fillna(0) - w.diff().abs().fillna(0) * frais; f = fund.reindex(k.index).fillna(0); r = r - q * f
    return (1 + r).groupby(r.index.normalize()).prod() - 1


def m(r):
    r = r.dropna(); e = (1 + r).cumprod(); return e.iloc[-1] ** (365 / len(r)) - 1 if e.iloc[-1] > 0 else -1, r.mean() / r.std() * 365 ** .5 if r.std() else 0, (e / e.cummax().clip(lower=1) - 1).min()


def regles(k):
    d, h4, h1 = agr(k, "1D"), agr(k, "4h"), agr(k, "1h"); a = adx(d); connu = lambda s: s.set_axis(s.index + pd.Timedelta(days=1))      # une info du jour n'est connue qu'à minuit
    chop = a < 20; c4 = connu(chop).reindex(h4.index, method="ffill").fillna(False).astype(bool); c1 = connu(chop).reindex(h1.index, method="ffill").fillna(False).astype(bool); oui = pd.Series(True, h4.index)
    sma = d.c.rolling(200).mean(); L, C = donchian(d.c, 1), donchian(d.c, -1); mom = np.sign(d.c / d.c.shift(28) - 1); tend = L + C; b4 = range_boll(h4, c4)
    return {"LONG  tendance (9 canaux)": L, "LONG  au-dessus moyenne 200 j": (d.c > sma).astype(float), "SHORT tendance (9 canaux)": C, "SHORT tendance, sous moyenne 200 j": C.where(d.c < sma, 0),
            "SHORT baisse sur 28 j, sous moy. 200 j": -((mom < 0) & (d.c < sma)).astype(float), "RANGE Bollinger 4 h, si stagne": b4, "RANGE Bollinger 1 h, si stagne": range_boll(h1, c1), "RANGE Bollinger 4 h, tout le temps": range_boll(h4, oui),
            "RANGE boite 20 j, si stagne": range_boite(d, chop), "RANGE RSI(2) jour, si stagne": range_rsi(d, chop), "ZONE DE BRUIT 30 min": zone(k),
            "COMBI long + short (9 canaux)": tend, "COMBI long + short sous moy. 200 j": L + C.where(d.c < sma, 0),
            "TON IDEE long/short si tendance, range si stagne": (tend.where(~chop, 0), b4)}


if __name__ == "__main__":
    D = {a: telecharger(a, x) for a, x in A.items()}; R = {}; R2 = {}; deb = pd.Timestamp("2018-08-15")
    for a, (k, f) in D.items():
        print(f"{a} : {k.index[0]} -> {k.index[-1]}, {len(k)} bougies, financement reel depuis {f.index[0].date()}, moyen {f.mean() * 3 * 365:+.1%}/an", flush=True)
        g = pd.Series(np.where(k.index.hour % 8 == 0, 1e-4, 0) * (k.index.minute == 0), k.index); g[k.index >= f.index[0]] = f.reindex(k.index[k.index >= f.index[0]]).fillna(0)
        c = agr(k, "1D").c; vol = c.pct_change().rolling(90).std() * 365 ** .5; t = (.25 / vol).clip(upper=2); t.index = t.index + pd.Timedelta(days=1) - pd.Timedelta(minutes=30)
        for n, p in regles(k).items():
            for fr, Z in ((FRAIS, R), (2 * FRAIS, R2)):
                x = sum(rendement(q, k, g, t, fr) for q in p) if isinstance(p, tuple) else rendement(p, k, g, t, fr); Z.setdefault(n, {})[a] = x[x.index >= max(deb, c.index[0] + pd.Timedelta(days=365))]
        R.setdefault("ACHETER ET GARDER (spot)", {})[a] = c.pct_change()[lambda x: x.index >= max(deb, c.index[0] + pd.Timedelta(days=365))]; R2.setdefault("ACHETER ET GARDER (spot)", {})[a] = R["ACHETER ET GARDER (spot)"][a]
    P = {n: pd.DataFrame(x).mean(axis=1) for n, x in R.items()}; P2 = {n: pd.DataFrame(x).mean(axis=1) for n, x in R2.items()}; i = P["LONG  tendance (9 canaux)"].index; mi = i[len(i) // 2]
    print(f"{i[0].date()} -> {i[-1].date()}, coupure {mi.date()}"); bh = pd.DataFrame(R["ACHETER ET GARDER (spot)"]).mean(axis=1); M = lambda r: (1 + r).groupby(r.index.to_period("M")).prod() - 1; mb = M(bh)
    cl = pd.cut(mb, [-1, -.15, -.05, .05, .15, 10], labels=["chute", "baisse", "plat", "hausse", "envolee"]); print("mois : " + ", ".join(f"{x} {n}" for x, n in cl.value_counts(sort=False).items()))
    print(f"{'':50s}|   an  Sharpe  perte | moitie 1    moitie 2   | BTC   ETH   SOL (Sharpe) | moyenne par mois : chute baisse plat hausse envolee | frais x2 M1 M2")
    for n, r in P.items():
        x, a, b = m(r), m(r[r.index < mi]), m(r[r.index >= mi]); s = {k: m(v)[1] for k, v in R[n].items()}; y = M(r).groupby(cl, observed=True).mean(); f2 = (m(P2[n][P2[n].index < mi])[0], m(P2[n][P2[n].index >= mi])[0])
        ok = a[1] >= .8 and b[1] >= .8 and min(s.values()) > 0 and min(f2) > 0
        print(f"{n:50s}| {x[0]:+6.1%} {x[1]:+.2f} {x[2]:6.1%} | {a[0]:+6.1%} {a[1]:+.2f} | {b[0]:+6.1%} {b[1]:+.2f} | {s['BTC']:+.2f} {s['ETH']:+.2f} {s['SOL']:+.2f} | " + " ".join(f"{v:+6.1%}" for v in y) + f" | {f2[0]:+.1%} {f2[1]:+.1%}{'  <<< PASSE' if ok and 'GARDER' not in n else ''}")
    print("par an"); print(pd.DataFrame({n[:24]: (1 + r).groupby(r.index.year).prod() - 1 for n, r in P.items()}).map(lambda v: f"{v:+.0%}").T.to_string())
    print("SERIES " + base64.b64encode(gzip.compress(pd.DataFrame(P).astype("float32").to_csv(float_format="%.5g").encode())).decode())
