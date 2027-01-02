"""Données de l'app de suivi (dossier app/) : compte, courbe, résultat par stratégie, positions, ordres, prochains rendez-vous.

    python suivi.py            # écrit etat.json et l'affiche en résumé ; n'envoie aucun ordre

lanceur.py appelle publier() toutes les 5 minutes en séance, toutes les heures sinon. Le fichier part sur la branche `donnees`, lue par l'app.
Compte PAPER : ces données sont publiques, comme le dépôt.
Le capital affiché ajoute les dividendes payés par les ETF, nets d'impôt : le compte paper ne les verse pas. `compte.alpaca` est la valeur brute.
"""
import base64
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone

import requests

from alpaca.data.enums import Adjustment, CorporateActionsType, DataFeed
from alpaca.data.historical.corporate_actions import CorporateActionsClient
from alpaca.data.requests import CorporateActionsRequest, StockBarsRequest, StockSnapshotRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.enums import OrderSide, QueryOrderStatus
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest

import base_strategy as bs
import bot_base
import bot_protection as bp
import bot_soir
import bot_tresor as bt
import bot_zone as bz
import regime
import sante

log = logging.getLogger("Suivi")
PAPER = "https://paper-api.alpaca.markets/v2"
DEPOT = os.getenv("GITHUB_REPOSITORY", "keujaa-png/us-trading-bot")
NOMS = ("base", "zone", "soir", "protection", "tresor")
RETENUE = 0.30          # impôt américain prélevé à la source sur les dividendes d'un résident de Hong Kong (pas de convention fiscale)
EXONERES = {"BIL", "IEF"}       # intérêts de bons du Trésor (« qualified interest income », ~100 % selon State Street et iShares) : pas de retenue


def _gh(methode, chemin, **corps):
    return requests.request(methode, f"https://api.github.com/repos/{DEPOT}/{chemin}", timeout=20, json=corps or None,
                            headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})


def historique(periode, pas, **plus):
    r = requests.get(f"{PAPER}/account/portfolio/history", params={"period": periode, "timeframe": pas, **plus}, timeout=20,
                     headers={"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]})
    r.raise_for_status()
    j = r.json()
    return [(t, float(e)) for t, e in zip(j.get("timestamp") or [], j.get("equity") or []) if e]


def tous_les_ordres(tc) -> list:
    out, jusqua = {}, None
    while True:
        lot = tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.ALL, limit=500, until=jusqua))
        out.update({o.id: o for o in lot})
        if len(lot) < 500:
            return sorted(out.values(), key=lambda o: o.submitted_at)
        jusqua = lot[-1].submitted_at


def strategie(o) -> str:
    c = o.client_order_id or ""
    if o.symbol == bp.SYMBOLE or c.startswith("prot-"):
        return "protection"
    if o.symbol == bt.SYMBOLE or c.startswith("tres-"):
        return "tresor"
    if c.startswith("soir-"):
        return "soir"
    if c.startswith("zone-"):
        return "zone"
    return "base"


def resultats(ordres, positions) -> dict:
    """Trades fermés de zone, soir, protection et Trésor. Une position appartient à la stratégie qui l'a ouverte, même si une autre la solde."""
    out = {n: {"trades": [], "ouvert": 0.0} for n in NOMS[1:]}
    for sym, defaut in (*((t, None) for t in bz.TITRES), (bp.SYMBOLE, "protection"), (bt.SYMBOLE, "tresor")):
        qte, flux, mise, qui, debut = 0.0, 0.0, 0.0, None, None
        for o in sorted((o for o in ordres if o.symbol == sym and float(o.filled_qty or 0) > 0), key=lambda o: o.filled_at or o.submitted_at):
            q = float(o.filled_qty) * (1 if o.side == OrderSide.BUY else -1)
            prix = float(o.filled_avg_price)
            if qte == 0:
                qui, debut, flux, mise = defaut or strategie(o), o.filled_at, 0.0, 0.0
                sens = (1 if q > 0 else -1) * (-1 if sym == bz.BAISSE else 1)      # SQQQ acheté = pari sur la baisse
            qte += q; flux -= q * prix; mise = max(mise, abs(qte) * prix)
            if abs(qte) < 1e-6:
                qte = 0.0
                if qui in out:
                    out[qui]["trades"].append({"j": o.filled_at.astimezone(bz.NY).strftime("%Y-%m-%d"), "de": debut.isoformat(), "a": o.filled_at.isoformat(),
                                               "sens": sens, "gain": round(flux, 2), "pct": round(flux / mise, 5) if mise else 0})
        if qte and qui in out:
            out[qui]["ouvert"] = round(out[qui]["ouvert"] + flux + sum(float(p.market_value) for p in positions if p.symbol == sym), 2)
    for r in out.values():
        r["trades"].sort(key=lambda x: x["a"])
    return out


