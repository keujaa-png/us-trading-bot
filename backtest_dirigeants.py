"""Achats de dirigeants (formulaires 4 de la SEC) et bonnes surprises de résultats (8-K, point 2.02), sur toutes les actions US connues d'Alpaca, radiées comprises. Aucun ordre.

FIXÉ AVANT LES RÉSULTATS (31 déc. 2026). Actions > 5 $ et > 5 M$ échangés par jour (moyenne 20 séances). 20 places de 5 %, achat à l'ouverture qui suit le signal, vente 60 séances plus tard, le reste en BIL. 0,10 % par ordre.
Dirigeants : au moins 2 administrateurs ou dirigeants différents ont acheté sur le marché (code P, >= 10 000 $ chacun) en 30 jours ; signal le jour du dépôt.
Résultats : la séance qui suit la publication fait au moins +5 % de mieux que le S&P 500, avec un volume d'au moins 2 fois la moyenne. S'il y a plus de signaux que de places, les plus forts d'abord.
Retenue si elle bat le S&P 500 à risque égal (alpha) sur chacune des deux moitiés, t >= 2 sur l'ensemble.
"""
import base64
import gzip
import io
import re
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

import backtest_orb as bo

SEC = requests.Session(); SEC.headers["User-Agent"] = "us-trading-bot research keujaa-png@users.noreply.github.com"; FIN = "2026-12-29"


def sec(u):
    for k in range(6):
        try:
            r = SEC.get(u, timeout=60)
            if r.ok: return r
            if r.status_code == 404: return None
        except requests.RequestException: pass
        time.sleep(3 * (k + 1))
    return None


def dirigeants():
    L, cik = [], {}
    for y in range(2015, 2027):
        for q in range(1, 5):
            r = sec(f"https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{y}q{q}_form345.zip")
            if r is None: print("absent", y, q); continue
            z = zipfile.ZipFile(io.BytesIO(r.content)); lire = lambda n, c: pd.read_csv(z.open(n), sep="\t", usecols=c, dtype=str, on_bad_lines="skip")
            s = lire("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK", "ISSUERTRADINGSYMBOL"]); o = lire("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"]); t = lire("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE"])
            s["sym"] = s.ISSUERTRADINGSYMBOL.fillna("").str.upper().str.strip().str.replace("/", ".", regex=False); s["date"] = pd.to_datetime(s.FILING_DATE, format="%d-%b-%Y", errors="coerce"); cik.update({(a): c for a, c in zip(s.sym, s.ISSUERCIK)})
            t = t[t.TRANS_CODE == "P"]; t = t.assign(v=pd.to_numeric(t.TRANS_SHARES, errors="coerce") * pd.to_numeric(t.TRANS_PRICEPERSHARE, errors="coerce")).groupby("ACCESSION_NUMBER").v.sum().reset_index()
            o = o[o.RPTOWNER_RELATIONSHIP.fillna("").str.contains("Officer|Director")].drop_duplicates("ACCESSION_NUMBER"); L.append(s[s.DOCUMENT_TYPE == "4"].merge(t, on="ACCESSION_NUMBER").merge(o, on="ACCESSION_NUMBER")[["sym", "date", "RPTOWNERCIK", "v"]])
    d = pd.concat(L); return d[d.v >= 1e4].dropna().sort_values("date"), cik


def grappes(d):
    out = []
    for s, g in d.groupby("sym"):
        g = g.reset_index(drop=True); dernier = pd.Timestamp("2000-01-01")
        for k in range(len(g)):
            x = g[(g.date > g.date[k] - pd.Timedelta(days=30)) & (g.date <= g.date[k])]
            if x.RPTOWNERCIK.nunique() >= 2 and (g.date[k] - dernier).days > 90: out.append((s, g.date[k], x.v.sum())); dernier = g.date[k]
    return pd.DataFrame(out, columns=["sym", "date", "force"])


