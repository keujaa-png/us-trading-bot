"""Données du compte IBKR pour l'app iPhone. Jamais pour un compte réel : la page qui les reçoit est publique.

Même format que suivi.py (version Alpaca). IBKR ne donne pas l'historique du capital : il est noté ici, dans etat/courbe-<compte>.json.
Envoi sur un « gist » GitHub avec GIST_TOKEN, une clé qui ne donne accès à rien d'autre (app.sh). Sans cette clé, rien ne part.
"""
import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone

import requests

from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.requests import StockBarsRequest, StockSnapshotRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.enums import OrderSide, QueryOrderStatus
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest

import base_strategy as bs
import bot_base
import bot_protection as bp
import bot_soir
import bot_taux as bx
import bot_tresor as bt
import bot_zone as bz
import ibkr
import regime
import sante
import suivi

log = logging.getLogger("Suivi")
FICHIER = "robots-ibkr.json"
POCHES = {**dict.fromkeys(bx.DEUX_ANS, "deux_ans"), **dict.fromkeys(bx.LONG + bx.CANADA + bx.AUSTRALIE, "mois"), **dict.fromkeys(bx.ACTIONS + bx.TORONTO + bx.DIX_ANS, "fonds")}
NOMS = ("zone", "soir", "protection", "deux_ans", "mois", "fonds")
ERREURS = []                # (heure, texte) des erreurs depuis le démarrage du serveur
_gist = None                # numéro du gist, trouvé au premier envoi


def masquer(texte: str) -> str:
    """L'app est publique : ni numéro de compte, ni clé, ni adresse de machine dans une alerte."""
    texte = re.sub(r"\b(?:D?U[A-Z]?|F|I)\d{5,}\b", "(compte)", texte)
    return re.sub(r"\b(?:gh[a-z]_|github_pat_)\w+|\b(?:PK|AK|CK)[A-Z0-9]{14,}\b|\b\d{1,3}(?:\.\d{1,3}){3}\b|\b(?=\w*\d)(?=\w*[a-z])(?=\w*[A-Z])\w{32,}\b", "***", texte)


_pays = {}


def pays(dc):
    """Bascule « pays » de Dual Momentum telle qu'elle serait ce soir ; relue une fois par jour."""
    jour = datetime.now(bot_base.NY).date()
    if _pays.get("jour") != jour:
        v = suivi.essayer("Pays", lambda: (lambda c: bs.bascule(c, c.index[-1]))(bot_base.fetch_monde(dc)), None)
        if v is None:
            return None
        _pays.update(jour=jour, v={k: round(x, 4) if isinstance(x, float) else x for k, x in v.items()})
    return _pays["v"]


class Carnet(logging.Handler):
    def emit(self, r):
        ERREURS.append((datetime.now(timezone.utc).isoformat(timespec="seconds"), masquer(f"{r.name} : {r.getMessage()}")[:300]))
        del ERREURS[:-15]


def strategie(titre: str, ident: str) -> str:
    nom = ibkr.racine(titre)[0]
    if nom in POCHES:
        return POCHES[nom]
    if titre == bp.SYMBOLE or ident.startswith("prot-"):
        return "protection"
    return next((n for n in ("soir", "zone") if ident.replace(ibkr.FILET, "zone-").startswith(n + "-")), "base")


def unite(tc, titre: str, prix: float) -> float:
    """Valeur en dollars d'une action ou d'un contrat à ce prix."""
    nom = ibkr.racine(titre)[0]
    return tc.montant(nom, prix) if nom else prix


def resultats(tc, ordres, positions) -> tuple[dict, dict]:
    """(trades finis et gain en cours par stratégie, {titre: (gain en cours, mise)}), avant frais. Une position appartient à la stratégie qui l'a ouverte."""
    out, lots = {n: {"trades": [], "ouvert": 0.0} for n in NOMS}, {}
    for titre in sorted({o.symbol for o in ordres if float(o.filled_qty or 0) > 0}):
        cote, qte, flux, mise, qui, debut = ibkr.racine(titre)[1], 0.0, 0.0, 0.0, None, None
        for o in sorted((o for o in ordres if o.symbol == titre and float(o.filled_qty or 0) > 0), key=lambda o: o.filled_at or o.submitted_at):
            q, v = float(o.filled_qty) * (1 if o.side == OrderSide.BUY else -1), unite(tc, titre, float(o.filled_avg_price))
            if qte == 0:
                qui, debut, flux, mise = strategie(titre, o.id), o.filled_at, 0.0, 0.0
            qte += q; flux -= q * v; mise = max(mise, abs(qte) * v)
            if abs(qte) < 1e-6:
                qte = 0.0
                if qui in out:
                    out[qui]["trades"].append({"j": o.filled_at.astimezone(bz.NY).strftime("%Y-%m-%d"), "de": debut.isoformat(), "a": o.filled_at.isoformat(),
                                               "sens": cote, "gain": round(cote * flux, 2), "pct": round(cote * flux / mise, 5) if mise else 0})
        if qte:
            gain = cote * (flux + sum(float(p.market_value) for p in positions if p.symbol == titre))
            lots[titre] = (gain, mise)
            if qui in out:
                out[qui]["ouvert"] = round(out[qui]["ouvert"] + gain, 2)
    for r in out.values():
        r["trades"].sort(key=lambda x: x["a"])
    return out, lots


