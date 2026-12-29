"""Cassure des 5 premières minutes sur les 20 actions les plus anormalement actives du jour (Zarattini, Barbon, Aziz, 2024).

Règles de l'article, sans réglage : ouverture > 5 $, volume moyen 14 j >= 1 M, ATR14 > 0,50 $, volume des 5 premières minutes >= sa moyenne
sur 14 j, 20 plus forts. Sens = couleur de la bougie de 5 min ; entrée à la cassure de son extrême ; stop à 10 % de l'ATR ; sortie à 16h00.
Univers : toutes les actions connues d'Alpaca, radiées comprises. Prix non ajustés. N'envoie aucun ordre.
Ce que l'article ne chiffre pas et qui est testé ici : le glissement à l'entrée et à la sortie, et l'ordre des prix dans la minute d'entrée.
"""
import base64
import gzip
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

NY = ZoneInfo("America/New_York"); H = {"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
S = requests.Session(); S.headers.update(H); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=16))
verrou, prochain, compte = threading.Lock(), [0.0], [0]
FONDS = re.compile(r"\b(ETF|ETN|ETNs|iShares|SPDR|ProShares|Direxion|Invesco|Vanguard|WisdomTree|Fund|VelocityShares|MicroSectors|GraniteShares|VanEck|Global X|Warrant|Warrants|Rights?|Units?|Preferred|Depositary Shares each)\b", re.I)
G = [0, 2, 5, 10]                                     # glissement par côté, en points de base


def get(url, **p):
    for essai in range(8):
        with verrou:                                   # 165 requêtes par minute au plus (limite gratuite : 200, partagée avec le robot)
            t = max(time.time(), prochain[0]); prochain[0] = t + 60 / 165; compte[0] += 1
        time.sleep(max(0, t - time.time()))
        try:
            r = S.get(url, params=p, timeout=60)
        except requests.RequestException:
            time.sleep(3); continue
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(5 * (essai + 1)); continue
        raise RuntimeError(f"{r.status_code} {r.text[:200]}")
    raise RuntimeError("abandon après 8 essais")


def barres(syms, tf, a, b):
    out, tok = {}, None
    while True:
        p = dict(symbols=",".join(syms), timeframe=tf, start=a, end=b, limit=10000, adjustment="raw", feed="sip")
        if tok:
            p["page_token"] = tok
        j = get("https://data.alpaca.markets/v2/stocks/bars", **p)
        for k, v in (j.get("bars") or {}).items():
            out.setdefault(k, []).extend(v)
        tok = j.get("next_page_token")
        if not tok:
            return out


def en_parallele(f, lots):
    with ThreadPoolExecutor(10) as ex:
        return list(ex.map(f, lots))


def trade(b, sens, declic, stop, g, prudent):
    """b : minutes [open, high, low, close]. Rendement net d'un trade, ou None si pas d'entrée. g = glissement par côté."""
    o, h, l, c = b.T
    if sens < 0:                                        # on raisonne à l'achat en retournant les prix
        o, h, l, c, declic, stop = -o, -l, -h, -c, -declic, -stop
    t = np.flatnonzero(h >= declic)
    if not len(t):
        return None
    i = t[0]; e = max(declic, o[i]); s = None
    if (l[i] <= stop) if prudent else (c[i] <= stop):   # même minute : l'ordre des prix est inconnu
        s = stop
    else:
        k = np.flatnonzero(l[i + 1:] <= stop)
        s = min(stop, o[i + 1 + k[0]]) if len(k) else c[-1]
    return (s - e) / abs(e) - 2 * g


