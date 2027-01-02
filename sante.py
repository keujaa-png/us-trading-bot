"""Les stratégies marchent-elles encore ? Voyants de l'app et du rapport mensuel. N'arrête rien tout seul : c'est Jack qui décide.

Seuils tirés de la simulation 2011-2026 (étude `etudes_30dec/seuils.py`), en part du compte, gains additionnés sans intérêts composés :
- an    : gain sur 12 mois dépassé 19 fois sur 20 quand la stratégie marche comme prévu ;
- perte : perte sur un an qu'on ne dépasse qu'une fois sur 20 dans le même cas ;
- coupe : la même sur 3 ans pour une stratégie qui ne gagnerait déjà plus que la moitié.
Orange : sous `an` (après 12 mois) ou au-delà de `perte`. Rouge : au-delà de `coupe`, ou perdante sur 3 ans.
La protection krach est une assurance : elle perd la plupart du temps, seul un coût anormal passe à l'orange.
Couper plus vite coûte cher : arrêter dès un an négatif faisait passer le robot de +50 à +39 %/an dans la simulation.

`controle` rejoue la zone de bruit et l'achat du soir sur les dernières séances et compare avec les vrais ordres : un écart signale un bug ou une mauvaise exécution.
"""
import logging
from datetime import date, datetime, timedelta

from alpaca.data.enums import DataFeed

import bot_soir
import bot_zone as bz
import zone_strategy as zs

log = logging.getLogger("Sante")
AN, SEANCES, COUT = 252, 21, 0.0001                  # séances par an, séances rejouées, frais par ordre
DEPUIS = date(2027, 1, 4)                            # première séance avec les règles actuelles : avant, le rejeu ne serait pas comparable
LIMITES = {
    "alpaca": {"robot": {"an": 0.05, "perte": 0.17, "coupe": 0.25}, "base": {"an": -0.068, "perte": 0.219, "coupe": 0.372}, "zone": {"an": -0.033, "perte": 0.108, "coupe": 0.21},
               "soir": {"an": -0.067, "perte": 0.114, "coupe": 0.20}, "protection": {"perte": 0.166}, "tresor": {"an": -0.024, "perte": 0.046, "coupe": 0.086}},
    "ibkr": {"robot": {"an": 0.12, "perte": 0.17, "coupe": 0.25}, "base": {"an": -0.069, "perte": 0.22, "coupe": 0.384}, "zone": {"an": -0.053, "perte": 0.153, "coupe": 0.286},
             "soir": {"an": -0.066, "perte": 0.115, "coupe": 0.20}, "protection": {"perte": 0.17}, "deux_ans": {"an": -0.034, "perte": 0.066, "coupe": 0.113},
             "mois": {"an": -0.047, "perte": 0.103, "coupe": 0.183}, "fonds": {"an": -0.016, "perte": 0.047, "coupe": 0.083}}}
_rejeu = {}


def pc(x: float, d: int = 1) -> str:
    return f"{x * 100:.{d}f}".replace(".", ",").replace("-", "−") + " %"


def quotidien(jours: list, cumul: dict) -> dict:
    """{stratégie: [gain de chaque jour, en part du compte]}. `jours` : [(jour, capital)] ; `cumul` : {stratégie: {jour: gain total en dollars}}. Le reste revient à Dual Momentum."""
    out = {k: [] for k in ("base", *cumul)}
    for (a, va), (b, vb) in zip(jours, jours[1:]):
        autres = 0.0
        for k, c in cumul.items():
            avant = max((j for j in c if j <= a), default=None)
            ici = max((j for j in c if j <= b), default=None)
            g = ((c[ici] if ici else 0.0) - (c[avant] if avant else 0.0)) / va
            out[k].append(g)
            autres += g
        out["base"].append(vb / va - 1 - autres)
    return out


def perte(gains: list) -> float:
    """Recul actuel depuis le plus haut, en part du compte."""
    total = haut = 0.0
    for g in gains:
        total += g
        haut = max(haut, total)
    return haut - total


def juger(gains: list, lim: dict) -> dict:
    n, p = len(gains), perte(gains)
    an, trois = (sum(gains[-AN:]) if n >= AN else None), (sum(gains[-3 * AN:]) if n >= 3 * AN else None)
    rouge = "coupe" in lim and (p >= lim["coupe"] or trois is not None and trois < 0)
    orange = p >= lim["perte"] or an is not None and "an" in lim and an < lim["an"]
    detail = f"Recul actuel {pc(p)}, alerte à {pc(lim['perte'], 0)}" + (f", coupure à {pc(lim['coupe'], 0)}" if "coupe" in lim else "")
    if an is not None:
        detail += f". Sur 12 mois : {'+' if an > 0 else ''}{pc(an)}"
    elif not rouge and not orange:
        detail += ". Trop tôt pour juger le gain"
    return {"n": "r" if rouge else "o" if orange else "v", "perte": round(p, 4), "an": None if an is None else round(an, 4), "seances": n, "d": detail}


def bilan(version: str, jours: list, cumul: dict) -> dict:
    lim = LIMITES[version]
    q = quotidien(jours, {k: v for k, v in cumul.items() if k in lim})
    out = {k: juger(v, lim[k]) for k, v in q.items()}
    v, h = [x[1] for x in jours], 0.0
    for x in v:
        h = max(h, x)
    p, n = 1 - v[-1] / h, len(v) - 1
    r = juger([0.0] * n, {"perte": 1.0})
    l, an = lim["robot"], v[-1] / v[-1 - AN] - 1 if n >= AN else None
    r.update(n="r" if p >= l["coupe"] else "o" if p >= l["perte"] or an is not None and an < l["an"] else "v", perte=round(p, 4), an=None if an is None else round(an, 4),
             d=f"Recul actuel {pc(p)}, alerte à {pc(l['perte'], 0)}, arrêt conseillé à {pc(l['coupe'], 0)}" + (f". Sur 12 mois : {'+' if an > 0 else ''}{pc(an)}" if an is not None else ". Trop tôt pour juger le gain"))
    return {"robot": r, **out}