def courbe(chemin: str, capital: float, seances: list, maintenant, gains: dict | None = None) -> dict:
    """Ajoute le capital du moment à l'historique : {depart: [jour, capital], jours: {jour: capital}, intra: [[heure, capital]], gains: {jour: {stratégie: gain total}}}."""
    try:
        with open(chemin) as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = {"depart": [str(maintenant.date()), round(capital, 2)], "jours": {}, "intra": []}
    ouverte = maintenant.hour * 60 + maintenant.minute >= 570
    faites = [str(s) for s in seances if s < maintenant.date() or s == maintenant.date() and ouverte]
    if faites and faites[-1] > h["depart"][0]:
        if faites[-1] not in h["jours"]:
            h["intra"] = []
        h["jours"][faites[-1]] = round(capital, 2)
        h.setdefault("gains", {})[faites[-1]] = gains or {}
        if faites[-1] == str(maintenant.date()) and maintenant.hour < 17:
            h["intra"].append([int(maintenant.timestamp()), round(capital, 2)])
    os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
    with open(chemin + ".tmp", "w") as f:
        json.dump(h, f)
    os.replace(chemin + ".tmp", chemin)         # jamais de fichier à moitié écrit
    return h


def etat(prochain=None) -> dict:
    tc, dc = bz.clients()
    maintenant = datetime.now(bz.NY)
    jour = maintenant.date()
    compte, positions = tc.get_account(), tc.get_all_positions()
    if not ibkr.est_paper(tc.compte):
        raise ibkr.Refus("Compte réel : rien n'est publié.")
    ordres = [o for o in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.ALL, limit=500)) if not o.id.startswith(ibkr.FILET) or float(o.filled_qty)]      # une sortie de secours qui n'a pas servi n'est pas un ordre annulé
    capital = compte.reel
    seances = [c.date for c in tc.get_calendar(GetCalendarRequest(start=jour - timedelta(days=12), end=jour))]
    res, lots = resultats(tc, ordres, positions)
    h = courbe(os.path.join(os.getenv("IBKR_JOURNAL", "etat"), f"courbe-{tc.compte}.json"), capital, seances, maintenant,
               {k: round(sum(t["gain"] for t in r["trades"]) + r["ouvert"], 2) for k, r in res.items()})
    jours = [tuple(h["depart"])] + sorted(h["jours"].items())
    d = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols="SPY", timeframe=TimeFrame.Day, start=datetime.fromisoformat(h["depart"][0]) - timedelta(days=8), adjustment=Adjustment.ALL, feed=DataFeed.IEX)).df
    spy = [(t.astimezone(bz.NY).strftime("%Y-%m-%d"), round(float(v), 2)) for (_, t), v in d["close"].items()]
    avant = [x for x in spy if x[0] <= h["depart"][0]][-1:]
    spy = [(h["depart"][0], x[1]) for x in avant] + [x for x in spy if x[0] > h["depart"][0]]
    cal = [c.date for c in tc.get_calendar(GetCalendarRequest(start=jour, end=jour + timedelta(days=40)))]
    fin_mois = next((x for x, y in zip(cal, cal[1:]) if x.month != y.month), None)
    q = suivi.essayer("QQQ", lambda: dc.get_stock_snapshot(StockSnapshotRequest(symbol_or_symbols=bz.SYMBOLE, feed=DataFeed.IEX))[bz.SYMBOLE].daily_bar, None)
    vix = suivi.essayer("VIX", lambda: bp.indices(maintenant, controle_age=False), None)
    clotures = suivi.essayer("Clôtures", lambda: bot_base.fetch_closes(dc), None)
    part = suivi.essayer("Protection", lambda: bp.part_selon(clotures["SPY"]) if vix and vix[0] > vix[1] else 0.0, None)
    beta = {**dict.fromkeys(("BIL", "IEF", "GLD", bp.SYMBOLE, *POCHES), 0), "SSO": 2, "QLD": 2, "MNQ": 1, "MES": 1, "SXM": 1}

    def ligne(p):
        nom, cote = ibkr.racine(p.symbol)
        gain, mise = lots.get(p.symbol, (float(p.unrealized_pl), float(p.market_value) - float(p.unrealized_pl)))
        return {"s": nom or p.symbol, "q": cote * float(p.qty), "val": round(cote * float(p.market_value), 2), "part": round(cote * float(p.market_value) / capital, 4), "prix": float(p.current_price),
                "gain": round(gain, 2), "gpct": round(gain / mise, 4) if mise else 0, "fut": bool(nom), "qui": POCHES.get(nom) or ("protection" if p.symbol == bp.SYMBOLE else "base" if p.symbol in bs.HOLDABLE else "qqq")}
    pos = [ligne(p) for p in positions]
    return {
        "v": 1, "courtier": "ibkr", "levier": ibkr.levier(), "maj": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ouvert": bool(tc.get_clock().is_open), "debut": h["depart"][0],
        "compte": {"capital": round(capital, 2), "veille": jours[-2][1] if len(jours) > 1 else jours[0][1], "especes": float(compte.cash), "pouvoir": float(compte.buying_power), "paper": True},
        "dividendes": [], "jours": jours, "intra": h["intra"], "spy": spy, "mois": suivi.mois(jours, spy) if len(jours) > 1 else [],
        "positions": pos,
        "ordres": [{"t": (o.filled_at or o.submitted_at).isoformat(), "s": ibkr.racine(o.symbol)[0] or o.symbol, "qui": strategie(o.symbol, o.id), "sens": ibkr.racine(o.symbol)[1] * (1 if o.side == OrderSide.BUY else -1),
                    "q": float(o.filled_qty) or float(o.qty), "prix": float(o.filled_avg_price) if o.filled_avg_price else None, "fut": bool(ibkr.racine(o.symbol)[0]),
                    "val": round(float(o.filled_qty) * unite(tc, o.symbol, float(o.filled_avg_price)), 2) if o.filled_avg_price else None, "etat": o.status.value} for o in ordres[:150]],
        "resultats": res,
        "signaux": {"zone": bz.DERNIER, "soir": {"place": round(bot_soir.place(q.close, q.high, q.low), 3), "seuil": bot_soir.SEUIL, "prix": q.close, "haut": q.high, "bas": q.low} if q else None,
                    "vix": {"vix": vix[0], "vix3m": vix[1], "part": part} if vix else None,
                    "mois": suivi.essayer("Fin de mois", lambda: dict(zip(("achat", "vente"), (str(x) if x else None for x in bt.dates(jour, bt.calendrier(tc, jour))))), None),
                    "base": {**suivi.essayer("Tendance", lambda: suivi.tendance(clotures), {}), "pays": pays(dc), "fin_mois": str(fin_mois) if fin_mois else None}},
        "regime": {"bourse": suivi.essayer("Régime Bourse", lambda: regime.bourse(clotures, vix), None), "expo": round(sum(p["part"] * beta.get(p["s"], 1) for p in pos), 3)},
        "prochain": prochain, "alertes": [{"t": t, "txt": x} for t, x in reversed(ERREURS)],
        "sante": suivi.essayer("Santé des stratégies", lambda: sante.bilan("ibkr", jours, {n: {j: g.get(n, 0.0) for j, g in h.get("gains", {}).items()} for n in NOMS}), None),
        "controle": suivi.essayer("Comparaison avec la simulation", lambda: sante.controle(dc, res, bz.LEVIER, maintenant), None),
    }


