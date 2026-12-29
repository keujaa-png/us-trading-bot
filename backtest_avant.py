"""La zone de bruit avant 2016 : contrat CFD Nasdaq 100 de Dukascopy (barres 1 min, 2011/2012 ->), comparé à QQQ (Alpaca) sur les années communes. Aucun ordre."""
import base64
import gzip
import lzma
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

import backtest_zone as z
import zone_strategy as zs

NY = ZoneInfo("America/New_York"); S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"; etat = {}


def jour(a):
    sym, j = a; u = f"https://datafeed.dukascopy.com/datafeed/{sym}/{j.year}/{j.month - 1:02d}/{j.day:02d}/BID_candles_min_1.bi5"
    for k in range(6):
        try:
            r = S.get(u, timeout=30); etat[r.status_code] = etat.get(r.status_code, 0) + 1
            if r.status_code == 404 or (r.ok and not r.content): return None
            if r.ok:
                b = lzma.decompress(r.content); n = len(b) // 24; x = np.array(struct.unpack(">" + "iiiiif" * n, b[:n * 24]), float).reshape(n, 6)
                t0 = datetime(j.year, j.month, j.day, tzinfo=timezone.utc); t = pd.to_datetime([t0 + timedelta(seconds=float(s)) for s in x[:, 0]], utc=True).tz_convert(NY)
                d = pd.DataFrame({"open": x[:, 1], "close": x[:, 2], "low": x[:, 3], "high": x[:, 4], "volume": x[:, 5]}, t); m = t.hour * 60 + t.minute - 570
                d = d.assign(jour=t.date, minute=m)[(m >= 0) & (m < 390)]; return d[d.volume > 0]
        except (requests.RequestException, lzma.LZMAError):
            pass
        time.sleep(2 * (k + 1))
    return None


def prepare(d):
    tous = {j: g.set_index("minute") for j, g in d.groupby("jour")}; cles = sorted(tous); prec = {j: float(tous[i].close.iloc[-1]) for i, j in zip(cles, cles[1:])}
    ok = [j for j in cles if j in prec and len(tous[j]) > 330]; O, C, V = [], [], []
    for j in ok:
        g = tous[j]; g = g[~g.index.duplicated()].reindex(range(390)); v = g.volume.fillna(0); tp = ((g.high + g.low + g.close) / 3).fillna(0)
        O.append(float(tous[j].open.iloc[0])); C.append(g.close.ffill().bfill().to_numpy()); V.append(((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy())
    return ok, np.array(O), np.array(C), np.array(V), np.array([prec[j] for j in ok])


def an(r): return ", ".join(f"{y} {v:+.1%}" for y, v in ((1 + r).groupby(r.index.year).prod() - 1).items())


if __name__ == "__main__":
    J = [x.date() for x in pd.bdate_range("2011-01-03", "2019-12-31")]
    with ThreadPoolExecutor(16) as ex: L = [x for x in ex.map(jour, [("USATECHIDXUSD", j) for j in J]) if x is not None and len(x)]
    print("reponses", etat, "| jours lus", len(L), flush=True)
    d = pd.concat(L); print(d.index[0], d.index[-1], d.groupby("jour").size().describe().round(0).to_dict(), flush=True); a = prepare(d); print(f"CFD Nasdaq 100 : {len(a[0])} seances du {a[0][0]} au {a[0][-1]}")
    n = [y for y in range(2011, 2020)]; print("seances par an", pd.Series([j.year for j in a[0]]).value_counts().sort_index().to_dict())
    r, nb, g = z.simuler(*a); print("ZONE CFD", an(r)); z.ligne("CFD tout", r); z.ligne("CFD avant 2016", r[r.index < "2016"]); z.ligne("CFD avant 2016, frais x2", z.simuler(*a, frais=2 * z.FRAIS)[0].loc[lambda s: s.index < "2016"])
    r.rename("zone").to_frame().to_pickle("/tmp/x.pkl"); print("SERIES " + base64.b64encode(gzip.compress(r.rename("zone").to_csv(float_format="%.6g").encode())).decode(), flush=True)
    q = z.telecharger(2016); q = q[q.index < pd.Timestamp("2020-01-01", tz="UTC")]; b = z.simuler(*prepare(q))[0]; i = r.index.intersection(b.index); print("ZONE QQQ", an(b.loc[i])); print("ZONE CFD memes jours", an(r.loc[i]))
    print(f"accord CFD/QQQ : {len(i)} jours communs, correlation {r.loc[i].corr(b.loc[i]):.2f}, moyenne par jour {r.loc[i].mean() * 1e4:+.2f} contre {b.loc[i].mean() * 1e4:+.2f} pb")
