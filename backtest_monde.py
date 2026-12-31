"""La zone de bruit et l'achat du soir, mêmes règles et mêmes réglages que sur le Nasdaq, sur des indices hors des États-Unis. Aucun ordre.

    python backtest_monde.py DEUIDXEUR        # un marché ; contrats CFD de Dukascopy, barres 1 min

FIXÉ AVANT LES RÉSULTATS (31 déc. 2026). Marchés principaux : DAX, FTSE, Nikkei. Secondaires : CAC, Euro Stoxx, Hong Kong, Australie. Témoins : Nasdaq, S&P 500.
Séance locale de chaque bourse, contrôles toutes les 30 min, mémoire 14 séances, VWAP sur le volume du CFD, 1 pb par ordre (2 pb en essai dur).
Un marché est retenu si, à 1 pb : gain sur chacune des deux moitiés (jusqu'à 2018, depuis 2019), Sharpe >= 0,5 sur l'ensemble ; et encore un gain à 2 pb.
Le panier DAX + FTSE + Nikkei à parts égales est jugé en premier, avec les mêmes critères.
"""
import base64
import gzip
import lzma
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

import zone_strategy as zs

M = {"DEUIDXEUR": ("DAX", "Europe/Berlin", "09:00", 510), "GBRIDXGBP": ("FTSE 100", "Europe/London", "08:00", 510), "JPNIDXJPY": ("Nikkei 225", "Asia/Tokyo", "09:00", 360),
     "FRAIDXEUR": ("CAC 40", "Europe/Paris", "09:00", 510), "EUSIDXEUR": ("Euro Stoxx 50", "Europe/Berlin", "09:00", 510), "HKGIDXHKD": ("Hang Seng", "Asia/Hong_Kong", "09:30", 390),
     "AUSIDXAUD": ("ASX 200", "Australia/Sydney", "10:00", 360), "USATECHIDXUSD": ("Nasdaq 100 (temoin)", "America/New_York", "09:30", 390), "USA500IDXUSD": ("S&P 500 (temoin)", "America/New_York", "09:30", 390)}
local = threading.local(); etat = {}


