"""Zone de bruit : peut-on garder le gain avec moins d'ordres ? Et combien coûte vraiment un ordre ? Aucun ordre envoyé.

    python backtest_zone_frais.py alpaca     # QQQ via TQQQ/SQQQ et SPY via UPRO/SPXU, 2016-2026, puis le coût réel mesuré sur les prix acheteur/vendeur
    python backtest_zone_frais.py avant      # Nasdaq 100 et S&P 500 (CFD Dukascopy), fin 2011 à 2015

FIXÉ AVANT LES RÉSULTATS (31 déc. 2026). Frais comptés par ordre et par unité d'exposition : 1 pb, et 2 pb en essai dur. Un réglage remplace l'actuel seulement si, sur le Nasdaq, il gagne plus
que lui à 1 pb ET à 2 pb sur chacune des trois périodes (2011-2015, 2016-2020, 2021-2026), et s'il fait aussi mieux sur le S&P 500 au total. Les voisins (zone x0,75 / x1,25 / x1,5) servent à voir si l'effet est régulier.
"""
import sys
import time
from datetime import date

import numpy as np
import pandas as pd

ref = dict(ctl=30, mult=1., sortie="bande", unique=False, premier=30, dernier=360, sens=0, mem=14, calme=0.)
V = {"actuel": {}, "zone x0,75": dict(mult=.75), "zone x1,25": dict(mult=1.25), "zone x1,5": dict(mult=1.5), "sortie au VWAP seul": dict(sortie="vwap"), "controle toutes les 60 min": dict(ctl=60), "une entree par sens et par jour": dict(unique=True),
     "pas d'entree apres 14h00": dict(dernier=270), "pas d'entree avant 10h30": dict(premier=60), "memoire 30 seances": dict(mem=30), "hausse seulement": dict(sens=1), "baisse seulement": dict(sens=-1), "pas de trade si agitation < 0,7 %": dict(calme=.007)}


def jouer(J, O, C, VW, veille, bon, prix=None, **k):
    """prix : (clôtures par minute de l'ETF hausse x3, de l'ETF baisse x3) ; sinon l'indice lui-même. Rend gain brut par unité d'exposition, nombre d'entrées, et la liste des ordres."""
    p = {**ref, **k}; E = np.abs(C / O[:, None] - 1); out, ordres = {}, []; idx = np.flatnonzero(bon); r = C[:, -1] / veille - 1
    for a in range(len(J)):
        av = idx[idx < a][-p["mem"]:]
        if not bon[a] or len(av) < p["mem"] or a < 31: continue
        z = E[av].mean(0) * p["mult"]; haut, bas = max(O[a], veille[a]) * (1 + z), min(O[a], veille[a]) * (1 - z); pos = e = nb = 0; g = 0.; deja = set(); muet = r[a - 14:a].std(ddof=1) < p["calme"]
        for m in list(range(30, 390, p["ctl"])) + [389]:
            x, w = C[a, m - 1], VW[a, m - 1]; sh, sb = max(haut[m - 1], w), min(bas[m - 1], w); th, tb = (w, w) if p["sortie"] == "vwap" else (sh, sb); n = pos
            if m == 389 or (n > 0 and x < th) or (n < 0 and x > tb): n = 0
            if m < 389 and n == 0 and p["premier"] <= m <= p["dernier"] and not muet:
                c = 1 if x > sh else -1 if x < sb else 0
                if c and (not p["sens"] or c == p["sens"]) and not (p["unique"] and c in deja): n = c
            if n != pos:
                if pos: g += pos * (x / C[a, e - 1] - 1) if prix is None else (prix[0 if pos > 0 else 1][a, m - 1] / prix[0 if pos > 0 else 1][a, e - 1] - 1) / 3; ordres.append((J[a], m, -pos, pos))
                if n: e = m; nb += 1; deja.add(n); ordres.append((J[a], m, n, n))
                pos = n
        out[J[a]] = (g, nb)
    d = pd.DataFrame(out, index=["g", "n"]).T; d.index = pd.to_datetime(d.index); return d, ordres


def st(x): e = (1 + x).cumprod(); return f"{(e.iloc[-1] ** (252 / len(x)) - 1) * 100:+5.1f} S {x.mean() / x.std() * 252 ** .5:+.2f} p {(e / e.cummax().clip(lower=1) - 1).min() * 100:.0f}"


def tableau(nom, data, prix, periodes):
    print(f"== {nom} | par an, Sharpe, perte max, exposition 1x"); o0 = None
    for v, k in V.items():
        d, o = jouer(*data, prix=prix, **k); o0 = o if v == "actuel" else o0
        print(f"{v:34s} {d.n.mean() * 252:4.0f} trades/an, brut {d.g.sum() / max(1, d.n.sum()) * 1e4:+5.1f} pb | " + " | ".join(f"{a}-{b} " + " / ".join(st((d.g - 2 * f * d.n)[str(a):str(b)]) for f in (1e-4, 2e-4)) for a, b in periodes), flush=True)
    return o0