def cumul_des_trades(resultats: dict, dernier: str) -> dict:
    """Gains au jour où chaque trade finit ; le gain en cours compte pour le dernier jour."""
    out = {}
    for k, r in resultats.items():
        c, total = {}, 0.0
        for t in r["trades"]:
            total += t["gain"]
            c[t["j"]] = total
        c[max([dernier, *c])] = total + r["ouvert"]
        out[k] = c
    return out


# --- le réel contre la simulation, sur les mêmes séances

def rejouer(dc, fin: date) -> dict:
    """{séance: {zone: gain par fois le capital, sens: [positions prises], soir: gain de la nuit suivante ou None}} sur les dernières séances terminées, `fin` comprise."""
    d = bz.minutes(dc, datetime.combine(fin, datetime.min.time(), bz.NY) - timedelta(days=75), datetime.combine(fin, datetime.min.time(), bz.NY) + timedelta(hours=16), DataFeed.SIP)
    jours = [(j, g.set_index("minute")) for j, g in d.groupby("jour")]
    out, passees, veille = {}, [], None
    for i, (j, g) in enumerate(jours):
        s = zs.seance(g)
        if veille and j >= DEPUIS:
            r = {"zone": None, "sens": [], "soir": None}
            if s and len(passees) >= zs.MEMOIRE:
                pos, entree, r["zone"] = 0, 0.0, 0.0
                for m in (*zs.CONTROLES, 388):
                    b = g[g.index < m]
                    px = float(b.close.iloc[-1])
                    n = zs.decider(pos, px, *zs.bornes(passees, float(g.open.iloc[0]), veille, m), zs.vwap(b)) if m != 388 else 0
                    if n != pos:
                        r["zone"] += (pos * (px / entree - 1) - COUT if pos else 0.0) - (COUT if n else 0.0)
                        entree, pos = px, n
                        if n:
                            r["sens"].append(n)
            if i + 1 < len(jours) and len(g) >= 180:
                px = float(g.close.iloc[-2])
                if bot_soir.place(px, float(g.high.iloc[:-1].max()), float(g.low.iloc[:-1].min())) < bot_soir.SEUIL:
                    r["soir"] = float(jours[i + 1][1].open.iloc[0]) / px - 1 - 2 * COUT
                else:
                    r["soir"] = 0.0
            out[j.isoformat()] = r
        if s:
            passees.append(s)
        veille = float(g.close.iloc[-1])
    return dict(sorted(out.items())[-SEANCES:])


def comparer(rejeu: dict, resultats: dict, levier: float) -> dict | None:
    """Écart entre les vrais trades et la simulation. Gains rapportés à une mise d'une fois le capital, pour ne pas confondre avec un manque de marge."""
    if not rejeu:
        return None
    out = {}
    for k, cle in (("zone", "a"), ("soir", "de")):
        vrais = {}
        for t in resultats[k]["trades"]:
            j = datetime.fromisoformat(t[cle]).astimezone(bz.NY).date().isoformat()
            x = vrais.setdefault(j, [0.0, []])
            x[0] += t["pct"] / levier
            x[1].append(t["sens"])
        lus = {j: r for j, r in rejeu.items() if r[k] is not None}
        autres = [j for j, r in lus.items() if (vrais.get(j, [0, []])[1] != r["sens"] if k == "zone" else bool(vrais.get(j)) != bool(r["soir"]))]
        reel, sim = sum(vrais.get(j, [0.0])[0] for j in lus), sum(r[k] for r in lus.values())
        out[k] = {"jours": len(lus), "reel": round(reel, 5), "simule": round(sim, 5), "differents": autres, "n": "o" if len(autres) >= 3 or abs(reel - sim) > 0.015 else "v"}
    return out


def controle(dc, resultats: dict, levier: float, maintenant: datetime) -> dict | None:
    """Une fois par séance : le rejeu ne change qu'après la clôture (les barres complètes arrivent 15 minutes plus tard)."""
    fin = maintenant.date() if maintenant.hour * 60 + maintenant.minute >= 16 * 60 + 25 else maintenant.date() - timedelta(days=1)
    if fin < DEPUIS:
        return None
    if _rejeu.get("fin") != fin:
        _rejeu.update(r=rejouer(dc, fin), fin=fin)
    return comparer(_rejeu["r"], resultats, levier)


def resume(sante: dict | None, ctrl: dict | None, noms: dict) -> str:
    """Une ligne pour la notification du mois."""
    if not sante:
        return "Santé des stratégies illisible."
    rouges, oranges = ([noms.get(k, k) for k, v in sante.items() if v["n"] == c and k != "robot"] for c in "ro")
    t = [{"r": "Recul du robot au-delà de 25 % : arrêt conseillé", "o": "Robot entier à surveiller"}.get(sante["robot"]["n"])]
    t += ["À couper : " + ", ".join(rouges) if rouges else None, "À surveiller : " + ", ".join(oranges) if oranges else None]
    t += ["Réel différent de la simulation : " + ", ".join(noms.get(k, k) for k, v in ctrl.items() if v["n"] != "v")] if ctrl and any(v["n"] != "v" for v in ctrl.values()) else []
    return ". ".join(x for x in t if x) + "." if any(t) else "Stratégies : rien d'anormal."