def essayer(quoi: str, f, defaut):
    """Une source en panne ne doit pas vider toute l'app."""
    try:
        return f()
    except Exception as e:
        log.warning(f"{quoi} illisible : {type(e).__name__}")
        return defaut


def tendance(c) -> dict:
    """Où en sont Dual Momentum et la tendance, avec les clôtures jusqu'à hier et le dernier prix."""
    sc = sum(c.iloc[-1] / c.iloc[-1 - n] - 1 for n in bs.LOOKBACKS) / len(bs.LOOKBACKS)
    return {"tendance": [{"s": a, "etf": b, "ecart": round(float(c[a].iloc[-1] / c[a].iloc[-bs.SMA_TREND:].mean() - 1), 4)} for a, b in bs.TREND_POCKETS],
            "filtres": bs.filtres(c, c.index[-1]),
            "classement": [{"s": k, "score": round(float(v), 4)} for k, v in sc[bs.OFFENSIVE].nlargest(5).items()]}


def dernier_controle(maintenant):
    """Dernier contrôle de la zone de bruit ; après un relais, on reprend celui que l'exécution précédente a publié."""
    if bz.DERNIER is None and os.getenv("GH_TOKEN"):
        r = _gh("GET", "contents/etat.json?ref=donnees")
        z = json.loads(base64.b64decode(r.json()["content"]))["signaux"]["zone"] if r.ok else None
        if z and datetime.fromisoformat(z["t"]).date() == maintenant.date():
            bz.DERNIER = z
    return bz.DERNIER


def completer(jours: list, capital: float, seances: list, maintenant) -> list:
    """Dernier point de la courbe : la séance en cours, en direct, ou la dernière séance finie tant qu'Alpaca ne l'a pas ajoutée (la nuit suivante)."""
    ouverte = maintenant.hour * 60 + maintenant.minute >= 570
    faites = [str(s) for s in seances if s < maintenant.date() or s == maintenant.date() and ouverte]
    if not faites or faites[-1] < str(maintenant.date()) and any(x[0] >= faites[-1] for x in jours):
        return jours
    return [x for x in jours if x[0] < faites[-1]] + [(faites[-1], round(capital, 2))]


def dividendes(ordres, annonces, credites, aujourdhui) -> list:
    """Dividendes réellement payés par les ETF détenus, nets d'impôt, que le compte n'a pas reçus (Alpaca ne les simule pas en paper).

    Y a droit ce qui est détenu à la clôture de la veille du détachement (ex_date). Compté le jour du paiement, jamais avant.
    `credites` : les dividendes qu'Alpaca aurait versés lui-même, à ne pas compter deux fois."""
    out = []
    for a in annonces:
        if not a.payable_date or a.payable_date > aujourdhui:
            continue
        q = sum(float(o.filled_qty or 0) * (1 if o.side == OrderSide.BUY else -1) for o in ordres if o.symbol == a.symbol and o.filled_at and o.filled_at.astimezone(bz.NY).date() < a.ex_date)
        if q > 1e-6 and not any(c["symbol"] == a.symbol and str(a.ex_date) <= c["date"] <= str(a.payable_date + timedelta(days=7)) for c in credites):
            out.append({"s": a.symbol, "ex": str(a.ex_date), "j": str(a.payable_date), "q": round(q, 4), "taux": float(a.rate), "net": round(q * float(a.rate) * (1 if a.symbol in EXONERES else 1 - RETENUE), 2)})
    return sorted(out, key=lambda x: (x["j"], x["s"]))


def lire_dividendes(ordres, debut: str, aujourdhui) -> list:
    cles = os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"]
    titres = sorted({o.symbol for o in ordres if o.filled_at})
    if not titres:
        return []
    try:
        lus = CorporateActionsClient(*cles).get_corporate_actions(CorporateActionsRequest(symbols=titres, types=[CorporateActionsType.CASH_DIVIDEND], start=datetime.fromisoformat(debut).date(), end=aujourdhui))
        c = requests.get(f"{PAPER}/account/activities/DIV", params={"after": debut}, timeout=20, headers={"APCA-API-KEY-ID": cles[0], "APCA-API-SECRET-KEY": cles[1]})
        c.raise_for_status()
        return dividendes(ordres, lus.data.get("cash_dividends", []), c.json(), aujourdhui)
    except Exception as e:          # source en panne : on garde les derniers publiés, sinon la perf ferait un faux saut
        log.warning(f"Dividendes illisibles ({type(e).__name__}) : derniers publiés conservés.")
        r = _gh("GET", "contents/etat.json?ref=donnees") if os.getenv("GH_TOKEN") else None
        return json.loads(base64.b64decode(r.json()["content"])).get("dividendes", []) if r is not None and r.ok else []


