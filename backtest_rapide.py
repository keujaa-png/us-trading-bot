"""« Alpha rapide » (idée de Concretum, 2026 ; règles exactes payantes, donc reconstruites) : la zone décide comme aujourd'hui, mais si le prix vient de filer dans le sens de l'ordre, on attend une petite pause. Aucun ordre envoyé.

FIXÉ AVANT LES RÉSULTATS (2 janv. 2027) : achat dû alors que les 3 dernières barres de 5 min ont monté -> attendre la première barre de 5 min en baisse, 15 min au plus (et l'inverse pour une vente).
Retenu si mieux que l'exécution immédiate à 1 pb sur chacune des périodes et sur QQQ comme sur SPY ; voisins : 2 et 4 barres, 10 et 25 min."""
import sys

import numpy as np
import pandas as pd

import backtest_zone_frais as z

V = {"immédiat (actuel)": None, "3 barres, 15 min": (3, 15), "2 barres, 15 min": (2, 15), "4 barres, 15 min": (4, 15), "3 barres, 10 min": (3, 10), "3 barres, 25 min": (3, 25), "toujours attendre 5 min": "retard"}


def quand(c, m, sens, regle):
    """Minute d'exécution (c : clôtures par minute de l'indice ; m : heure du contrôle, prix connu c[m-1])."""
    if regle is None or m >= 389: return m
    if regle == "retard": return min(m + 5, 388)
    n, maxi = regle; b = [c[max(0, m - 1 - 5 * k)] for k in range(n + 1)]
    if not all((b[k] - b[k + 1]) * sens > 0 for k in range(n)): return m
    for d in range(5, maxi + 1, 5):
        if (c[min(m - 1 + d, 388)] - c[min(m - 6 + d, 388)]) * sens < 0: return min(m + d, 388)
    return min(m + maxi, 388)


def jouer(J, O, C, W, veille, bon, prix, regle):
    """Zone en ligne (sortie au VWAP, contrôle toutes les 30 min). Gain brut par unité d'exposition et nombre d'entrées."""
    E = np.abs(C / O[:, None] - 1); idx = np.flatnonzero(bon); out = {}; p = lambda a, s, m: (C if prix is None else prix[0 if s > 0 else 1])[a, m - 1]
    for a in range(len(J)):
        av = idx[idx < a][-14:]
        if not bon[a] or len(av) < 14 or a < 31: continue
        y = E[av].mean(0); haut, bas = max(O[a], veille[a]) * (1 + y), min(O[a], veille[a]) * (1 - y); pos = e = nb = 0; g = 0.
        for m in list(range(30, 390, 30)) + [389]:
            x, w = C[a, m - 1], W[a, m - 1]; n = pos
            if m == 389 or (n > 0 and x < w) or (n < 0 and x > w): n = 0
            if m < 389 and n == 0: n = 1 if x > max(haut[m - 1], w) else -1 if x < min(bas[m - 1], w) else 0
            if n != pos:
                t = quand(C[a], m, n - pos, regle)
                if pos: r = p(a, pos, t) / p(a, pos, e) - 1; g += pos * r if prix is None else r / 3
                if n: e = t; nb += 1
                pos = n
        out[J[a]] = (g, nb)
    d = pd.DataFrame(out, index=["g", "n"]).T; d.index = pd.to_datetime(d.index); return d


def tableau(nom, data, prix, per):
    print(f"== {nom} | par an à 1 pb, exposition 1x"); ref = None
    for v, r in V.items():
        d = jouer(*data, prix, r); ref = d if ref is None else ref; e = d.g - ref.g
        print(f"{v:26s} brut {d.g.sum() / d.n.sum() * 1e4:+5.1f} pb/trade | " + " | ".join(f"{a}-{b} {z.st((d.g - 2e-4 * d.n)[str(a):str(b)])}" for a, b in per) + f" | écart {e.mean() * 25200:+.2f} pt/an (t {e.mean() / e.std() * len(e) ** .5 if e.std() else 0:+.1f})", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "qqq":
        from backtest_x3 import barres
        for s, h, b in (("QQQ", "TQQQ", "SQQQ"), ("SPY", "UPRO", "SPXU")):
            data = z.grille(barres(s)); px = (z.aligner(data[0], barres(h)), z.aligner(data[0], barres(b))); data[5][np.isnan(px[0][:, 0]) | np.isnan(px[1][:, 0])] = False; tableau(f"{s} via {h}/{b}", data, px, ((2016, 2020), (2021, 2026), (2016, 2026)))
