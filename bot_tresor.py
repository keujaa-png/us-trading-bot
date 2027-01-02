"""Robot Alpaca « Trésor fin de mois » : TMF (obligations du Trésor à 20 ans et plus, x3) pendant les 5 dernières séances du mois. PAPER UNIQUEMENT.

Achat à la clôture quand il reste 5 séances dans le mois, vente à la dernière clôture. Un sixième du compte, soit une exposition de 50 % (choix de Jack, 2 janv. 2027).
Les fonds obligataires réajustent leurs portefeuilles en fin de mois, ce qui pousse les prix (Hartley et Schwarz, 2019). Pas de signal de marché : seul le calendrier compte.
Ordre 75 s avant la clôture : après la protection krach, avant l'achat du soir. Un achat manqué est rattrapé à la clôture suivante, une vente manquée aussi.
Une position en cours n'est pas réajustée.

    python bot_tresor.py --verifier     # calendrier, prochaines dates, TMF sur le compte ; n'envoie RIEN
    python bot_tresor.py --rapport      # résultat depuis le début
"""
import logging
import sys
from datetime import timedelta

from alpaca.common.exceptions import APIError
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest, MarketOrderRequest

import bot_zone as bz

SYMBOLE = "TMF"
SEANCES = 5             # séances détenues, les dernières du mois
EXPO = 0.5              # exposition au Trésor long, en fois le capital : un sixième du compte en TMF (x3)
log = logging.getLogger("Tresor")


def calendrier(tc, jour) -> list:
    """Séances à partir d'aujourd'hui, sur deux mois."""
    return [c.date for c in tc.get_calendar(GetCalendarRequest(start=jour, end=jour + timedelta(days=62)))]


def restantes(jour, seances: list) -> int:
    """Nombre de séances du même mois après `jour`."""
    return sum(1 for s in seances if s > jour and (s.year, s.month) == (jour.year, jour.month))


def voulu(jour, seances: list) -> bool:
    """Faut-il détenir TMF après la clôture de ce jour ?"""
    return 1 <= restantes(jour, seances) <= SEANCES


def dates(jour, seances: list) -> tuple:
    """(prochain achat, prochaine vente). `seances` commence aujourd'hui, donc le premier mois de la liste est celui en cours ; achat None s'il est déjà passé."""
    if not seances:
        return None, None
    m = [s for s in seances if (s.year, s.month) == (seances[0].year, seances[0].month)]
    return (m[-1 - SEANCES] if len(m) > SEANCES else None), m[-1]


def position(tc) -> int:
    return next((int(round(float(p.qty))) for p in tc.get_all_positions() if p.symbol == SYMBOLE), 0)


def agir(prevu=None):
    """75 s avant la clôture : achète ou vend TMF selon le calendrier."""
    tc, dc = bz.clients()
    maintenant = bz.datetime.now(bz.NY)
    if not tc.get_clock().is_open:
        return
    seances = calendrier(tc, maintenant.date())
    if len(seances) < 15:
        log.error(f"Calendrier de la Bourse incomplet ({len(seances)} séances) : position inchangée.")
        return
    garder, qte, reste = voulu(maintenant.date(), seances), position(tc), restantes(maintenant.date(), seances)
    if garder == (qte > 0):
        log.info(f"{reste} séances avant la fin du mois : {'TMF déjà en place' if qte else 'rien à faire'}.")
        return
    if garder:
        nb, _ = bz.taille(tc, dc, SYMBOLE, EXPO, nuit=True)
        if nb < 1:
            log.error("Pouvoir d'achat insuffisant pour le Trésor de fin de mois.")
            return
        delta = nb
    else:
        delta = -qte
    ident = f"tres-{maintenant:%Y%m%d}-{'achat' if delta > 0 else 'vente'}"
    try:
        o = tc.submit_order(MarketOrderRequest(symbol=SYMBOLE, qty=abs(delta), side=OrderSide.BUY if delta > 0 else OrderSide.SELL,
                                               time_in_force=TimeInForce.DAY, client_order_id=ident))
    except APIError as e:
        if "client_order_id" in str(e):
            log.warning(f"{ident} déjà envoyé par un autre passage.")
        else:
            log.error(f"Ordre {ident} refusé : {e}")
        return
    o = bz.attendre(tc, o.id, 12)
    if o.status == OrderStatus.FILLED:
        log.info(f"{ident} : {delta:+d} {SYMBOLE} à {float(o.filled_avg_price):.2f}")
    else:
        log.error(f"{ident} non exécuté (statut {o.status}).")


def anomalie(tc, jour, part: float) -> str | None:
    """Après la clôture : TMF est-il là quand il faut, et seulement quand il faut ?"""
    seances = calendrier(tc, jour)
    if len(seances) < 15:
        return None
    if part > 0.25:
        return f"{SYMBOLE} pèse {part:.0%} du compte au lieu d'environ {EXPO / 3:.0%}."
    if voulu(jour, seances) != (part > 0):
        return f"{SYMBOLE} {'absent' if not part else 'encore en compte'} après la clôture, à {restantes(jour, seances)} séances de la fin du mois."
    return None


def rapport() -> str:
    tc, _ = bz.clients()
    o = [x for x in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, limit=500, symbols=[SYMBOLE]))
         if (x.client_order_id or "").startswith("tres-") and float(x.filled_qty or 0) > 0]
    if not o:
        return "Trésor fin de mois : pas encore d'achat."
    flux = sum(float(x.filled_qty) * float(x.filled_avg_price) * (1 if x.side == OrderSide.SELL else -1) for x in o)
    valeur = sum(float(p.market_value) for p in tc.get_all_positions() if p.symbol == SYMBOLE)
    return f"Trésor fin de mois : {len(o)} ordres, {'en position' if valeur else 'au repos'}, résultat {flux + valeur:+,.0f} $"


def verifier():
    tc, dc = bz.clients()
    jour = bz.datetime.now(bz.NY).date()
    s = calendrier(tc, jour)
    a, v = dates(jour, s)
    log.info(f"Prochain achat : {f'{a:%d/%m/%Y}' if a else 'période en cours'} à la clôture, vente : {v:%d/%m/%Y}.")
    t = tc.get_asset(SYMBOLE)
    nb, prix = bz.taille(tc, dc, SYMBOLE, EXPO, nuit=True)
    log.info(f"{SYMBOLE} : négociable {t.tradable}, marge {getattr(t, 'margin_requirement_long', '?')} % | taille d'un achat aujourd'hui : {nb} à {prix:.2f} $ | en compte : {position(tc)}")
    log.info("Aucun ordre envoyé.")


if __name__ == "__main__":
    if "--verifier" in sys.argv:
        verifier()
    elif "--rapport" in sys.argv:
        print(rapport())
    else:
        print(__doc__)