def avec_dividendes(jours: list, div: list) -> list:
    return [(j, round(v + sum(d["net"] for d in div if d["j"] <= j), 2)) for j, v in jours]


def etat(prochain=None) -> dict:
    tc, dc = bz.clients()
    maintenant = datetime.now(bz.NY)
    compte, positions, ordres = tc.get_account(), tc.get_all_positions(), tous_les_ordres(tc)
    capital = float(compte.equity)
    jours = [(datetime.fromtimestamp(t, bz.NY).strftime("%Y-%m-%d"), round(e, 2)) for t, e in historique("1A", "1D")]
    intra = essayer("Courbe du jour", lambda: [(t, round(e, 2)) for t, e in historique("1D", "5Min")], [])
    premier = next((o.filled_at for o in ordres if o.filled_at), None)
    debut = premier.astimezone(bz.NY).strftime("%Y-%m-%d") if premier else maintenant.strftime("%Y-%m-%d")
    avant = [x for x in jours if x[0] < debut][-1:]
    jours = avant + [x for x in jours if x[0] >= debut]
    seances = [c.date for c in tc.get_calendar(GetCalendarRequest(start=maintenant.date() - timedelta(days=12), end=maintenant.date()))]
    div = lire_dividendes(ordres, debut, maintenant.date())
    jours = avec_dividendes(completer(jours, capital, seances, maintenant), div)
    touche = sum(d["net"] for d in div)
    avant = sum(d["net"] for d in div if d["j"] < jours[-1][0]) if jours else 0      # pour le gain du jour : dividendes déjà payés la veille
    a = datetime.fromisoformat(jours[0][0]) if jours else maintenant
    d = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols="SPY", timeframe=TimeFrame.Day, start=a, adjustment=Adjustment.ALL, feed=DataFeed.IEX)).df
    spy = [(t.astimezone(bz.NY).strftime("%Y-%m-%d"), round(float(v), 2)) for (_, t), v in d["close"].items()]
    res = resultats(ordres, positions)
    cal = [c.date for c in tc.get_calendar(GetCalendarRequest(start=maintenant.date(), end=maintenant.date() + timedelta(days=40)))]
    fin_mois = next((x for x, y in zip(cal, cal[1:]) if x.month != y.month), None)
    q = dc.get_stock_snapshot(StockSnapshotRequest(symbol_or_symbols=bz.SYMBOLE, feed=DataFeed.IEX))[bz.SYMBOLE].daily_bar
    niveau = logging.getLogger("Protection").level
    logging.getLogger("Protection").setLevel(logging.CRITICAL)
    vix = bp.indices(maintenant, controle_age=False)
    logging.getLogger("Protection").setLevel(niveau)
    clotures = essayer("Clôtures", lambda: bot_base.fetch_closes(dc), None)
    part = essayer("Protection", lambda: bp.part_selon(clotures["SPY"]) if vix and vix[0] > vix[1] else 0.0, None)
    dm = essayer("Tendance", lambda: tendance(clotures), {})
    beta = {"SSO": 2, "QLD": 2, "BIL": 0, "IEF": 0, "GLD": 0, bp.SYMBOLE: 0, bt.SYMBOLE: 0, bz.HAUSSE: 3, bz.BAISSE: -3}
    return {
        "v": 1, "maj": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ouvert": bool(tc.get_clock().is_open), "debut": debut,
        "compte": {"capital": round(capital + touche, 2), "alpaca": round(capital, 2), "veille": float(compte.last_equity) + avant, "especes": float(compte.cash), "pouvoir": float(compte.buying_power),
                   "paper": True},
        "dividendes": div, "jours": jours, "intra": [(t, round(e + touche, 2)) for t, e in intra], "spy": spy, "mois": mois(jours, spy),
        "positions": [{"s": p.symbol, "q": float(p.qty), "val": round(float(p.market_value), 2), "part": round(float(p.market_value) / capital, 4), "prix": float(p.current_price),
                       "entree": float(p.avg_entry_price), "gain": round(float(p.unrealized_pl), 2), "gpct": round(float(p.unrealized_plpc), 4),
                       "jour": round(float(p.unrealized_intraday_pl or 0), 2), "qui": "protection" if p.symbol == bp.SYMBOLE else "tresor" if p.symbol == bt.SYMBOLE else "base" if p.symbol in bs.HOLDABLE else "qqq"} for p in positions],
        "ordres": [{"t": (o.filled_at or o.submitted_at).isoformat(), "s": o.symbol, "qui": strategie(o), "sens": 1 if o.side == OrderSide.BUY else -1, "q": float(o.filled_qty or o.qty or 0),
                    "prix": float(o.filled_avg_price) if o.filled_avg_price else None, "etat": o.status.value} for o in ordres[-150:]][::-1],
        "resultats": res,
        "signaux": {"zone": essayer("Dernier contrôle", lambda: dernier_controle(maintenant), None), "soir": {"place": round(bot_soir.place(q.close, q.high, q.low), 3), "seuil": bot_soir.SEUIL, "prix": q.close, "haut": q.high, "bas": q.low},
                    "vix": {"vix": vix[0], "vix3m": vix[1], "part": part} if vix else None, "tresor": essayer("Trésor", lambda: dict(zip(("achat", "vente"), (str(x) if x else None for x in bt.dates(maintenant.date(), bt.calendrier(tc, maintenant.date()))))), None), "base": {**dm, "fin_mois": str(fin_mois) if fin_mois else None}},
        "regime": {"bourse": essayer("Régime Bourse", lambda: regime.bourse(clotures, vix), None), "expo": round(sum(float(p.market_value) * beta.get(p.symbol, 1) for p in positions) / capital, 3)},
        "prochain": prochain,
        "sante": essayer("Santé des stratégies", lambda: sante.bilan("alpaca", jours, sante.cumul_des_trades(res, jours[-1][0])), None),
        "controle": essayer("Comparaison avec la simulation", lambda: sante.controle(dc, res, bz.LEVIER, maintenant), None),
    }