if __name__ == "__main__":
    t0 = time.time(); fin = (datetime.now(NY) - timedelta(days=1)).strftime("%Y-%m-%d")
    a = get("https://paper-api.alpaca.markets/v2/assets", asset_class="us_equity", status="active") + get("https://paper-api.alpaca.markets/v2/assets", asset_class="us_equity", status="inactive")
    syms = sorted({x["symbol"] for x in a if x["exchange"] in ("NYSE", "NASDAQ", "AMEX") and re.fullmatch(r"[A-Z]{1,5}(\.[AB])?", x["symbol"]) and not FONDS.search(x.get("name") or "")})
    print(f"{len(a)} titres connus, {len(syms)} actions gardees", flush=True)
    lots = [syms[i:i + 200] for i in range(0, len(syms), 200)]; bons = set()
    for d in en_parallele(lambda s: barres(s, "1Month", "2015-12-01", fin), lots):
        bons |= {k for k, v in d.items() if any(x["v"] / 21 >= 6e5 and x["h"] > 5 for x in v)}
    syms = sorted(bons); print(f"{len(syms)} actions liquides au moins un mois | {compte[0]} requetes, {time.time() - t0:.0f} s", flush=True)

    lots = [syms[i:i + 100] for i in range(0, len(syms), 100)]
    def jour(s):
        return {k: pd.DataFrame([(x["t"][:10], x["o"], x["h"], x["l"], x["c"], x["v"]) for x in v], columns=list("tohlcv")).drop_duplicates("t").set_index("t").astype("float32") for k, v in barres(s, "1Day", "2015-12-01", fin).items()}
    D = {}
    for d in en_parallele(jour, lots):
        D.update(d)
    J = sorted(set().union(*[set(x.index) for x in list(D.values())[:400]])); K = sorted(D)
    X = {q: np.full((len(J), len(K)), np.nan, "float32") for q in "ohlcv"}; pos = {j: i for i, j in enumerate(J)}
    for n, k in enumerate(K):
        x = D[k]; x = x[x.index.isin(pos)]; i = [pos[j] for j in x.index]
        for q in "ohlcv":
            X[q][i, n] = x[q].to_numpy()
    del D
    cp = np.vstack([np.full((1, len(K)), np.nan, "float32"), X["c"][:-1]]); tr = np.fmax(X["h"], cp) - np.fmin(X["l"], cp)
    atr = pd.DataFrame(tr).rolling(14, min_periods=14).mean().shift(1).to_numpy(); vol = pd.DataFrame(X["v"]).rolling(14, min_periods=14).mean().shift(1).to_numpy()
    E = (X["o"] > 5) & (vol >= 1e6) & (atr > .5); besoin = pd.DataFrame(E[::-1].astype("float32")).rolling(15, min_periods=1).max().to_numpy()[::-1] > 0
    dec = pd.to_datetime(J); deb = next(i for i, j in enumerate(J) if j >= "2016-01-04")
    print(f"{len(J)} jours x {len(K)} actions ; eligibles par jour : median {np.median(E[deb + 14:].sum(1)):.0f}, max {E.sum(1).max()} | {compte[0]} requetes, {time.time() - t0:.0f} s", flush=True)

    def ouverture(i):
        s = [K[n] for n in np.flatnonzero(besoin[i])]; r = {}
        for z in range(0, len(s), 1200):
            j = datetime.fromisoformat(J[i]).replace(tzinfo=NY)
            r.update({k: v[0] for k, v in barres(s[z:z + 1200], "5Min", j.replace(hour=9, minute=30).isoformat(), j.replace(hour=9, minute=34, second=59).isoformat()).items()})
        return r
    OUV = dict(zip(range(len(J)), en_parallele(ouverture, range(len(J))))); print(f"ouvertures lues | {compte[0]} requetes, {time.time() - t0:.0f} s", flush=True)
    V5 = np.full((len(J), len(K)), np.nan, "float32"); num = {k: n for n, k in enumerate(K)}
    for i, r in OUV.items():
        for k, x in r.items():
            V5[i, num[k]] = x["v"]
    moy = pd.DataFrame(V5).rolling(14, min_periods=10).mean().shift(1).to_numpy(); rel = np.where(E, V5 / moy, np.nan)

    def seance(i):
        r = rel[i]; ok = np.flatnonzero(r >= 1)
        if not len(ok):
            return i, []
        choix = ok[np.argsort(-r[ok])][:20]; j = datetime.fromisoformat(J[i]).replace(tzinfo=NY)
        b = barres([K[n] for n in choix], "1Min", j.replace(hour=9, minute=35).isoformat(), j.replace(hour=15, minute=59, second=59).isoformat()); out = []
        for n in choix:
            x = OUV[i].get(K[n]); m = b.get(K[n])
            if not x or not m or x["o"] == x["c"]:
                continue
            sens = 1 if x["c"] > x["o"] else -1; dcl = x["h"] if sens > 0 else x["l"]; d = .1 * float(atr[i, n])
            q = np.array([(y["o"], y["h"], y["l"], y["c"]) for y in m], float)
            out.append((sens, d / dcl, float(r[n]), *[trade(q, sens, dcl, dcl - sens * d, g / 1e4, pr) for pr in (True, False) for g in G]))
        return i, out
    T = [(i, *x) for i, l in en_parallele(seance, range(deb + 14, len(J))) for x in l]
    col = ["i", "sens", "stop", "rel"] + [f"{'prudent' if pr else 'optimiste'}_{g}" for pr in (True, False) for g in G]
    T = pd.DataFrame(T, columns=col); print(f"{len(T)} ordres poses, {T.prudent_0.notna().mean():.0%} declenches | {compte[0]} requetes, {time.time() - t0:.0f} s", flush=True)
    idx = pd.to_datetime([J[i] for i in range(deb + 14, len(J))]); SER = {}
    def st(r):
        e = (1 + r).cumprod(); return f"{e.iloc[-1] ** (252 / len(r)) - 1:+7.1%} Sharpe {r.mean() / r.std() * 252 ** .5:+.2f} perte {(e / e.cummax().clip(lower=1) - 1).min():6.1%}"
    print(f"stop median {T.stop.median():.2%} du prix, volume relatif median x{T.rel.median():.1f}")
    for lev, nomlev in ((4, "article, levier max 4"), (1, "sans levier (5 % par action)")):
        for v in col[4:]:
            x = T[T[v].notna()]; w = np.minimum(.01 / x.stop, lev) / 20; r = (w * x[v]).groupby(x.i).sum().reindex(range(deb + 14, len(J))).fillna(0); r.index = idx
            SER[f"L{lev}_{v}"] = r; a, b = r[r.index < "2024"], r[r.index >= "2024"]
            print(f"{nomlev:30s} {v:13s} | tout {st(r)} | 2016-23 {st(a)} | 2024-26 {st(b)} | trade moyen {x[v].mean() * 1e4:+.1f} pb, gagnants {(x[v] > 0).mean():.0%}", flush=True)
    for sens, n in ((1, "achats"), (-1, "ventes")):
        x = T[(T.sens == sens) & T.prudent_5.notna()]; print(f"{n} : {len(x)} trades, moyen sans glissement prudent {x.prudent_0.mean() * 1e4:+.1f} pb, optimiste {x.optimiste_0.mean() * 1e4:+.1f} pb")
    print("par an (sans levier, glissement 5 pb, prudent / optimiste)"); print(pd.DataFrame({k: (1 + SER[k]).groupby(idx.year).prod() - 1 for k in ("L1_prudent_5", "L1_optimiste_5", "L1_prudent_0", "L1_optimiste_0")}).map(lambda v: f"{v:+.1%}").to_string())
    d = pd.DataFrame(SER).astype("float32"); print("SERIES " + base64.b64encode(gzip.compress(d.to_csv(float_format="%.5g").encode())).decode())
