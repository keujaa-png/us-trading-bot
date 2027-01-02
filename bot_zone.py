"""Robot « zone de bruit » sur le Nasdaq 100. Sur Alpaca : PAPER UNIQUEMENT. Avec COURTIER=ibkr, le compte et les ordres passent par ibkr.py.

Le signal se lit sur QQQ. L'ordre part sur TQQQ (Nasdaq x3) à la hausse et SQQQ (Nasdaq x3 inversé) à la baisse : à exposition
égale, Alpaca bloque moins de marge que pour QQQ, et il n'y a plus de vente à découvert.

    python bot_zone.py --verifier     # connexion, données et niveaux de la dernière séance ; n'envoie RIEN
    python bot_zone.py --controle     # un contrôle maintenant (appelé par lanceur.py à 10h00, 10h30, ... 15h30)
    python bot_zone.py --cloture      # solde la position (appelé à 15h58)
    python bot_zone.py --rapport      # résultats depuis le début, à partir des ordres du compte

La position est relue sur le compte à chaque passage : rien à sauvegarder entre deux exécutions.
Chaque ordre porte un identifiant unique (zone-date-heure-action) : Alpaca refuse le doublon si deux passages se croisent.
"""
import logging
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from alpaca.common.exceptions import APIError
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetOrdersRequest, MarketOrderRequest

import zone_strategy as zs

SYMBOLE = "QQQ"                  # le signal
HAUSSE, BAISSE, LEVIER, MARGE_MIN = "TQQQ", "SQQQ", 3, 50.0      # ce qu'on achète (choix de Jack, 30 déc. 2026)
FUTURES = os.getenv("COURTIER", "alpaca").strip().lower() == "ibkr" and os.getenv("IBKR_FUTURES", "oui").strip().lower() != "non"
if FUTURES:                      # chez IBKR : contrats à terme sur le Nasdaq (MNQ), acheteurs (« + ») ou vendeurs (« - »), pour libérer la marge (choix de Jack, 2 janv. 2027)
    HAUSSE, BAISSE, LEVIER, MARGE_MIN = "MNQ+", "MNQ-", 1, 5.0
TITRES = (SYMBOLE, HAUSSE, BAISSE)
EXPO_ZONE = 2.0                  # « au maximum permis » : la marge du compte limite à ~1x avec SSO et QLD en portefeuille, ~1,4x avec un seul, ~1,9x sans
RISQUE_JOUR = 0.025              # quand le Nasdaq s'agite, la taille baisse : 2,5 % du capital / écart type quotidien de QQQ sur 14 séances (choix de Jack, 30 déc. 2026)
EXPO_MAX = 2.0                   # jamais plus de 2x le capital sur le Nasdaq, quoi que dise le pouvoir d'achat
RETARD_SIP = timedelta(minutes=16)   # l'offre gratuite d'Alpaca exclut les 15 dernières minutes du flux complet
NY = ZoneInfo("America/New_York")
DERNIER = None                   # dernier contrôle, pour l'app de suivi
FINAL = {OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED, OrderStatus.EXPIRED}

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("ZoneBot")


def clients():
    load_dotenv()
    if os.getenv("PAPER_TRADING", "true").strip().lower() == "false":
        sys.exit("PAPER_TRADING=false : ce robot est en test et ne tourne qu'en paper. Arrêt.")
    cle, secret = os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"]
    marche, donnees = TradingClient(cle, secret, paper=True), StockHistoricalDataClient(cle, secret)
    if os.getenv("COURTIER", "alpaca").strip().lower() == "ibkr":
        import ibkr
        return ibkr.compte(marche, donnees), donnees
    return marche, donnees


def minutes(dc, debut: datetime, fin: datetime, flux: DataFeed) -> pd.DataFrame:
    """Barres d'une minute de la séance officielle, avec le jour et la minute depuis 9h30."""
    vide = pd.DataFrame(columns=["open", "high", "low", "close", "volume", "jour", "minute"])
    if fin <= debut:
        return vide
    d = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=SYMBOLE, timeframe=TimeFrame.Minute, start=debut, end=fin,
                                           adjustment=Adjustment.ALL, feed=flux)).df
    if d.empty:
        return vide
    d = d.xs(SYMBOLE, level=0)
    t = d.index.tz_convert(NY)
    d = d.assign(jour=t.date, minute=t.hour * 60 + t.minute - 570)
    return d[(d.minute >= 0) & (d.minute < zs.MINUTES)][vide.columns]


