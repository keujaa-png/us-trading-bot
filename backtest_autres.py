"""Deux règles de la journée sur d'autres marchés que le Nasdaq, jouables en futures chez IBKR. Aucun ordre envoyé.

FIXÉ AVANT LES RÉSULTATS (2 janv. 2027) :
1. Zone de bruit telle qu'elle tourne (sortie au VWAP, contrôle toutes les 30 min), mêmes réglages partout.
2. Dernière demi-heure (Baltussen, Da, Lammers, Martens, Journal of Financial Economics 2021) : à 15h30, acheter si le prix est au-dessus de la clôture de la veille, vendre sinon ; sortie à 15h59.
Retenu si positif à 2 pb aller-retour x2 (frais doublés) sur 2016-20 et 2021-26, Sharpe > 0,4 sur chacune."""
import base64
import io
import sys
import zlib

import numpy as np
import pandas as pd

import backtest_rapide as br
import backtest_zone_frais as z
from backtest_x3 import barres

out = {}
for s in sys.argv[1].split(","):
    try:
        data = z.grille(barres(s))
    except Exception as e:
        print(s, "illisible", type(e).__name__, e); continue
    J, O, C, W, veille, bon = data[:6]
    a = br.jouer(*data[:6], None, None); i = pd.to_datetime(J); g30 = np.sign(C[:, 359] / veille - 1) * (C[:, 388] / C[:, 359] - 1); h = pd.Series(np.where(bon, g30, 0.0), i)[a.index]
    for nom, brut, n in (("zone", a.g, a.n), ("demi-heure", h, pd.Series(1, a.index))):
        txt = []
        for f in (1e-4, 2e-4):
            x = (brut - 2 * f * n).astype(float); txt.append(" | ".join(f"{p}-{q} S {x[str(p):str(q)].mean() / x[str(p):str(q)].std() * 252 ** .5:+.2f} ({x[str(p):str(q)].mean() * 25200:+.1f} pt)" for p, q in ((2016, 2020), (2021, 2026))))
        print(f"{s:5s} {nom:11s} à 1 pb : {txt[0]}  ||  à 2 pb : {txt[1]}", flush=True); out[f"{s}|{nom}"] = (brut - 2e-4 * n).astype(float)
print("SERIES", base64.b64encode(zlib.compress(pd.DataFrame(out).round(6).to_csv().encode(), 9)).decode())
