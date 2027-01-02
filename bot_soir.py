"""Robot Alpaca « achat du soir » sur le Nasdaq 100. PAPER UNIQUEMENT (bot_zone.clients refuse l'argent réel).

Si QQQ finit la séance dans les 20 % du bas de sa journée, achat de TQQQ (Nasdaq x3) à 15h59 et revente à l'ouverture suivante.
Le soir, la zone de bruit a tout soldé (15h58) : le pouvoir d'achat emprunté est libre. L'emprunt de nuit est payant.

    python bot_soir.py --verifier     # signal des dernières séances ; n'envoie RIEN
    python bot_soir.py --rapport      # résultats depuis le début

La revente est déposée chez Alpaca dès la clôture : elle part à l'ouverture même si GitHub ne démarre pas le lendemain.
À 9h33, lanceur.py vérifie qu'il ne reste rien ; à 10h00, la zone de bruit solderait encore un éventuel reliquat.
Identifiants uniques (soir-date-action) : Alpaca refuse le doublon si deux passages se croisent.
"""
import logging
import sys
from datetime import timedelta

import pandas as pd

from alpaca.common.exceptions import APIError
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetOrdersRequest, MarketOrderRequest

import bot_zone as bz

SEUIL = 0.20            # clôture dans les 20 % du bas de la journée
EXPO = 1.0              # exposition visée, en fois le capital : un tiers du capital en TQQQ (choix de Jack, 30 déc. 2026)
log = logging.getLogger("SoirBot")


def place(prix: float, haut: float, bas: float) -> float:
    """0 = au plus bas de la journée, 1 = au plus haut."""
    return (prix - bas) / (haut - bas) if haut > bas else 0.5


def ordre(tc, titre: str, quantite: int, jour, action: str, attendre: bool = True):
    """quantite signée. Renvoie l'ordre, ou None s'il est refusé ou déjà passé."""
    ident = f"soir-{jour:%Y%m%d}-{action}"
    try:
        o = tc.submit_order(MarketOrderRequest(symbol=titre, qty=abs(quantite), side=OrderSide.BUY if quantite > 0 else OrderSide.SELL,
                                               time_in_force=TimeInForce.DAY, client_order_id=ident))
    except APIError as e:
        if "client_order_id" in str(e):
            log.warning(f"{ident} déjà envoyé par un autre passage : rien à refaire.")
        elif "buying power" in str(e) and quantite > 1 and not action.endswith("moitie"):
            log.warning(f"{ident} : {quantite:+d} {titre} refusé faute de pouvoir d'achat, essai avec la moitié.")
            return ordre(tc, titre, quantite // 2, jour, action + "-moitie", attendre)
        else:
            log.error(f"Ordre {ident} refusé : {e}")
        return None
    if attendre:
        o = bz.attendre(tc, o.id)
        if o.status == OrderStatus.FILLED:
            log.info(f"{ident} : {quantite:+d} {titre} à {float(o.filled_avg_price):.2f}")
        else:
            log.error(f"{ident} non exécuté (statut {o.status}).")
    return o


def achat(fermeture):
    """À 15h59 : achète si le signal est là, puis dépose la revente après la clôture."""
    tc, dc = bz.clients()
    maintenant = bz.datetime.now(bz.NY)
    if not tc.get_clock().is_open:
        log.info("Marché fermé : aucune action.")
        return
    if bz.positions(tc):
        log.error("Position sur le Nasdaq encore ouverte (zone de bruit non soldée) : pas d'achat du soir.")
        return
    b = bz.barres_du_jour(dc, maintenant)
    attendues = (fermeture - maintenant.replace(hour=9, minute=30, second=0, microsecond=0)).total_seconds() / 60
    if len(b) < 0.9 * attendues:
        log.error(f"Données incomplètes ({len(b)} minutes sur {attendues:.0f}) : pas d'achat du soir.")
        return
    prix = bz.dernier_prix(dc, b, maintenant)
    p = place(prix, max(float(b.high.max()), prix), min(float(b.low.min()), prix))
    log.info(f"{bz.SYMBOLE} {prix:.2f}, à {p:.0%} de l'amplitude du jour (achat sous {SEUIL:.0%})")
    if p >= SEUIL:
        return
    if not bz.sans_filet(tc):           # elle vendrait à 16h05 ce qu'on achète maintenant
        return
    nb, _ = bz.taille(tc, dc, bz.HAUSSE, EXPO, nuit=True)
    if nb < 1:
        log.warning("Pouvoir d'achat insuffisant : pas d'achat du soir.")
        return
    if ordre(tc, bz.HAUSSE, nb, maintenant, "achat") is None:
        return
    if bz.FUTURES:                      # déposée tout de suite pour l'ouverture suivante : un arrêt du serveur juste après l'achat ne laisse rien sans sortie
        qte = bz.positions(tc).get(bz.HAUSSE, 0)
        if qte > 0:
            try:
                o = tc.deposer_sortie(bz.HAUSSE, qte, f"soir-{maintenant:%Y%m%d}-vente")
                log.info(f"Revente de {qte} {bz.HAUSSE} déposée pour l'ouverture suivante (statut {o.status}).")
            except APIError as e:
                log.error(f"Revente du soir refusée : {e}")
        return
    attente = (fermeture + timedelta(seconds=45) - bz.datetime.now(bz.NY)).total_seconds()      # avant la clôture, la vente partirait aussitôt
    if attente > 0:
        bz.time.sleep(attente)
    qte = bz.positions(tc).get(bz.HAUSSE, 0)
    if qte > 0:
        o = ordre(tc, bz.HAUSSE, -qte, maintenant, "vente", attendre=False)
        if o is not None:
            log.info(f"Revente de {qte} {bz.HAUSSE} déposée pour l'ouverture suivante (statut {o.status}).")


def matin(prevu=None):
    """À 9h33 : la revente de l'ouverture doit être faite ; sinon, vente immédiate."""
    tc, _ = bz.clients()
    if not tc.get_clock().is_open:
        return
    for _ in range(12):
        pos = bz.positions(tc)
        if not pos:
            log.info("Aucune position du soir à solder.")
            return
        if not tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=list(bz.TITRES))):
            break
        bz.time.sleep(5)            # la revente est en cours d'exécution
    else:
        log.error("La revente déposée la veille est toujours en attente : je n'en ajoute pas une seconde.")
        return
    log.warning(f"{pos} toujours en compte après l'ouverture : soldé tout de suite.")
    for t, q in pos.items():
        ordre(tc, t, -q, bz.datetime.now(bz.NY), "matin" if len(pos) == 1 else f"matin-{t}")


