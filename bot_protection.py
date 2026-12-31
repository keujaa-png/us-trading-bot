"""Robot Alpaca « protection krach » : 10 ou 20 % du compte sur VIXY quand la panique commence. PAPER UNIQUEMENT.

Alerte = le VIX (peur à 1 mois) dépasse le VIX3M (peur à 3 mois) ; en temps normal, c'est l'inverse.
Achat seulement si le S&P 500 est aussi sous sa moyenne 50 jours : 10 %, et 20 % s'il est en plus sous sa moyenne 200 jours. Au-dessus de sa moyenne 50 jours, rien (fausse alerte).
Lecture 3 min avant la clôture, ordre 90 s avant : après que la zone de bruit a soldé, avant l'achat du soir, donc la protection est servie d'abord.
Tant que l'alerte dure, la position est ramenée à sa cible (10 ou 20 %) si elle s'en écarte de plus de 2 points. Fin de l'alerte : tout est vendu.
Sans lecture fiable du VIX ou du S&P 500, rien ne change.

    python bot_protection.py --verifier     # VIX, VIX3M, alerte ou non, VIXY sur le compte ; n'envoie RIEN
    python bot_protection.py --rapport      # résultat depuis le début
"""
import logging
import sys
import time
from datetime import datetime, timedelta

import requests

from alpaca.common.exceptions import APIError
from alpaca.data.enums import DataFeed
from alpaca.data.requests import StockLatestTradeRequest
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetOrdersRequest, MarketOrderRequest

import base_strategy as bs
import bot_base
import bot_zone as bz

SYMBOLE = "VIXY"
PART = 0.10             # part du capital pendant l'alerte (choix de Jack, 30 déc. 2026)
PART_FORTE = 0.20       # si le S&P 500 est aussi sous sa moyenne 200 jours (choix de Jack, 30 déc. 2026)
FILTRE = 50             # pas d'achat si le S&P 500 est au-dessus de sa moyenne sur 50 jours (choix de Jack, 31 déc. 2026)
ECART = 0.02            # réajustement au-delà de 2 points d'écart
FRAICHEUR = timedelta(minutes=45)      # Yahoo donne ces indices avec ~15 min de retard
log = logging.getLogger("Protection")
_lecture = {}           # {jour: (vix, vix3m, part voulue d'après le S&P 500 ou None si illisible)}