def publications(cik):
    def une(a):
        s, c = a; r = sec(f"https://data.sec.gov/submissions/CIK{int(c):010d}.json"); time.sleep(.6)
        if r is None: return []
        j = r.json(); lots = [j["filings"]["recent"]]
        for f in j["filings"].get("files", []):
            if f["filingTo"] >= "2015-12-01": 
                x = sec("https://data.sec.gov/submissions/" + f["name"]); time.sleep(.6)
                if x is not None: lots.append(x.json())
        return [(s, t) for l in lots for f, i, t in zip(l["form"], l["items"], l["acceptanceDateTime"]) if f == "8-K" and "2.02" in (i or "")]
    with ThreadPoolExecutor(5) as ex: return pd.DataFrame([x for l in ex.map(une, cik) for x in l], columns=["sym", "t"])


def portefeuille(sig, X, J, K, places=20, duree=60, frais=1e-3):
    """sig : (rang de la séance d'achat, colonne, force). Rendement quotidien du portefeuille, investi à places x 5 %."""
    o, c = X["o"], X["c"]; jour = {}
    for i, k, f in sig: jour.setdefault(i, []).append((f, k))
    pos, r, inv = {}, np.zeros(len(J)), np.zeros(len(J)); w = 1 / places
    for i in range(1, len(J)):
        g = 0.
        for k in list(pos):
            e, dern = pos[k]; px = c[i, k]
            if np.isnan(px): 
                if i - e > 5 and np.isnan(c[i:i + 5, k]).all(): del pos[k]
                continue
            g += w * (px / dern - 1); pos[k] = (e, px)
            if i - e >= duree: g -= w * frais; del pos[k]
        for f, k in sorted(jour.get(i, []), reverse=True):
            if len(pos) < places and k not in pos and o[i, k] > 0 and c[i, k] > 0: g += w * (c[i, k] / o[i, k] - 1 - frais); pos[k] = (i, c[i, k])
        r[i] = g; inv[i] = len(pos) * w
    return pd.Series(r, pd.to_datetime(J)), pd.Series(inv, pd.to_datetime(J))