def grille(d, voulu=None):
    """d : barres 1 min avec jour et minute. Rend J, O, C, VWAP, clôture de la veille, séance complète."""
    J, O, C, W, B = [], [], [], [], []
    for j, g in d.groupby("jour"):
        g = g.set_index("minute"); g = g[~g.index.duplicated()]; g = g[(g.index >= 0) & (g.index < 390)]
        if g.empty: continue
        y = g.reindex(range(390)); v = y.volume.fillna(0); tp = ((y.high + y.low + y.close) / 3).fillna(0); J.append(j); O.append(float(g.open.iloc[0])); C.append(y.close.ffill().bfill().to_numpy()); W.append(((tp * v).cumsum() / v.cumsum().replace(0, np.nan)).ffill().bfill().to_numpy()); B.append(len(g) >= 330 and int(g.index.max()) >= 380)
    O, C, W = np.array(O), np.array(C), np.array(W); return J, O, C, W, np.r_[O[:1], C[:-1, -1]], np.array(B)


def aligner(J, d):
    G = grille(d); q = {j: a for a, j in enumerate(G[0])}; return np.array([G[2][q[j]] if j in q else np.full(390, np.nan) for j in J])


def alpaca():
    from backtest_x3 import barres
    P = ((2016, 2020), (2021, 2026), (2016, 2026)); reste = {}
    for s, h, b in (("QQQ", "TQQQ", "SQQQ"), ("SPY", "UPRO", "SPXU")):
        data = grille(barres(s)); px = (aligner(data[0], barres(h)), aligner(data[0], barres(b))); manque = np.isnan(px[0][:, 0]) | np.isnan(px[1][:, 0]); data[5][manque] = False; print(s, len(data[0]), "seances", int(data[5].sum()), "completes", flush=True)
        reste[s] = (data, px, tableau(f"{s} via {h}/{b}", data, px, P))
    cout(*reste["QQQ"])


def cout(data, px, ordres):
    """Prix réellement payé 8 s après la minute du contrôle (vendeur pour un achat, acheteur pour une vente), contre la clôture de la minute que la simulation utilise."""
    import backtest_orb as bo
    J = data[0]; q = {j: a for a, j in enumerate(J)}; ny = bo.NY; L = []
    ordres = [o for o in ordres if o[0] >= date(2025, 1, 1)] + [o for o in ordres if date(2022, 1, 1) <= o[0] < date(2022, 7, 1)]

    def un(o):
        j, m, _, cote = o; t = pd.Timestamp(j, tz=ny) + pd.Timedelta(hours=9, minutes=30 + m, seconds=8); s = "TQQQ" if cote > 0 else "SQQQ"; achat = o[2] == o[3]
        r = bo.get(f"https://data.alpaca.markets/v2/stocks/{s}/quotes", start=t.isoformat(), end=(t + pd.Timedelta(seconds=30)).isoformat(), limit=1, feed="sip").get("quotes") or []
        if not r or not r[0]["ap"] or not r[0]["bp"]: return None
        a, b = r[0]["ap"], r[0]["bp"]; ref_ = px[0 if cote > 0 else 1][q[j], m - 1]; mid = (a + b) / 2; paye = a if achat else b; sg = 1 if achat else -1
        return j, m, s, mid, (a - b) / 2 / mid * 1e4, sg * (paye / ref_ - 1) * 1e4, (r[0]["as"] if achat else r[0]["bs"])
    d = pd.DataFrame([x for x in bo.en_parallele(un, ordres) if x], columns=["j", "m", "s", "prix", "demi", "cout", "taille"]); d = d[d.cout.abs() < 300]; d["an"] = [x.year for x in d.j]
    print("== coût mesuré par ordre sur l'ETF x3 (diviser par 3 pour l'exposition)")
    for (an, s), g in d.groupby(["an", "s"]): print(an, s, len(g), f"ordres, prix {g.prix.median():.2f}, demi-écart médian {g.demi.median():.2f} pb moyen {g.demi.mean():.2f}, coût complet à 8 s moyen {g.cout.mean():+.2f} pb (erreur {g.cout.std() / len(g) ** .5:.2f}), quantité affichée médiane {g.taille.median():.0f}")
    print("ensemble", f"demi-écart {d.demi.mean() / 3:.2f} pb d'exposition, coût complet {d.cout.mean() / 3:+.2f} pb d'exposition (erreur {d.cout.std() / len(d) ** .5 / 3:.2f})", "| par heure", {f"{(570 + m) // 60}h{(570 + m) % 60:02d}": round(g.demi.mean() / 3, 2) for m, g in d.groupby("m")})


def dukas():
    from concurrent.futures import ThreadPoolExecutor
    from zoneinfo import ZoneInfo

    import backtest_monde as bm
    jours = [x.date() for x in pd.bdate_range("2011-09-19", "2015-12-31")]
    for s in ("USATECHIDXUSD", "USA500IDXUSD"):
        t0 = time.time()
        with ThreadPoolExecutor(6) as ex: L = [x for _, x in ex.map(bm.fichier, [(s, j) for j in jours]) if isinstance(x, pd.DataFrame)]
        d = pd.concat(L).sort_index().tz_convert(ZoneInfo("America/New_York")); k = d.index.hour * 60 + d.index.minute - 570; d = d.assign(jour=d.index.date, minute=k)[(k >= 0) & (k < 390)]; data = grille(d); print(s, len(L), "fichiers", int(data[5].sum()), "seances completes", f"{time.time() - t0:.0f} s", flush=True)
        tableau(s, data, None, ((2011, 2015),))


if __name__ == "__main__":
    {"alpaca": alpaca, "avant": dukas}[sys.argv[1]]()
