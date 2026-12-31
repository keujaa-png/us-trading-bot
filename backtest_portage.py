"""Portage crypto : acheter au comptant et vendre le contrat perpétuel pour encaisser le financement. Aucun ordre, aucun compte.

FIXÉ AVANT LES RÉSULTATS (31 déc. 2026). BTC, ETH, SOL à parts égales. Moitié du capital au comptant, moitié en garantie (contrat à 1x) : on gagne le financement sur 50 % du capital.
A : toujours en place. B : seulement si le financement des 7 derniers jours dépasse 10 %/an, sinon BIL. Frais 0,15 % du notionnel par jambe et par passage (deux jambes).
Retenue si elle bat BIL de 3 points/an sur chacune des deux moitiés. Risque non mesuré ici : défaut de la plateforme, décrochage du contrat.
"""
import base64
import gzip
import io
import time
import zipfile

import pandas as pd
import requests

S = requests.Session()


def binance(s):
    out = []
    for p in pd.period_range("2020-01", "2026-11", freq="M"):
        r = S.get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}USDT/{s}USDT-fundingRate-{p}.zip", timeout=30)
        if r.ok:
            z = zipfile.ZipFile(io.BytesIO(r.content)); d = pd.read_csv(z.open(z.namelist()[0])); d = d if "calc_time" in d else pd.read_csv(z.open(z.namelist()[0]), header=None, names=["calc_time", "h", "last_funding_rate"]); out.append(pd.Series(d.last_funding_rate.astype(float).to_numpy(), pd.to_datetime(d.calc_time.astype("int64"), unit="ms")))
    x = pd.concat(out); return x.groupby(x.index.date).sum()


def hyperliquid(s):
    t, out = 1684108800000, []
    while True:
        r = S.post("https://api.hyperliquid.xyz/info", json={"type": "fundingHistory", "coin": s, "startTime": t}, timeout=30)
        if r.status_code == 429: time.sleep(10); continue
        l = r.json()
        if not l: break
        out += [(x["time"], float(x["fundingRate"])) for x in l]; t = l[-1]["time"] + 1
        if len(l) < 500: break
        time.sleep(.4)
    x = pd.Series(dict(out)); x.index = pd.to_datetime(x.index, unit="ms"); return x.groupby(x.index.date).sum()


for nom, f in (("Binance", binance), ("Hyperliquid", hyperliquid)):
    d = {}
    for s in ("BTC", "ETH", "SOL"):
        try: d[s] = f(s)
        except Exception as e: print(nom, s, type(e).__name__, e)
    if not d: continue
    d = pd.DataFrame(d); d.index = pd.to_datetime(d.index); print(nom, d.index[0].date(), d.index[-1].date(), "financement par an, sur le notionnel"); print((d.groupby(d.index.year).mean() * 365).map("{:+.1%}".format).to_string(), flush=True)
    print(f"SERIES {nom} " + base64.b64encode(gzip.compress(d.to_csv(float_format="%.6g").encode())).decode(), flush=True)