if __name__ == "__main__":
    t0 = time.time(); a = bo.get("https://paper-api.alpaca.markets/v2/assets", asset_class="us_equity", status="active") + bo.get("https://paper-api.alpaca.markets/v2/assets", asset_class="us_equity", status="inactive")
    syms = sorted({x["symbol"] for x in a if x["exchange"] in ("NYSE", "NASDAQ", "AMEX") and re.fullmatch(r"[A-Z]{1,5}(\.[AB])?", x["symbol"]) and not bo.FONDS.search(x.get("name") or "")}); d, cik = dirigeants(); print(len(syms), "actions |", len(d), "achats de dirigeants |", f"{time.time() - t0:.0f} s", flush=True)
    bons = set()
    for x in bo.en_parallele(lambda s: bo.barres(s, "1Month", "2015-12-01", FIN), [syms[i:i + 200] for i in range(0, len(syms), 200)]): bons |= {k for k, v in x.items() if any(b["v"] / 21 * b["c"] >= 4e6 and b["h"] > 5 for b in v)}
    K = sorted(bons); print(len(K), "actions liquides", f"{time.time() - t0:.0f} s", flush=True)

    def bar(s, adj="all"):
        out, tok = {}, None
        while True:
            p = dict(symbols=",".join(s), timeframe="1Day", start="2015-12-01", end=FIN, limit=10000, adjustment=adj, feed="sip"); p.update(page_token=tok) if tok else None; j = bo.get("https://data.alpaca.markets/v2/stocks/bars", **p)
            for k, v in (j.get("bars") or {}).items(): out.setdefault(k, []).extend((b["t"][:10], b["o"], b["c"], b["v"]) for b in v)
            tok = j.get("next_page_token")
            if not tok: return {k: pd.DataFrame(v, columns=list("tocv")).drop_duplicates("t").set_index("t").astype("float32") for k, v in out.items()}
    ref = bar(["SPY", "BIL", "IWM"]); J = sorted(ref["SPY"].index); D = {}
    for x in bo.en_parallele(bar, [K[i:i + 100] for i in range(0, len(K), 100)]): D.update(x)
    K = sorted(D); col = {k: n for n, k in enumerate(K)}; pj = {j: n for n, j in enumerate(J)}; X = {q: np.full((len(J), len(K)), np.nan, "float32") for q in "ocv"}
    for k in K:
        x = D[k]; x = x[x.index.isin(pj)]; i = [pj[j] for j in x.index]
        for q in "ocv": X[q][i, col[k]] = x[q].to_numpy()
    del D; dol = pd.DataFrame(X["c"] * X["v"]).rolling(20, min_periods=15).mean().to_numpy(); vm = pd.DataFrame(X["v"]).rolling(20, min_periods=15).mean().shift(1).to_numpy(); ok = (X["c"] > 5) & (dol >= 5e6); print(len(J), "seances,", len(K), "actions,", f"{time.time() - t0:.0f} s", flush=True)
    sp, bil, iwm = (pd.Series(ref[s].c.reindex(J).to_numpy(float), pd.to_datetime(J)).pct_change().fillna(0) for s in ("SPY", "BIL", "IWM")); js = pd.to_datetime(J)
    s1 = []
    for s, t, f in grappes(d).itertuples(index=False):
        i = js.searchsorted(t, side="right")               # achat à l'ouverture de la séance qui suit le jour du dépôt
        if s in col and 20 < i < len(J) and ok[i - 1, col[s]]: s1.append((i, col[s], f))
    pub = publications([(k, cik[k]) for k in K if k in cik]); print(len(pub), "publications de resultats", f"{time.time() - t0:.0f} s", flush=True); pub["t"] = pd.to_datetime(pub.t, utc=True).dt.tz_convert("America/New_York"); s2, rs = [], X["c"][1:] / X["c"][:-1] - 1
    for s, t in pub.itertuples(index=False):
        i = js.searchsorted(pd.Timestamp(t.date()), side="right" if t.hour >= 16 else "left"); k = col[s]
        if 20 < i < len(J) - 1 and ok[i, k] and X["v"][i, k] >= 2 * vm[i, k]:
            x = rs[i - 1, k] - sp.iloc[i]
            if x >= .05: s2.append((i + 1, k, x))
    res = {"SPY": sp, "BIL": bil, "IWM": iwm}
    for n, s in (("dirigeants", s1), ("resultats", s2)):
        for fr in (1e-3, 2e-3):
            r, inv = portefeuille(s, X, J, K, frais=fr); y = r + (1 - inv).shift(1).fillna(1) * bil; e = (1 + y).cumprod(); Z = np.column_stack([np.ones(len(y)), sp - bil, iwm - sp]); h = lambda b: (lambda yy, zz: (lambda c: (c[0] * 252, c[0] / (np.linalg.inv(zz.T @ zz)[0, 0] ** .5 * (yy - zz @ c).std(ddof=3)), c[1]))(np.linalg.lstsq(zz, yy, rcond=None)[0]))((y - bil).to_numpy()[b], Z[b]); b0 = y.index >= "2016-03"; b1 = b0 & (y.index < "2021-07"); b2 = y.index >= "2021-07"
            print(f"{n}, frais {fr:.2%} : {len(s)} signaux, investi {inv[b0].mean():.0%} | {e.iloc[-1] ** (252 / len(e)) - 1:+.1%}/an, perte {(e / e.cummax() - 1).min():.0%} (S&P {(1 + sp).prod() ** (252 / len(sp)) - 1:+.1%}, petites {(1 + iwm).prod() ** (252 / len(iwm)) - 1:+.1%}) | alpha/an " + ", ".join(f"{t} {x[0]:+.1%} (t {x[1]:+.1f}, beta {x[2]:.2f})" for t, x in (("tout", h(b0)), ("1re moitie", h(b1)), ("2e moitie", h(b2)))), flush=True)
            if fr == 1e-3: res[n] = y; res[n + "_inv"] = inv; print({int(a): f"{v:+.0%}" for a, v in ((1 + y).groupby(y.index.year).prod() - 1).items()})
    print("SERIES ACTIONS " + base64.b64encode(gzip.compress(pd.DataFrame(res).to_csv(float_format="%.6g").encode())).decode(), flush=True)
