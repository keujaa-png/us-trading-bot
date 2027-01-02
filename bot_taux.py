"""Trésor américain en futures, chez IBKR seulement (choix de Jack, 2 janv. 2027). Deux règles indépendantes, sur deux contrats différents.

1. Tendance du 2 ans (contrat ZT) : 3 fois le capital, à l'achat si le 2 ans (SHY) a battu l'argent placé à court terme (BIL) sur 9 et 12 mois,
   à la vente s'il a fait moins bien sur les deux, rien si les deux ne sont pas d'accord. Décidé à la dernière clôture du mois.
2. Fin de mois (contrat UB, ou MWN dix fois plus petit si le compte est petit) : 30 % du capital, à l'achat pendant les 5 dernières séances du mois,
   à la vente pendant les 5 premières.

La position voulue se recalcule chaque jour à partir du calendrier et des prix : rien à sauvegarder, un passage manqué est rattrapé le lendemain.
Les contrats changent d'échéance tout seuls avant la livraison.

    COURTIER=ibkr python bot_taux.py --verifier     # signal, positions voulues, taille des contrats ; n'envoie RIEN
"""
import logging
import os
import sys
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from alpaca.common.exceptions import APIError
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest, MarketOrderRequest

import bot_zone as bz

DUREES = (189, 252)     # 9 et 12 mois, en séances
EXPO_2ANS = 3.0         # un contrat à 2 ans bouge très peu : 3 fois le capital reste un petit pari
EXPO_MOIS = 0.30
SEANCES = 5
ECART = 0.10            # en fin de mois, la taille du 2 ans est remise à jour au-delà de 10 % d'écart
DEUX_ANS, LONG = ("ZT",), ("UB", "MWN")
TITRES = tuple(x + s for x in DEUX_ANS + LONG for s in "+-")
log = logging.getLogger("Taux")


def calendrier(tc, jour) -> list:
    """Séances du début du mois en cours jusqu'à deux mois plus tard."""
    return [c.date for c in tc.get_calendar(GetCalendarRequest(start=jour.replace(day=1), end=jour + timedelta(days=62)))]


def place(jour, seances: list) -> tuple:
    """(rang de la séance dans son mois, nombre de séances du mois qui restent après elle)."""
    m = [s for s in seances if (s.year, s.month) == (jour.year, jour.month)]
    return sum(s <= jour for s in m), sum(s > jour for s in m)


def expo_mois(jour, seances: list) -> float:
    """Exposition voulue après la clôture de ce jour : achat avant les 5 dernières séances, vente à découvert avant les 5 premières."""
    rang, reste = place(jour, seances)
    if 1 <= reste <= SEANCES:
        return EXPO_MOIS
    return -EXPO_MOIS if reste == 0 or rang < SEANCES else 0.0


def clotures(dc) -> pd.DataFrame:
    """SHY et BIL, dividendes compris, avec le dernier prix comme clôture du jour."""
    now, titres = datetime.now(timezone.utc), ["SHY", "BIL"]
    d = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=titres, timeframe=TimeFrame.Day, start=now - timedelta(days=460),
                                           end=now.replace(hour=0, minute=0, second=0, microsecond=0), adjustment=Adjustment.ALL, feed=DataFeed.IEX)).df["close"].unstack(level=0)
    d.index = pd.DatetimeIndex(d.index).tz_convert(bz.NY).normalize().tz_localize(None)
    t = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=titres, feed=DataFeed.IEX))
    d.loc[pd.Timestamp(bz.datetime.now(bz.NY).date())] = {s: float(t[s].price) for s in titres}
    return d[titres].sort_index().dropna()


def signal_2ans(d: pd.DataFrame, jour, fin_de_mois: bool) -> float:
    """-1, 0 ou +1, tel que décidé à la dernière clôture de mois (aujourd'hui compris si c'est le dernier jour)."""
    x = (d.SHY / d.BIL)
    x = x[x.index <= pd.Timestamp(jour)] if fin_de_mois else x[x.index < pd.Timestamp(jour.replace(day=1))]
    if len(x) <= max(DUREES) or x.index[-1] < pd.Timestamp(jour) - timedelta(days=40):
        raise ValueError(f"{len(x)} jours de prix seulement")
    return float(sum(np.sign(x.iloc[-1] / x.iloc[-1 - n] - 1) for n in DUREES) / len(DUREES))


def ordre(tc, titre: str, nb: int, jour, action: str) -> bool:
    """nb signé, vu du robot : acheter « ZT- », c'est vendre le contrat."""
    ident = f"taux-{jour:%Y%m%d}-{titre}-{action}"
    try:
        o = tc.submit_order(MarketOrderRequest(symbol=titre, qty=abs(nb), side=OrderSide.BUY if nb > 0 else OrderSide.SELL, time_in_force=TimeInForce.DAY, client_order_id=ident))
    except APIError as e:
        if "client_order_id" in str(e):
            log.warning(f"{ident} déjà envoyé par un autre passage.")
        else:
            log.error(f"Ordre {ident} refusé : {e}")
        return False
    o = bz.attendre(tc, o.id, 12)
    if o.status != OrderStatus.FILLED:
        log.error(f"{ident} non exécuté (statut {o.status}).")
        return False
    log.info(f"{ident} : {nb:+d} {titre} à {float(o.filled_avg_price):.3f}")
    return True


