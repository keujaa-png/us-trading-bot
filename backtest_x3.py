"""Zone de bruit sur d'autres marchés et avec des contrôles plus fréquents, vrais cours 1 min Alpaca des ETF x3 (2016 ->). Aucun ordre.
Variantes fixées avant résultats : QQQ toutes les 30 min (référence) et toutes les 15 min ; semi-conducteurs, S&P 500 et petites valeurs toutes les 30 min."""
import base64
import gzip
import time
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

import bot_zone as bz
import zone_strategy as zs


def barres(sym):
    bz.SYMBOLE = sym
    _, dc = bz.clients(); fin = datetime.now(bz.NY) - bz.RETARD_SIP; a, lots = datetime(2016, 1, 1, tzinfo=bz.NY), []
    while a < fin:
        b = min(a + timedelta(days=92), fin); lots.append(bz.minutes(dc, a, b, bz.DataFeed.SIP)); a = b; time.sleep(0.35)
    d = pd.concat(lots); return d[~d.index.duplicated()]


def grille(d):
    out = {}
    for j, g in d.groupby("jour"):
        g = g.set_index("minute"); out[j] = (float(g.open.iloc[0]), g.close.reindex(range(390)).ffill().bfill().to_numpy(), int(g.index.max()))
    return out


def zone(q, T, S3, controles):
    tous = {j: g.set_index("minute") for j, g in q.groupby("jour")}; cles = sorted(tous); G = grille(q); L = {}
    E = {k: np.abs(G[k][1] / G[k][0] - 1) for k in cles}; plein = {k: tous[k].close.notna().sum() >= 370 and G[k][2] >= 380 for k in cles}
    for a, j in enumerate(cles):
        ec = [E[k] for k in cles[max(0, a - 25):a] if plein[k]][-14:]
        if not (a and len(ec) == 14 and plein[j] and j in T and j in S3): continue
        o, c, _ = G[j]; g = tous[j].reindex(range(390)); z = np.mean(ec, 0); pc = G[cles[a - 1]][1][389]; v = g.volume.fillna(0); tp = ((g.high + g.low + g.close) / 3).fillna(0); vw = ((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy(); pos = e = nz = 0; zx = 0.0
        for m in controles + [389]:
            n = zs.decider(pos, c[m - 1], max(o, pc) * (1 + z[m - 1]), min(o, pc) * (1 - z[m - 1]), vw[m - 1]) if m < 389 else 0
            if n != pos:
                if pos: x = (T if pos > 0 else S3)[j][1]; zx += x[m - 1] / x[e - 1] - 1
                if n: e = m; nz += 1
                pos = n
        L[j] = (zx, nz)
    return pd.DataFrame(L, index=["zx", "nz"]).T


if __name__ == "__main__":
    C30, C15 = list(range(30, 390, 30)), list(range(30, 390, 15)); R = {}
    for nom, (s, h, b) in {"QQQ": ("QQQ", "TQQQ", "SQQQ"), "SMH": ("SMH", "SOXL", "SOXS"), "SPY": ("SPY", "UPRO", "SPXU"), "IWM": ("IWM", "TNA", "TZA")}.items():
        q, T, S3 = barres(s), grille(barres(h)), grille(barres(b)); R[nom] = zone(q, T, S3, C30)
        if nom == "QQQ": R["QQQ15"] = zone(q, T, S3, C15)
        for k in [x for x in R if x.startswith(nom)]:
            r = R[k]; net = r.zx - r.nz * 6e-4; print(f"{k:6s} {len(r)} j, {int(r.nz.sum())} trades, brut/trade {r.zx.sum() / r.nz.sum() * 1e4:+.1f} pb, net exposition 1x {net.mean() / 3 * 25200:+.1f} %/an, Sharpe {net.mean() / net.std() * 252 ** .5:+.2f}, moities {net[:len(net) // 2].mean() / 3 * 25200:+.1f} {net[len(net) // 2:].mean() / 3 * 25200:+.1f}", flush=True)
    d = pd.concat({k: v for k, v in R.items()}, axis=1); d.columns = ["_".join(c) for c in d.columns]
    print("SERIES XB " + base64.b64encode(gzip.compress(d.to_csv(float_format="%.6g").encode())).decode(), flush=True)