def seances_passees(dc, aujourdhui) -> tuple[list, float]:
    """Séances complètes précédentes et clôture de la veille."""
    fin = datetime.combine(aujourdhui, datetime.min.time(), NY)
    d = minutes(dc, fin - timedelta(days=35), fin, DataFeed.SIP)
    out = [zs.seance(g.set_index("minute")) for _, g in d.groupby("jour")]
    veille = d[d.jour == d.jour.max()]
    return [s for s in out if s], float(veille.close.iloc[-1])


def barres_du_jour(dc, maintenant: datetime) -> pd.DataFrame:
    """Flux complet jusqu'à il y a 16 min, puis flux IEX (temps réel gratuit) dont on remet le volume à l'échelle."""
    ouverture = maintenant.replace(hour=9, minute=30, second=0, microsecond=0)
    coupe = (maintenant - RETARD_SIP).replace(second=0, microsecond=0)
    sip = minutes(dc, ouverture, coupe - timedelta(seconds=1), DataFeed.SIP).set_index("minute")
    iex = minutes(dc, ouverture, maintenant, DataFeed.IEX).set_index("minute")
    if sip.empty:
        raise RuntimeError("Pas encore de barres complètes pour la séance du jour.")
    commun = iex.index.intersection(sip.index)
    ratio = sip.volume[commun].sum() / max(iex.volume[commun].sum(), 1) if len(commun) else 1.0
    recent = iex[iex.index > sip.index.max()].copy()
    recent["volume"] = recent["volume"] * ratio
    return pd.concat([sip, recent]).sort_index()


def dernier_prix(dc, barres: pd.DataFrame, maintenant: datetime) -> float:
    t = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=SYMBOLE, feed=DataFeed.IEX))[SYMBOLE]
    age = (maintenant - t.timestamp).total_seconds()
    if age <= 90:
        return float(t.price)
    log.warning(f"Dernier échange IEX vieux de {age:.0f} s : utilisation de la dernière barre.")
    return float(barres.close.iloc[-1])


def expo_visee(passees: list) -> float:
    """Exposition voulue au Nasdaq, en fois le capital, d'après l'agitation des 14 dernières séances ; 1x si elle est illisible."""
    c = np.array([s["cloture"] for s in passees[-15:]])
    agitation = float(np.std(c[1:] / c[:-1] - 1, ddof=1)) if len(c) >= 11 else 0.0
    if not 0.0005 < agitation < 0.2:
        log.warning(f"Agitation du Nasdaq illisible ({len(c)} séances, {agitation:.2%}) : exposition limitée à 1x.")
        return min(1.0, EXPO_ZONE)
    return min(EXPO_ZONE, RISQUE_JOUR / agitation)


def niveaux(dc, maintenant: datetime, minute: int) -> dict:
    passees, veille = seances_passees(dc, maintenant.date())
    b = barres_du_jour(dc, maintenant)
    b = b[b.index < minute]
    if 0 not in b.index:
        raise RuntimeError("La barre de 9h30 manque : aucun trade.")
    haut, bas = zs.bornes(passees, float(b.open.loc[0]), veille, minute)
    return {"haut": haut, "bas": bas, "vwap": zs.vwap(b), "barres": b, "expo": expo_visee(passees)}


def positions(tc) -> dict:
    """{titre: quantité} pour ce que la zone ou l'achat du soir peuvent détenir."""
    return {p.symbol: int(round(float(p.qty))) for p in tc.get_all_positions() if p.symbol in TITRES and round(float(p.qty))}


def sens(pos: dict) -> int:
    """+1 : gagne si QQQ monte, -1 : gagne s'il baisse, 0 : rien, ou un mélange anormal."""
    s = {int(np.sign(q)) * (-1 if t == BAISSE else 1) for t, q in pos.items()}
    return s.pop() if len(pos) == 1 else 0