def choisir(tc, contrats: tuple, expo: float, capital: float) -> tuple:
    """(titre, nombre de contrats) : le plus gros contrat dont il faut au moins deux exemplaires, sinon le plus petit."""
    cote = "+" if expo > 0 else "-"
    for c in contrats:
        n = abs(expo) * capital / tc.valeur(c + cote)
        if n >= 2 or c == contrats[-1]:
            return c + cote, int(round(n))


def aligner(tc, contrats: tuple, expo: float, capital: float, jour, retailler: bool = False):
    """Amène la position sur ces contrats à l'exposition voulue."""
    tenu = {p.symbol: int(round(float(p.qty))) for p in tc.get_all_positions() if p.symbol[:-1] in contrats}
    cote = "+" if expo > 0 else "-"
    bon = bool(expo) and len(tenu) == 1 and next(iter(tenu))[-1] == cote and not tc.a_rouler(next(iter(tenu)))
    if not tenu and not expo or bon and not retailler:
        return
    if bon:
        (t, q), = tenu.items()
        n = int(round(abs(expo) * capital / tc.valeur(t)))
        if n and abs(n - q) > max(ECART * q, 0.5):
            ordre(tc, t, n - q, jour, "taille")
        return
    for t, q in tenu.items():
        if not ordre(tc, t, -q, jour, "fermer"):
            return                  # jamais deux positions à la fois ; nouvel essai demain
    if not expo:
        return
    t, n = choisir(tc, contrats, expo, capital)
    if n < 1:
        log.warning(f"Capital trop petit pour un contrat {t[:-1]} ({tc.valeur(t):,.0f} $) : pas de position.")
        return
    ordre(tc, t, n, jour, "ouvrir")


def agir(prevu=None):
    """75 s avant la clôture."""
    tc, dc = bz.clients()
    jour = bz.datetime.now(bz.NY).date()
    if not tc.get_clock().is_open:
        return
    seances = calendrier(tc, jour)
    if len(seances) < 15 or jour not in seances:
        log.error("Calendrier de la Bourse incomplet : positions sur le Trésor inchangées.")
        return
    capital, dernier = float(tc.get_account().equity), place(jour, seances)[1] == 0
    aligner(tc, LONG, expo_mois(jour, seances), capital, jour)
    try:
        s = signal_2ans(clotures(dc), jour, dernier)
    except Exception as e:
        log.error(f"Signal du 2 ans illisible ({type(e).__name__} {e}) : position inchangée.")
        return
    log.info(f"Trésor : 2 ans {s:+.0f} (3x le capital), fin de mois {expo_mois(jour, seances):+.0%}")
    aligner(tc, DEUX_ANS, EXPO_2ANS * s, capital, jour, retailler=dernier)


def anomalies(tc, jour, part: dict) -> list:
    """Après la clôture."""
    seances, r = calendrier(tc, jour), []
    e, tenu = expo_mois(jour, seances), {k: v for k, v in part.items() if k[:-1] in LONG}
    if e and tenu and set(k[-1] for k in tenu) != {"+" if e > 0 else "-"} or not e and tenu:
        r.append(f"Trésor de fin de mois : position {', '.join(tenu)} anormale après la clôture.")
    for c, maxi in ((DEUX_ANS, 1.25 * EXPO_2ANS), (LONG, 2 * EXPO_MOIS)):
        t = {k: v for k, v in part.items() if k[:-1] in c}
        if len(t) > 1 or sum(t.values()) > maxi:
            r.append("Trop de contrats sur le Trésor : " + ", ".join(f"{k} {v:.0%} du compte" for k, v in t.items()) + ".")
    return r


def rapport() -> str:
    import ibkr
    tc, _ = bz.clients()
    o = [x for x in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, limit=500, symbols=list(TITRES))) if float(x.filled_qty or 0) > 0]
    if not o:
        return "Trésor en futures : pas encore d'ordre."
    pos, txt = {p.symbol: p for p in tc.get_all_positions()}, []
    for nom, contrats in (("2 ans", DEUX_ANS), ("fin de mois", LONG)):
        gain = 0.0
        for c in contrats:
            for s, cote in (("+", 1), ("-", -1)):
                v = lambda x: float(x.filled_qty) * float(x.filled_avg_price) * ibkr.FUTURES[c][1]
                flux = sum(v(x) * (1 if x.side == OrderSide.SELL else -1) for x in o if x.symbol == c + s)
                gain += cote * (flux + (float(pos[c + s].market_value) if c + s in pos else 0))
        txt.append(f"{nom} {gain:+,.0f} $")
    return "Trésor en futures, avant frais : " + ", ".join(txt)


def verifier():
    tc, dc = bz.clients()
    jour = bz.datetime.now(bz.NY).date()
    seances, capital = calendrier(tc, jour), float(tc.get_account().equity)
    log.info(f"Fin de mois : exposition voulue {expo_mois(jour, seances):+.0%} du capital.")
    log.info(f"2 ans : signal {signal_2ans(clotures(dc), jour, place(jour, seances)[1] == 0):+.0f}.")
    for c, e in ((DEUX_ANS, EXPO_2ANS), (LONG, EXPO_MOIS)):
        t, n = choisir(tc, c, e, capital)
        log.info(f"{t[:-1]} : {tc.valeur(t):,.0f} $ par contrat, il en faudrait {n}.")
    log.info("Aucun ordre envoyé.")


if __name__ == "__main__":
    if not bz.FUTURES:
        sys.exit("bot_taux.py ne sert qu'à la version IBKR (COURTIER=ibkr).")
    if "--verifier" in sys.argv:
        verifier()
    else:
        print(__doc__)