def _yahoo(hote):
    def lire_un(nom):
        m = requests.get(f"https://{hote}.finance.yahoo.com/v8/finance/chart/%5E{nom}", params={"interval": "1m", "range": "1d"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=6).json()["chart"]["result"][0]["meta"]
        return float(m["regularMarketPrice"]), datetime.fromtimestamp(m["regularMarketTime"], bz.NY)
    return lire_un


SOURCES = [("Yahoo", _yahoo("query1")), ("Yahoo (secours)", _yahoo("query2"))]      # Cboe refuse les lectures automatiques


def indices(maintenant, controle_age=True):
    """(VIX, VIX3M) de la première source valable, toutes deux lues au même endroit ; None sinon."""
    for nom, lire_un in SOURCES:
        try:
            (v, tv), (v3, t3) = lire_un("VIX"), lire_un("VIX3M")
        except Exception as e:
            log.warning(f"{nom} illisible : {type(e).__name__}")
            continue
        if not (5 < v < 200 and 5 < v3 < 200):
            log.warning(f"{nom} : valeurs impossibles ({v}, {v3}).")
        elif controle_age and maintenant - min(tv, t3) > FRAICHEUR:
            log.warning(f"{nom} : données trop vieilles ({min(tv, t3):%d/%m %H:%M}).")
        else:
            log.info(f"VIX {v:.2f} | VIX3M {v3:.2f} ({nom}, {min(tv, t3):%d/%m %H:%M}) -> {'ALERTE' if v > v3 else 'pas d alerte'}")
            return v, v3
    return None


def part_selon(c) -> float:
    """Part de VIXY pendant une alerte, d'après les clôtures du S&P 500 : 0 au-dessus de sa moyenne 50 jours, sinon 10 %, ou 20 % sous sa moyenne 200 jours."""
    if c.iloc[-1] >= c.iloc[-FILTRE:].mean():
        return 0.0
    return PART_FORTE if c.iloc[-1] < c.iloc[-bs.SMA_TREND:].mean() else PART


def part_voulue():
    """Même lecture du S&P 500 que Dual Momentum. None si illisible."""
    try:
        c = bot_base.fetch_closes(bz.clients()[1])["SPY"].iloc[-bs.SMA_TREND:]
        if len(c) < bs.SMA_TREND:
            raise ValueError(f"{len(c)} jours seulement")
    except Exception as e:
        log.error(f"S&P 500 illisible pour la protection ({type(e).__name__}) : position inchangée aujourd'hui.")
        return None
    part = part_selon(c)
    log.info(f"S&P 500 (SPY) {c.iloc[-1]:.2f}, moyenne {FILTRE} j {c.iloc[-FILTRE:].mean():.2f}, moyenne 200 j {c.mean():.2f} -> {part:.0%} de VIXY en cas d'alerte VIX")
    return part


def signal(maintenant):
    """(VIX, VIX3M, part voulue) ; le S&P n'est lu que pendant une alerte."""
    x = indices(maintenant)
    return x and (*x, part_voulue() if x[0] > x[1] else 0.0)


def lire(prevu=None):
    """3 min avant la clôture : lit le signal, en réessayant pendant 40 s au plus."""
    fin = time.monotonic() + 40
    while True:
        maintenant = bz.datetime.now(bz.NY)
        x = signal(maintenant)
        if x:
            _lecture.clear(); _lecture[maintenant.date()] = x
            return
        if time.monotonic() > fin:
            log.error("VIX illisible : la protection ne changera rien aujourd'hui.")
            return
        bz.time.sleep(8)


def position(tc) -> int:
    return next((int(round(float(p.qty))) for p in tc.get_all_positions() if p.symbol == SYMBOLE), 0)


def agir(prevu=None):
    """90 s avant la clôture : aligne VIXY sur l'alerte du jour."""
    tc, dc = bz.clients()
    maintenant = bz.datetime.now(bz.NY)
    if not tc.get_clock().is_open:
        return
    x = _lecture.get(maintenant.date()) or signal(maintenant)      # lu à l'instant si un relais est passé entre-temps
    if not x:
        log.warning("Pas de lecture du VIX aujourd'hui : position inchangée.")
        return
    qte, part = position(tc), x[2]
    if not qte and not part:
        log.info("S&P 500 illisible : pas d'achat." if part is None else "Alerte VIX, mais S&P 500 au-dessus de sa moyenne 50 jours : pas d'achat." if x[0] > x[1] else "Pas d'alerte, pas de protection en cours.")
        return
    compte = tc.get_account(); capital = float(compte.equity)
    if part != 0:
        prix = float(dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=SYMBOLE, feed=DataFeed.IEX))[SYMBOLE].price)
        part = min(qte * prix / capital, PART_FORTE) if part is None else part
        delta = int(capital * part // prix) - qte
        if qte and abs(delta) * prix <= ECART * capital:
            log.info(f"Alerte en cours, protection déjà en place ({qte} {SYMBOLE}, cible {part:.0%}).")
            return
        if delta > 0:
            delta = min(delta, int(float(compte.buying_power) * 0.95 / 2 // prix))      # /2 : VIXY peut ne pas être finançable à crédit
    else:
        delta = -qte
    if not delta:
        log.warning("Pouvoir d'achat insuffisant pour la protection.")
        return
    ident = f"prot-{maintenant:%Y%m%d}-{'achat' if delta > 0 else 'vente'}"
    try:
        o = tc.submit_order(MarketOrderRequest(symbol=SYMBOLE, qty=abs(delta), side=OrderSide.BUY if delta > 0 else OrderSide.SELL,
                                               time_in_force=TimeInForce.DAY, client_order_id=ident))
    except APIError as e:
        log.warning(f"{ident} déjà envoyé par un autre passage." if "client_order_id" in str(e) else f"Ordre {ident} refusé : {e}")
        return
    o = bz.attendre(tc, o.id, 20)
    log.info(f"{ident} : {delta:+d} {SYMBOLE} à {float(o.filled_avg_price):.2f}" if o.status == OrderStatus.FILLED else f"{ident} non exécuté (statut {o.status}).")


def rapport() -> str:
    tc, _ = bz.clients()
    o = [x for x in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, limit=500, symbols=[SYMBOLE]))
         if (x.client_order_id or "").startswith("prot-") and float(x.filled_qty or 0) > 0]
    if not o:
        return "Protection krach : pas encore déclenchée."
    flux = sum(float(x.filled_qty) * float(x.filled_avg_price) * (1 if x.side == OrderSide.SELL else -1) for x in o)
    valeur = sum(float(p.market_value) for p in tc.get_all_positions() if p.symbol == SYMBOLE)
    return f"Protection krach : {len(o)} ordres, {'en position' if valeur else 'au repos'}, résultat {flux + valeur:+,.0f} $"


def verifier():
    tc, _ = bz.clients()
    for nom, f in SOURCES:
        try:
            log.info(f"{nom} : " + ", ".join(f"{i} {f(i)[0]:.2f} ({f(i)[1]:%d/%m %H:%M} NY)" for i in ("VIX", "VIX3M")))
        except Exception as e:
            log.error(f"{nom} illisible : {type(e).__name__} {e}")
    a = tc.get_asset(SYMBOLE)
    log.info(f"{SYMBOLE} : négociable {a.tradable}, finançable {a.marginable}, marge de maintien {getattr(a, 'maintenance_margin_requirement', '?')} % | en compte : {position(tc)}")
    indices(bz.datetime.now(bz.NY), controle_age=False)
    part_voulue()
    log.info("Aucun ordre envoyé.")


if __name__ == "__main__":
    if "--verifier" in sys.argv:
        verifier()
    elif "--rapport" in sys.argv:
        print(rapport())
    else:
        print(__doc__)
