"""« Does Trend-Following Still Work on Stocks? » (Zarattini, Pagani, Wilcox, 2025) sur toutes les actions US connues d'Alpaca, radiées comprises, 2016-2026. Aucun ordre.

FIXÉ AVANT LES RÉSULTATS (2 janv. 2027) : achat à l'ouverture qui suit une clôture au plus haut depuis le début des données (1 an d'historique au moins), prix réel > 10 $, >= 20 M$ par jour.
Stop suiveur à 10 fois l'ATR 42 jours sous le plus haut, jamais baissé ; vente à l'ouverture suivante. 50 places de 2 %, les plus fortes sur 12 mois d'abord, le reste en BIL. Frais 0,10 % par ordre.
Voisins : 25 et 100 places, stop à 5 et 15 ATR, achats seulement si le S&P 500 est au-dessus de sa moyenne 200 j. Retenue si alpha > 0 sur chaque moitié et t >= 2 sur l'ensemble."""
import base64
import gzip
import re
import time

import numpy as np
import pandas as pd

import backtest_orb as bo
from backtest_dirigeants import FIN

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

hh, cc = X["h"], X["c"]; ll = np.minimum(X["o"], cc); pc = np.vstack([np.full((1, len(K)), np.nan, "float32"), cc[:-1]]); tr = np.fmax(hh, pc) - np.fmin(ll, pc); atr = pd.DataFrame(tr).rolling(42, min_periods=30).mean().to_numpy()
ath = np.fmax.accumulate(np.where(np.isnan(cc), -np.inf, cc), 0); vecu = np.cumsum(~np.isnan(cc), 0); m12 = (c / c.shift(252) - 1).to_numpy(); sig = (cc >= ath) & (vecu >= 252) & (X["brut"] > 10) & (dol >= 2e7)


def tendance(places=50, k=10., filtre=False, frais=1e-3):
    w = 1 / places; r, inv = np.zeros(len(J)), np.zeros(len(J)); pos = {}; vend, ach = set(), []; nb = 0
    for i in range(1, len(J)):
        g = 0.; o, cl, p = X["o"][i], cc[i], cc[i - 1]
        for q in list(pos):
            if np.isnan(cl[q]) or np.isnan(p[q]):
                pos[q][1] += 1
                if pos[q][1] > 5: del pos[q]
                continue
            if q in vend: g += w * ((o[q] / p[q] - 1 if o[q] > 0 else 0) - frais); del pos[q]
            else: g += w * (cl[q] / p[q] - 1)
        for q in ach:
            if len(pos) >= places: break
            if q not in pos and q not in vend and o[q] > 0 and cl[q] > 0: pos[q] = [0., 0]; g += w * (cl[q] / o[q] - 1 - frais); nb += 1
        vend = set()
        for q, v in pos.items():
            if not np.isnan(cl[q]) and not np.isnan(atr[i, q]):
                v[0] = max(v[0], ath[i, q] - k * atr[i, q])
                if cl[q] <= v[0]: vend.add(q)
        s = np.where(sig[i])[0] if (haussier[i] or not filtre) else np.array([], int); ach = list(s[np.argsort(-np.nan_to_num(m12[i, s], nan=-9))][:places]); r[i] = g; inv[i] = len(pos) * w
    return pd.Series(r, js), pd.Series(inv, js), nb


res = {"SPY": sp, "BIL": bil, "IWM": iwm, "QQQ": qqq}; d0 = js >= "2017-01-03"; an = lambda q: (1 + q[d0]).prod() ** (252 / d0.sum()) - 1
for n, kw in (("50 places, 10 ATR", {}), ("frais doublés", dict(frais=2e-3)), ("25 places", dict(places=25)), ("100 places", dict(places=100)), ("stop 5 ATR", dict(k=5.)), ("stop 15 ATR", dict(k=15.)), ("filtre S&P 200 j", dict(filtre=True))):
    r, inv, nb = tendance(**kw); y = r + (1 - inv).shift(1).fillna(1) * bil; q = y[d0]; e = (1 + q).cumprod(); Z = np.column_stack([np.ones(len(y)), sp - bil, iwm - sp, qqq - sp])

    def alpha(b):
        yy, zz = (y - bil).to_numpy()[b], Z[b]; kk = np.linalg.lstsq(zz, yy, rcond=None)[0]; return kk[0] * 252, kk[0] / (np.linalg.inv(zz.T @ zz)[0, 0] ** .5 * (yy - zz @ kk).std(ddof=4)), kk[1]
    print(f"ATH {n}, 2017-2026 : {nb} achats, investi {inv[d0].mean():.0%} | {an(y):+.1%}/an, perte {(e / e.cummax() - 1).min():.0%}, S {(q - bil[d0]).mean() / q.std() * 252 ** .5:.2f} (S&P {an(sp):+.1%}, Nasdaq {an(qqq):+.1%}) | alpha/an " + ", ".join(f"{t} {x[0]:+.1%} (t {x[1]:+.1f}, beta {x[2]:.2f})" for t, x in (("tout", alpha(d0)), ("2017-2021", alpha(d0 & (js < "2022"))), ("2022-2026", alpha(js >= "2022")))), flush=True)
    if not kw: res["ath"] = y; res["ath_inv"] = inv; print("ATH    par an", {int(a): f"{v:+.0%}" for a, v in ((1 + q).groupby(q.index.year).prod() - 1).items()})
print("SERIES ATH " + base64.b64encode(gzip.compress(pd.DataFrame(res).to_csv(float_format="%.6g").encode())).decode(), flush=True)
