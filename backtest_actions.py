"""Quatre stratégies sur les actions US, toutes celles connues d'Alpaca, radiées comprises, 2016-2026. Aucun ordre.

FIXÉ AVANT LES RÉSULTATS (31 déc. 2026), aucun réglage. Frais 0,10 % par ordre (et 0,20 % pour vérifier), ordres à l'ouverture qui suit le signal, le reste en BIL.
1. surprise : les adresses de la SEC refusant l'accès automatique, une publication est reconnue à son rythme : séance à +5 à +20 % de mieux que le S&P 500, volume >= 2 fois la
   moyenne, et une autre séance à volume >= 1,5 fois entre 55 et 70 séances plus tôt. Prix réel > 5 $, >= 20 M$ par jour. 20 places de 5 %, 60 séances, les plus fortes d'abord.
2. geantes : parmi les 50 actions les plus échangées en dollars, les 10 plus fortes sur 12 mois sauf le dernier, chaque mois, seulement si le S&P 500 est au-dessus de sa moyenne 200 j.
3. plus_haut : parmi les 500 plus échangées, les 20 plus proches de leur plus haut d'un an, chaque mois, même filtre.
4. repli : parmi les 500 plus échangées et au-dessus de leur moyenne 200 j, les 10 plus forts reculs de la semaine, chaque semaine, même filtre.
Retenue si elle bat à risque égal un mélange S&P 500 + petites valeurs + Nasdaq 100 (alpha) sur chacune des deux moitiés, avec t >= 2 sur l'ensemble et à 0,20 % de frais encore positif.
"""
import base64
import gzip
import re
import time

import numpy as np
import pandas as pd

import backtest_orb as bo
from backtest_dirigeants import FIN, portefeuille

t0 = time.time(); DEBUT = "2015-12-01"; top = lambda *a: print(*a, f"{time.time() - t0:.0f} s", flush=True)
a = bo.get("https://paper-api.alpaca.markets/v2/assets", asset_class="us_equity", status="active") + bo.get("https://paper-api.alpaca.markets/v2/assets", asset_class="us_equity", status="inactive")
syms = sorted({x["symbol"] for x in a if x["exchange"] in ("NYSE", "NASDAQ", "AMEX") and re.fullmatch(r"[A-Z]{1,5}(\.[AB])?", x["symbol"]) and not bo.FONDS.search(x.get("name") or "")}); top(len(syms), "actions")
bons = set()
for x in bo.en_parallele(lambda s: bo.barres(s, "1Month", DEBUT, FIN), [syms[i:i + 200] for i in range(0, len(syms), 200)]): bons |= {k for k, v in x.items() if any(b["v"] / 21 * b["c"] >= 1.5e7 and b["h"] > 5 for b in v)}
K = sorted(bons); top(len(K), "actions liquides")


def bar(s, adj="all"):
    out, tok = {}, None
    while True:
        p = dict(symbols=",".join(s), timeframe="1Day", start=DEBUT, end=FIN, limit=10000, adjustment=adj, feed="sip"); p.update(page_token=tok) if tok else None; j = bo.get("https://data.alpaca.markets/v2/stocks/bars", **p)
        for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend((b["t"][:10], b["o"], b["h"], b["c"], b["v"]) for b in v)
        tok = j.get("next_page_token")
        if not tok: return {k: pd.DataFrame(v, columns=list("tohcv")).drop_duplicates("t").set_index("t").astype("float32") for k, v in out.items()}


ref = bar(["SPY", "BIL", "IWM", "QQQ"]); J = sorted(ref["SPY"].index); pj = {j: n for n, j in enumerate(J)}; js = pd.to_datetime(J); col = {k: n for n, k in enumerate(K)}
X = {q: np.full((len(J), len(K)), np.nan, "float32") for q in ("o", "h", "c", "v", "brut", "vb")}
for adj, champs in (("all", (("o", "o"), ("h", "h"), ("c", "c"), ("v", "v"))), ("raw", (("c", "brut"), ("v", "vb")))):
    for D in bo.en_parallele(lambda s: bar(s, adj), [K[i:i + 100] for i in range(0, len(K), 100)]):
        for k, x in D.items():
            if k not in col: continue
            x = x[x.index.isin(pj)]; i = [pj[j] for j in x.index]
            for q, z in champs: X[z][i, col[k]] = x[q].to_numpy()
    top(adj, "charge")
sp, bil, iwm, qqq = (pd.Series(ref[s].c.reindex(J).to_numpy(float), js).pct_change().fillna(0) for s in ("SPY", "BIL", "IWM", "QQQ"))
c = pd.DataFrame(X["c"]); dol = pd.DataFrame(X["brut"] * X["vb"]).rolling(20, min_periods=15).mean().to_numpy(); vm = pd.DataFrame(X["v"]).rolling(20, min_periods=15).mean().shift(1).to_numpy(); gros = X["v"] / vm
spc = pd.Series(ref["SPY"].c.reindex(J).to_numpy(float)); haussier = (spc > spc.rolling(200, min_periods=150).mean()).to_numpy(); s200 = c.rolling(200, min_periods=150).mean().to_numpy(); cote = ~np.isnan(X["c"]) & (X["brut"] > 5)
rang = pd.DataFrame(np.where(cote, dol, np.nan)).rank(axis=1, ascending=False).to_numpy(); r1 = (c / c.shift(1) - 1).to_numpy(); top(len(J), "seances", len(K), "actions")