def deposer(contenu: str, cle: str):
    """Met à jour le gist, ou le crée la première fois."""
    global _gist
    def appel(methode, chemin, **corps):
        r = requests.request(methode, "https://api.github.com/" + chemin, json=corps or None, timeout=20, headers={"Authorization": f"Bearer {cle}", "Accept": "application/vnd.github+json"})
        r.raise_for_status()
        return r.json()
    if _gist is None:
        _gist = next((g["id"] for g in appel("GET", "gists?per_page=100") if FICHIER in g["files"]), None)
    fichier = {"files": {FICHIER: {"content": contenu}}}
    if _gist:
        appel("PATCH", f"gists/{_gist}", **fichier)
    else:
        _gist = appel("POST", "gists", public=True, description="Suivi du compte paper IBKR (app Mes robots)", **fichier)["id"]


def publier(prochain=None) -> bool:
    """Ne lève jamais d'erreur et ne dérange personne : les robots passent avant l'app."""
    cle = os.getenv("GIST_TOKEN", "").strip()
    try:
        e = etat(prochain)
        if cle:
            deposer(json.dumps(e, separators=(",", ":"), ensure_ascii=False), cle)
        return bool(cle)
    except Exception as e:
        log.warning("App non mise à jour : " + re.sub(r"(gh[a-z]_|github_pat_)\w+", "***", f"{type(e).__name__} {e}")[:200])
        return False
