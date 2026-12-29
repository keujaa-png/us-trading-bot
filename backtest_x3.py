"""Zone de bruit et achat du soir avec les vrais cours de TQQQ et SQQQ (barres 1 min Alpaca, 2016 ->). Signal sur QQQ, prix d'exécution : la minute du contrôle. Aucun ordre."""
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
        b = min(a + timedelta(days=92), fin); lots.append(bz.minutes(dc, a, b, bz.DataFeed.SIP)); a = b; time.sleep(0.4)
    d = pd.concat(lots); return d[~d.index.duplicated()]


def grille(d):
    """{jour: (ouverture, clôtures minute par minute complétées, dernière minute réelle)}"""
    out = {}
    for j, g in d.groupby("jour"):
        g = g.set_index("minute"); out[j] = (float(g.open.iloc[0]), g.close.reindex(range(390)).ffill().bfill().to_numpy(), int(g.index.max()))
    return out


if __name__ == "__main__":
    q = barres("QQQ"); T, Q3 = grille(barres("TQQQ")), grille(barres("SQQQ")); tous = {j: g.set_index("minute") for j, g in q.groupby("jour")}; cles = sorted(tous); G = grille(q); L = []; ecarts = []
    for a, j in enumerate(cles):
        g = tous[j].reindex(range(390)); fin = 389 if G[j][2] >= 380 else 209; o, c, _ = G[j]; r = dict(jour=j, zx=0.0, zq=0.0, nz=0, soir=0, sx=0.0, sq=0.0)
        h, l = g.high[:fin].max(), g.low[:fin].min(); p = (c[fin - 1] - l) / (h - l) if h > l else .5
        if p < .2 and a + 1 < len(cles) and cles[a + 1] in T and j in T:
            s = cles[a + 1]; r.update(soir=1, sx=T[s][0] / T[j][1][fin - 1] - 1, sq=G[s][0] / c[fin - 1] - 1)
        ec = [np.abs(G[k][1] / G[k][0] - 1) for k in cles[max(0, a - 25):a] if tous[k].close.notna().sum() >= 380][-14:]
        if a and len(ec) == 14 and fin == 389 and g.close.notna().sum() > 370 and j in T and j in Q3:
            z = np.mean(ec, 0); pc = G[cles[a - 1]][1][389]; v = g.volume.fillna(0); tp = ((g.high + g.low + g.close) / 3).fillna(0); vw = ((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy(); pos, e = 0, 0
            for m in zs.CONTROLES + [389]:
                n = zs.decider(pos, c[m - 1], max(o, pc) * (1 + z[m - 1]), min(o, pc) * (1 - z[m - 1]), vw[m - 1]) if m < 389 else 0
                if n != pos:
                    if pos:
                        x = (T if pos > 0 else Q3)[j][1]; b = x[m - 1] / x[e - 1] - 1; d = pos * (c[m - 1] / c[e - 1] - 1); r["zx"] += b; r["zq"] += d; ecarts.append(b - 3 * d)
                    if n: e = m; r["nz"] += 1
                    pos = n
        L.append(r)
    d = pd.DataFrame(L).set_index("jour"); d.index = pd.to_datetime(d.index); d = d.iloc[20:]
    print(f"{len(d)} seances du {d.index[0].date()} au {d.index[-1].date()} | trades de zone {d.nz.sum()} | nuits {d.soir.sum()}")
    print(f"zone, par trade : ETF x3 {d.zx.sum() / d.nz.sum() * 1e4:+.2f} pb, 3 x QQQ {3 * d.zq.sum() / d.nz.sum() * 1e4:+.2f} pb, ecart {np.mean(ecarts) * 1e4:+.2f} pb (ecart type {np.std(ecarts) * 1e4:.0f})")
    n = d[d.soir == 1]; print(f"soir, par nuit : TQQQ {n.sx.mean() * 1e4:+.2f} pb, 3 x QQQ {3 * n.sq.mean() * 1e4:+.2f} pb, gagnantes {(n.sx > 0).mean():.0%}")
    print("prix moyens par an TQQQ", {y: round(float(np.mean([T[j][1][200] for j in T if j.year == y])), 1) for y in range(2016, 2027)})
    print("SERIES X3 " + base64.b64encode(gzip.compress(d.to_csv(float_format="%.7g").encode())).decode(), flush=True)