s1 = []; avant = pd.DataFrame(gros >= 1.5).rolling(16).max().shift(55).fillna(0).to_numpy() > 0
for i, k in zip(*np.where(cote & (dol >= 2e7) & (gros >= 2) & avant)):
    x = r1[i, k] - sp.iloc[i]
    if .05 <= x <= .20 and i + 1 < len(J): s1.append((i + 1, k, x))


def rotation(score, n, dates, frais):
    """À la clôture de chaque date, les n meilleurs scores ; ordres à l'ouverture suivante. Parts égales."""
    pos, r, inv = set(), np.zeros(len(J)), np.zeros(len(J)); w = 1 / n; o_, c_ = X["o"], X["c"]
    for i in range(1, len(J)):
        g, nv = 0., pos
        if i - 1 in dates:
            s = score[i - 1]; q = np.where(~np.isnan(s) & ~np.isnan(o_[i]) & ~np.isnan(c_[i]))[0]; nv = set(q[np.argsort(-s[q])][:n]) if haussier[i - 1] and len(q) >= n else set()
        for k in pos | nv:
            p, o, cl = c_[i - 1, k], o_[i, k], c_[i, k]
            if k in pos and k in nv: g += w * (cl / p - 1) if cl > 0 and p > 0 else 0
            elif k in pos: g += w * ((o / p - 1 if o > 0 and p > 0 else 0) - frais)
            else: g += w * (cl / o - 1 - frais)
        pos = {k for k in nv if not (np.isnan(c_[i, k]))}; r[i] = g; inv[i] = len(pos) * w
    return pd.Series(r, js), pd.Series(inv, js)


mois = {i for i in range(len(J) - 1) if J[i][:7] != J[i + 1][:7]}; sem = {i for i in range(len(J) - 1) if js[i].isocalendar()[1] != js[i + 1].isocalendar()[1]}
mom = (c.shift(21) / c.shift(252) - 1).to_numpy(); ph = (c / pd.DataFrame(X["h"]).rolling(252, min_periods=250).max()).to_numpy(); s5 = (c / c.shift(5) - 1).to_numpy(); nan = np.nan
JEU = {"surprise": lambda f: portefeuille(s1, X, J, K, frais=f), "geantes": lambda f: rotation(np.where(rang <= 50, mom, nan), 10, mois, f), "plus_haut": lambda f: rotation(np.where(rang <= 500, ph, nan), 20, mois, f), "repli": lambda f: rotation(np.where((rang <= 500) & (X["c"] > s200) & (s5 < 0), -s5, nan), 10, sem, f)}
res = {"SPY": sp, "BIL": bil, "IWM": iwm, "QQQ": qqq}; d0 = js >= "2017-01-03"; print(len(s1), "surprises")
for n, jeu in JEU.items():
    for fr in (1e-3, 2e-3):
        r, inv = jeu(fr); y = r + (1 - inv).shift(1).fillna(1) * bil; q = y[d0]; e = (1 + q).cumprod(); Z = np.column_stack([np.ones(len(y)), sp - bil, iwm - sp, qqq - sp])

        def alpha(b):
            yy, zz = (y - bil).to_numpy()[b], Z[b]; k = np.linalg.lstsq(zz, yy, rcond=None)[0]; return k[0] * 252, k[0] / (np.linalg.inv(zz.T @ zz)[0, 0] ** .5 * (yy - zz @ k).std(ddof=4)), k[1]
        an = lambda z: (1 + z[d0]).prod() ** (252 / d0.sum()) - 1
        print(f"{n}, frais {fr:.2%}, 2017-2026 : investi {inv[d0].mean():.0%} | {an(y):+.1%}/an, perte {(e / e.cummax() - 1).min():.0%} (S&P {an(sp):+.1%}, Nasdaq {an(qqq):+.1%}) | alpha/an " + ", ".join(f"{t} {x[0]:+.1%} (t {x[1]:+.1f}, beta {x[2]:.2f})" for t, x in (("tout", alpha(d0)), ("2017-2021", alpha(d0 & (js < "2022"))), ("2022-2026", alpha(js >= "2022")))), flush=True)
        if fr == 1e-3: res[n] = y; res[n + "_inv"] = inv; print("   par an", {int(a): f"{v:+.0%}" for a, v in ((1 + q).groupby(q.index.year).prod() - 1).items()})
print("SERIES ACTIONS " + base64.b64encode(gzip.compress(pd.DataFrame(res).to_csv(float_format="%.6g").encode())).decode(), flush=True)