def rapport() -> str:
    tc, _ = bz.clients()
    o = {x.client_order_id: x for x in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, limit=500, symbols=list(bz.TITRES)))
         if (x.client_order_id or "").startswith("soir-") and float(x.filled_qty or 0) > 0}
    achats = sorted(k for k in o if "-achat" in k); ventes = sorted((x.filled_at, float(x.filled_avg_price)) for k, x in o.items() if "-achat" not in k)
    r = []
    for k in achats:
        v = [p for t, p in ventes if t > o[k].filled_at]
        if v:
            r.append(v[0] / float(o[k].filled_avg_price) - 1)
    if not r:
        return "Achat du soir : aucune nuit terminée pour l'instant."
    r = pd.Series(r)
    return f"Achat du soir : {len(r)} nuits, {(1 + r).prod() - 1:+.2%} sur TQQQ avant intérêts, {(r > 0).mean():.0%} gagnantes, dernière {r.iloc[-1]:+.2%}"


def verifier():
    """Signal des 10 dernières séances complètes avec les données d'Alpaca. Aucun ordre."""
    _, dc = bz.clients()
    fin = bz.datetime.now(bz.NY)
    d = bz.minutes(dc, fin - timedelta(days=20), fin - bz.RETARD_SIP, bz.DataFeed.SIP)
    j = [(k, g) for k, g in d.groupby("jour") if g.minute.max() >= 200]
    for (k, g), suivant in list(zip(j, j[1:] + [None]))[-10:]:
        p = place(float(g.close.iloc[-1]), float(g.high.max()), float(g.low.min()))
        log.info(f"{k} : fin à {p:4.0%} de l'amplitude{' -> ACHAT' if p < SEUIL else ''}"
                 + (f", nuit {float(suivant[1].open.iloc[0]) / float(g.close.iloc[-1]) - 1:+.2%}" if p < SEUIL and suivant else ""))
    log.info("Aucun ordre envoyé.")


if __name__ == "__main__":
    if "--verifier" in sys.argv:
        verifier()
    elif "--rapport" in sys.argv:
        print(rapport())
    else:
        print(__doc__)