def taille(tc, dc, titre: str, expo: float, nuit: bool = False) -> tuple[int, float]:
    """(quantité, prix) pour une exposition de `expo` fois le capital, sans dépasser 95 % de ce que la marge du titre permet."""
    compte = tc.get_account()
    pouvoir = float(compte.buying_power)
    if nuit and not FUTURES:
        pouvoir = min(pouvoir, float(getattr(compte, "regt_buying_power", None) or pouvoir))
    try:
        a = tc.get_asset(titre)
        marge = max(MARGE_MIN, float(a.margin_requirement_long or 100), float(a.maintenance_margin_requirement or 100))
    except Exception as e:
        log.warning(f"Marge de {titre} illisible ({type(e).__name__}) : comptée à 100 %.")
        marge = 100.0
    prix = tc.valeur(titre) if FUTURES else float(dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=titre, feed=DataFeed.IEX))[titre].price)
    montant = min(float(compte.equity) * min(expo, EXPO_MAX) / LEVIER, pouvoir * 0.95 * 50 / marge)      # le pouvoir d'achat suppose 50 % de marge
    return int(montant // prix), prix


def attendre(tc, ident, delai: int = 45):
    fin = time.time() + delai
    o = tc.get_order_by_id(ident)
    while o.status not in FINAL and time.time() < fin:
        time.sleep(1)
        o = tc.get_order_by_id(ident)
    return o


def ordre(tc, titre: str, quantite: int, action: str, maintenant: datetime) -> bool | None:
    """quantite signée. True : exécuté ; False : échec ; None : refusé faute de pouvoir d'achat."""
    ident = f"zone-{maintenant:%Y%m%d-%H%M}-{action}"
    try:
        o = tc.submit_order(MarketOrderRequest(
            symbol=titre, qty=abs(quantite), side=OrderSide.BUY if quantite > 0 else OrderSide.SELL,
            time_in_force=TimeInForce.DAY, client_order_id=ident))
    except APIError as e:
        if "client_order_id" in str(e):
            log.warning(f"{ident} déjà envoyé par un autre passage : rien à refaire.")
        elif "buying power" in str(e):
            log.warning(f"{ident} : {quantite:+d} {titre} refusé faute de pouvoir d'achat.")
            return None
        else:
            log.error(f"Ordre {ident} refusé : {e}")
        return False
    o = attendre(tc, o.id)
    if o.status == OrderStatus.FILLED:
        log.info(f"{ident} : {quantite:+d} {titre} à {float(o.filled_avg_price):.2f}")
        return True
    log.error(f"{ident} non exécuté (statut {o.status}).")
    return False


def solder(tc, pos: dict, action: str, h: datetime) -> bool:
    """Ferme tout ce qui est donné ; True si chaque ordre est exécuté."""
    vendre = lambda p, suffixe="": all([ordre(tc, t, -q, (action if len(pos) == 1 else f"{action}-{t}") + suffixe, h) for t, q in p.items()])
    fait = vendre(pos)
    if not fait and FUTURES and sans_filet(tc):      # au cas où IBKR bloquerait la vente à cause de la sortie de secours
        reste = positions(tc)
        fait = not reste or vendre(reste, "-bis")
        if not fait:
            filet(tc)
    if fait:
        sans_filet(tc)
    return fait


def filet(tc):
    """Futures : laisse chez IBKR une sortie de secours à 16h05. Si le serveur s'arrête en séance, la position ne passe pas la nuit."""
    if not FUTURES:
        return
    try:
        pos, poses = positions(tc), tc.filets()
        if len(pos) != 1 or pos == poses:
            return
        if poses and not tc.retirer_filets():
            raise RuntimeError("l'ancienne ne se laisse pas retirer")
        (titre, nb), = pos.items()
        h = datetime.now(NY)
        tc.deposer_sortie(titre, nb, f"filet-{h:%Y%m%d-%H%M%S}", h.replace(hour=16, minute=5, second=0, microsecond=0))
        log.info(f"Sortie de secours déposée chez IBKR pour 16h05 : {nb} {titre}.")
    except Exception as e:
        log.error(f"Sortie de secours non déposée ({type(e).__name__} {e}) : nouvel essai au prochain contrôle.")


def sans_filet(tc) -> bool:
    """Plus rien à protéger : retire la sortie de secours."""
    if not FUTURES:
        return True
    try:
        if tc.retirer_filets():
            return True
        raise RuntimeError("toujours en attente")
    except Exception as e:
        log.error(f"Sortie de secours non retirée ({type(e).__name__} {e}).")
        return False


def entrer(tc, dc, cible: int, h: datetime, expo: float):
    titre, nom = (HAUSSE, "hausse") if cible > 0 else (BAISSE, "baisse")
    nb, prix = taille(tc, dc, titre, expo)
    if nb < 1:
        log.warning("Pouvoir d'achat insuffisant : pas d'entrée.")
        return
    log.info(f"Entrée : {nb} {titre} à ~{prix:.2f}, soit {nb * prix * LEVIER / float(tc.get_account().equity):.2f}x le capital sur le Nasdaq (visé : {expo:.2f}x).")
    if ordre(tc, titre, nb, nom, h) is None and (nb < 2 or ordre(tc, titre, nb // 2, nom + "-moitie", h) is None):
        log.error(f"{titre} refusé deux fois faute de pouvoir d'achat : pas d'entrée.")
    filet(tc)


def controle(prevu: datetime | None = None):
    """Un contrôle. `prevu` = heure théorique ; les niveaux sont ceux de cette minute."""
    tc, dc = clients()
    if not tc.get_clock().is_open:
        log.info("Marché fermé : aucune action.")
        return
    maintenant = datetime.now(NY)
    prevu = prevu or maintenant
    minute = prevu.hour * 60 + prevu.minute - 570
    minute = minute // 30 * 30
    if minute not in zs.CONTROLES:
        log.info("Hors des heures de contrôle (10h00 à 15h30) : aucune action.")
        return
    n = niveaux(dc, maintenant, minute)
    prix = dernier_prix(dc, n["barres"], maintenant)
    pos = positions(tc)
    if pos and minute == zs.CONTROLES[0]:        # la stratégie ne garde rien la nuit : reliquat d'une clôture manquée
        log.warning(f"Position {pos} restée ouverte depuis une séance précédente : soldée d'abord.")
        if not solder(tc, pos, "reliquat", maintenant):
            return
        pos = {}
    if len(pos) > 1:
        log.error(f"Deux positions à la fois sur le Nasdaq {pos} : tout est soldé.")
        if not solder(tc, pos, "melange", maintenant):
            return
        pos = {}
    avant = sens(pos)
    cible = zs.decider(avant, prix, n["haut"], n["bas"], n["vwap"])
    log.info(f"{SYMBOLE} {prix:.2f} | zone {n['bas']:.2f} - {n['haut']:.2f} | VWAP {n['vwap']:.2f} | position {avant:+d} -> {cible:+d}")
    global DERNIER
    DERNIER = {"t": maintenant.isoformat(timespec="seconds"), "prix": prix, "haut": n["haut"], "bas": n["bas"], "vwap": n["vwap"], "position": cible, "expo": round(n["expo"], 2)}
    if cible == avant:
        filet(tc) if pos else sans_filet(tc)
        return
    h = prevu.replace(minute=(570 + minute) % 60, hour=(570 + minute) // 60)
    if pos and not solder(tc, pos, "sortie", h):
        return
    if cible:
        for _ in range(20):          # la sortie doit être visible sur le compte avant d'ouvrir l'autre sens
            if not positions(tc):
                break
            time.sleep(1)
        else:
            log.error("La position précédente n'est pas soldée : pas de nouvelle entrée.")
            return
        entrer(tc, dc, cible, h, n["expo"])


def cloture():
    tc, _ = clients()
    if not tc.get_clock().is_open:
        log.info("Marché fermé : aucune action.")
        return
    for essai in range(3):
        pos = positions(tc)
        if not pos:
            sans_filet(tc)
            log.info("Aucune position sur le Nasdaq : journée terminée à plat.")
            return
        solder(tc, pos, f"fin{essai}", datetime.now(NY))
        time.sleep(2)
    if positions(tc):
        log.error("ATTENTION : la position sur le Nasdaq n'a pas pu être soldée avant la clôture.")
        sys.exit(1)


def rapport() -> str:
    tc, _ = clients()
    ordres, jusqua = [], None
    while True:
        lot = tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, limit=500, symbols=list(TITRES), until=jusqua))
        ordres += lot
        if len(lot) < 500:
            break
        jusqua = lot[-1].submitted_at
    lignes = {}
    for o in {o.id: o for o in ordres}.values():
        if (o.client_order_id or "").startswith(("zone-", "filet-")) and float(o.filled_qty or 0) > 0:
            v = float(o.filled_qty) * float(o.filled_avg_price)
            gagne = 1 if o.symbol.endswith("-") else -1        # un contrat vendu gagne quand son prix baisse
            j = lignes.setdefault(o.filled_at.astimezone(NY).date(), [0.0, 0.0, 0])
            j[0] += (-v if o.side == OrderSide.SELL else v) * gagne
            j[1] = max(j[1], v)
            j[2] += 1
    if not lignes:
        return "Aucun trade pour l'instant."
    r = pd.Series({j: x[0] / x[1] for j, x in sorted(lignes.items())})
    eq = (1 + r).cumprod()
    txt = [f"{len(r)} jours tradés, du {r.index[0]} au {r.index[-1]}",
           f"Résultat cumulé : {eq.iloc[-1] - 1:+.2%} du montant engagé | jours gagnants {(r > 0).mean():.0%}",
           f"Perte maximale : {(1 - eq / eq.cummax().clip(lower=1)).max():.2%} | dernier jour {r.iloc[-1]:+.2%}"]
    return "\n".join(txt)


def verifier():
    """Test à blanc : rejoue la dernière séance complète avec les données d'Alpaca."""
    tc, dc = clients()
    compte = tc.get_account()
    log.info(f"Compte paper {compte.status.value} | marge x{compte.multiplier} | vente à découvert {'oui' if compte.shorting_enabled else 'NON'}")
    conf = tc.get_account_configurations()
    log.info(f"Pouvoir d'achat : {float(compte.buying_power) / float(compte.equity):.0%} du capital en séance, {float(compte.regt_buying_power or 0) / float(compte.equity):.0%} pour la nuit "
             f"| marge initiale {float(compte.initial_margin or 0) / float(compte.equity):.0%}, de maintien {float(compte.maintenance_margin or 0) / float(compte.equity):.0%} | multiplicateur max réglé : {conf.max_margin_multiplier}")
    for s in ("QQQ", "SSO", "QLD", "TQQQ", "SQQQ"):
        x = tc.get_asset(s)
        log.info(f"Marge {s} : " + ", ".join(f"{k} {v}" for k, v in x.model_dump().items() if "margin" in k))
    log.info("Positions : " + (", ".join(f"{p.symbol} {float(p.market_value) / float(compte.equity):.0%}" for p in tc.get_all_positions()) or "aucune")
             + " (en part du capital)")
    maintenant = datetime.now(NY)
    d = minutes(dc, maintenant - timedelta(days=40), datetime.now(timezone.utc) - RETARD_SIP, DataFeed.SIP)
    jours = [(j, g.set_index("minute")) for j, g in d.groupby("jour")]
    complets = [(j, g) for j, g in jours if zs.seance(g)]
    expo = expo_visee([zs.seance(g) for _, g in complets])
    log.info(f"Taille visée d'après l'agitation du Nasdaq : {expo:.2f}x le capital (risque de {RISQUE_JOUR:.1%} par jour, {EXPO_ZONE:g}x au plus)")
    for t in (HAUSSE, BAISSE):
        nb, px = taille(tc, dc, t, expo)
        log.info(f"{t} : négociable {tc.get_asset(t).tradable} ; la zone achèterait {nb} titres à ~{px:.2f}, soit {nb * px * LEVIER / float(compte.equity):.2f}x le capital sur le Nasdaq")
    j, g = complets[-1]
    passees = [zs.seance(x) for _, x in complets[:-1]]
    veille = float([x for k, x in jours if k < j][-1].close.iloc[-1])
    log.info(f"Rejeu du {j} ({len(passees)} séances d'historique) :")
    pos, entree, gain = 0, 0.0, 0.0
    for m in zs.CONTROLES:
        b = g[g.index < m]
        px, vw = float(b.close.iloc[-1]), zs.vwap(b)
        haut, bas = zs.bornes(passees, float(g.open.loc[0]), veille, m)
        n = zs.decider(pos, px, haut, bas, vw)
        log.info(f"  {(570 + m) // 60}h{(570 + m) % 60:02d} prix {px:.2f} | zone {bas:.2f}-{haut:.2f} | VWAP {vw:.2f} | {pos:+d} -> {n:+d}")
        if n != pos:
            gain += pos * (px / entree - 1) if pos else 0.0
            entree, pos = px, n
    if pos:
        gain += pos * (float(g.close.iloc[-1]) / entree - 1)
    log.info(f"  Résultat théorique du jour, avant frais : {gain:+.2%}. Aucun ordre envoyé.")


if __name__ == "__main__":
    if "--verifier" in sys.argv:
        verifier()
    elif "--controle" in sys.argv:
        controle()
    elif "--cloture" in sys.argv:
        cloture()
    elif "--rapport" in sys.argv:
        print(rapport())
    else:
        print(__doc__)