def deposer(nom: str, contenu, message: str):
    """Écrit un fichier sur la branche `donnees`, en gardant un seul commit pour ne pas gonfler le dépôt."""
    blob = _gh("POST", "git/blobs", content=base64.b64encode(contenu if isinstance(contenu, bytes) else contenu.encode()).decode(), encoding="base64")
    blob.raise_for_status()
    ref = _gh("GET", "git/ref/heads/donnees")
    arbre = {"tree": [{"path": nom, "mode": "100644", "type": "blob", "sha": blob.json()["sha"]}]}
    if ref.ok:
        arbre["base_tree"] = _gh("GET", f"git/commits/{ref.json()['object']['sha']}").json()["tree"]["sha"]
    t = _gh("POST", "git/trees", **arbre); t.raise_for_status()
    c = _gh("POST", "git/commits", message=message, tree=t.json()["sha"], parents=[]); c.raise_for_status()
    r = _gh("PATCH", "git/refs/heads/donnees", sha=c.json()["sha"], force=True) if ref.ok else _gh("POST", "git/refs", ref="refs/heads/donnees", sha=c.json()["sha"])
    r.raise_for_status()


def mois(jours: list, spy: list) -> list:
    """[(mois, perf, S&P 500)] à partir des capitaux de fin de journée ; le premier point est le capital de départ."""
    def par_mois(serie):
        out, base, dernier = {}, serie[0][1] if serie else 0, None
        for j, v in serie:
            if dernier and j[:7] != dernier[0][:7]:
                base = dernier[1]
            out[j[:7]] = v / base - 1 if base else 0
            dernier = (j, v)
        return out
    a, b = par_mois(jours), par_mois(spy)
    return [{"m": m, "p": round(v, 5), "spy": round(b[m], 5) if m in b else None} for m, v in a.items()]


def publier(prochain=None) -> dict:
    e = etat(prochain)
    if os.getenv("GH_TOKEN"):
        import notif
        e["push"] = notif.cle_publique()
        deposer("etat.json", json.dumps(e, separators=(",", ":"), ensure_ascii=False), "Suivi du compte paper")
    return e


if __name__ == "__main__":
    e = publier() if "--publier" in sys.argv else etat()
    with open("etat.json", "w") as f:
        json.dump(e, f, separators=(",", ":"), ensure_ascii=False)
    print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in e.items()})