def fichier(a):
    sym, j = a; u = f"https://datafeed.dukascopy.com/datafeed/{sym}/{j.year}/{j.month - 1:02d}/{j.day:02d}/BID_candles_min_1.bi5"
    if not hasattr(local, "s"): local.s = requests.Session(); local.s.headers["User-Agent"] = "Mozilla/5.0"
    for k in range(9):
        try:
            r = local.s.get(u, timeout=30); etat[r.status_code] = etat.get(r.status_code, 0) + 1
            if r.status_code == 404 or (r.ok and not r.content): return j, None
            if r.ok:
                b = lzma.decompress(r.content); x = np.frombuffer(b[:len(b) // 24 * 24], dtype=[("t", ">i4"), ("o", ">i4"), ("c", ">i4"), ("l", ">i4"), ("h", ">i4"), ("v", ">f4")]); x = x[x["v"] > 0]
                return j, pd.DataFrame({"open": x["o"].astype(float), "high": x["h"].astype(float), "low": x["l"].astype(float), "close": x["c"].astype(float), "volume": x["v"].astype(float)}, pd.Timestamp(j, tz="UTC") + pd.to_timedelta(x["t"].astype("int64"), unit="s"))
        except (requests.RequestException, lzma.LZMAError):
            pass
        time.sleep(min(30, 2 * (k + 1)))
    return j, "rate"


def seances(d, tz, ouv, n):
    """Tableaux (jours, ouvertures, clôtures par minute, VWAP par minute, clôture de la veille, plus haut, plus bas) ; séances d'au moins 85 % des barres habituelles."""
    d = d.tz_convert(ZoneInfo(tz)); h, m = map(int, ouv.split(":")); k = d.index.hour * 60 + d.index.minute - 60 * h - m; d = d.assign(jour=d.index.date, minute=k)[(k >= 0) & (k < n)]
    t = d.groupby("jour").size(); habituel = t.rolling(250, min_periods=20).median().bfill(); ok = t[t >= .85 * habituel].index; g = {j: x.set_index("minute") for j, x in d.groupby("jour")}; cles = sorted(g); prec = {b: float(g[a].close.iloc[-1]) for a, b in zip(cles, cles[1:])}
    J = [j for j in ok if j in prec]; O, C, V, H, B = [], [], [], [], []
    for j in J:
        x = g[j]; x = x[~x.index.duplicated()]; O.append(float(x.open.iloc[0])); H.append(float(x.high.max())); B.append(float(x.low.min())); y = x.reindex(range(n)); v = y.volume.fillna(0); tp = ((y.high + y.low + y.close) / 3).fillna(0)
        C.append(y.close.ffill().bfill().to_numpy()); V.append(((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy())
    return J, np.array(O), np.array(C), np.array(V), np.array([prec[j] for j in J]), np.array(H), np.array(B)


def zone(J, O, C, V, veille, *_):
    """Rendement brut du jour et nombre de trades, par séance."""
    n = C.shape[1]; e = np.abs(C / O[:, None] - 1); out = []
    for k in range(zs.MEMOIRE, len(O)):
        z = e[k - zs.MEMOIRE:k].mean(0); haut, bas = max(O[k], veille[k]) * (1 + z), min(O[k], veille[k]) * (1 - z); pos, px0, g, nb = 0, 0., 0., 0
        for m in range(30, n, 30):
            px = C[k, m - 1]; c = zs.decider(pos, px, haut[m - 1], bas[m - 1], V[k, m - 1])
            if c != pos:
                if pos: g += pos * (px / px0 - 1)
                if c: px0 = px; nb += 1
                pos = c
        if pos: g += pos * (C[k, -1] / px0 - 1)
        out.append((g, nb))
    return pd.DataFrame(out, pd.to_datetime(J[zs.MEMOIRE:]), ["zone", "nz"])


def m(r): e = (1 + r).cumprod(); return e.iloc[-1] ** (252 / len(r)) - 1, r.mean() / r.std() * 252 ** .5, (e / e.cummax().clip(lower=1) - 1).min()


def dire(nom, r): print(f"{nom:34s} " + " | ".join(f"{t} {m(x)[0]:+.1%} S {m(x)[1]:+.2f} perte {m(x)[2]:.0%}" for t, x in (("tout", r), ("->2018", r[:"2018"]), ("2019->", r["2019":])) if len(x) > 100), flush=True)


if __name__ == "__main__":
    sym = sys.argv[1]; nom, tz, ouv, n = M[sym]; t0 = time.time(); J = [x.date() for x in pd.date_range("2011-09-01", "2026-12-30") if x.weekday() != 5]
    with ThreadPoolExecutor(8) as ex: L = list(ex.map(fichier, [(sym, j) for j in J]))
    rates = [j for j, x in L if isinstance(x, str)]
    if rates:
        time.sleep(60)
        with ThreadPoolExecutor(4) as ex: L += list(ex.map(fichier, [(sym, j) for j in rates]))
    D = [x for _, x in L if isinstance(x, pd.DataFrame) and len(x)]; print(nom, "reponses", etat, "fichiers", len(D), "rates", len([1 for j, x in L[len(J):] if isinstance(x, str)]), f"{time.time() - t0:.0f} s", flush=True)
    d = pd.concat(D).sort_index(); d = d[~d.index.duplicated()]; a = seances(d, tz, ouv, n); J, O, C, V, ve, H, B = a; print(f"{nom} : {len(J)} seances du {J[0]} au {J[-1]}", pd.Series([j.year for j in J]).value_counts().sort_index().to_dict(), flush=True)
    r = zone(*a); r["jour"] = pd.Series(C[:, -1] / ve - 1, pd.to_datetime(J)).reindex(r.index)
    ibs = (C[:, -1] - B) / np.where(H > B, H - B, 1); suiv = pd.Series(np.append(O[1:] / C[:-1, -1] - 1, np.nan), pd.to_datetime(J)); r["soir"] = suiv.where(ibs < .2, 0.).reindex(r.index).fillna(0); r["ns"] = pd.Series((ibs < .2) * 1, pd.to_datetime(J)).reindex(r.index)
    for f in (1e-4, 2e-4): dire(f"{nom}, zone, {f * 1e4:.0f} pb", r.zone - 2 * f * r.nz)
    dire(f"{nom}, soir, 1 pb", r.soir - 2e-4 * r.ns); print("zone brute par trade", f"{r.zone.sum() / r.nz.sum() * 1e4:+.1f} pb,", int(r.nz.sum()), "trades | soir par nuit", f"{r.soir.sum() / max(1, r.ns.sum()) * 1e4:+.1f} pb,", int(r.ns.sum()), "nuits")
    print("par an, zone 1 pb :", {int(y): f"{v:+.1%}" for y, v in ((1 + r.zone - 2e-4 * r.nz).groupby(r.index.year).prod() - 1).items()})
    print(f"SERIES {sym} " + base64.b64encode(gzip.compress(r.to_csv(float_format="%.6g").encode())).decode(), flush=True)
