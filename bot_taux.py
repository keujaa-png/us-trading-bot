"""Stratégies en futures, chez IBKR seulement (choix de Jack, 2 janv. 2027). Cinq règles indépendantes.

1. Tendance du 2 ans (ZT) : 3 fois le capital, à l'achat si le 2 ans (SHY) a battu l'argent placé à court terme (BIL) sur 9 et 12 mois,
   à la vente s'il a fait moins bien sur les deux, rien si les deux ne sont pas d'accord. Décidé à la dernière clôture du mois.
   Taux très agités (1979-82) : taille réduite pour que cette position ne bouge pas de plus de 8 % par an (choix de Jack, 2 janv. 2027).
2. Fin de mois, Trésor américain à 30 ans (UB, ou MWN dix fois plus petit si le compte est petit) : 30 % du capital, à l'achat pendant les 5 dernières séances du mois,
   à la vente pendant les 5 premières.
3. Fin de mois, obligations à 10 ans du Canada (CGB) et d'Australie (XT) : même règle, 65 % et 43 % du capital (tailles calées sur les ETF de l'étude).
4. Devancer les fonds de pension (Harvey, Mazzoleni et Melone, 2025) : S&P 500 (MES) contre Trésor à 10 ans (ZN). Un fonds 60/40 dont les actions ont trop monté
   va en vendre et acheter des obligations : on le fait avant lui. Moyenne de deux signaux (écart au-delà d'un seuil, rendez-vous de fin de mois), à demi-taille, revue chaque jour.
5. Le même calcul au Canada (choix de Jack, 2 janv. 2027) : indice S&P/TSX 60 (SXM) contre Trésor à 10 ans (ZN, ajouté à celui de la règle 4 ; CGB sert déjà à la règle 3).
   Signal tiré d'ETF de New York, sans abonnement aux prix de Toronto : EWC ramené en dollars canadiens par FXC, et IEF.

Tout se recalcule chaque jour à partir du calendrier et des prix : rien à sauvegarder, un passage manqué est rattrapé le lendemain.
Les contrats changent d'échéance tout seuls avant la livraison. IBKR_SANS=CGB,XT coupe les contrats cités.

    COURTIER=ibkr python bot_taux.py --verifier     # signaux, positions voulues, taille des contrats ; n'envoie RIEN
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
AGITATION_MAX, FENETRE = 0.08, 63      # plafond d'agitation annuelle de la position à 2 ans, mesurée sur 3 mois
EXPO_MOIS = 0.30
EXPO_CANADA, EXPO_AUSTRALIE = 0.65, 0.43
SEANCES = 5
ECART = 0.10            # la taille est remise à jour au-delà de 10 % d'écart
SEUILS = [i / 1000 for i in range(26)]      # fonds 60/40 qui rééquilibrent à partir de 0 à 2,5 % d'écart
ECHELLE, PLAFOND = 0.015, 3.0
TAILLE_FONDS = 0.5
ZN_POUR_IEF = 1.25      # le contrat ZN bouge de 0,80 quand IEF, l'ETF de l'étude, bouge de 1
SANS = {x.strip().upper() for x in os.getenv("IBKR_SANS", "").split(",") if x.strip()}
DEUX_ANS, LONG, CANADA, AUSTRALIE, ACTIONS, TORONTO, DIX_ANS = ("ZT",), ("UB", "MWN"), ("CGB",), ("XT",), ("MES",), ("SXM",), ("ZN",)
NOMS = {"ZT": "Trésor 2 ans", "UB": "Trésor 30 ans", "MWN": "Trésor 30 ans", "CGB": "Canada 10 ans", "XT": "Australie 10 ans", "MES": "S&P 500", "SXM": "Bourse de Toronto", "ZN": "Trésor 10 ans"}
TITRES = tuple(x + s for x in DEUX_ANS + LONG + CANADA + AUSTRALIE + ACTIONS + TORONTO + DIX_ANS if x not in SANS for s in "+-")
log = logging.getLogger("Taux")


def calendrier(tc, jour) -> list:
    """Séances du début du mois en cours jusqu'à deux mois plus tard."""
    return [c.date for c in tc.get_calendar(GetCalendarRequest(start=jour.replace(day=1), end=jour + timedelta(days=62)))]


def place(jour, seances: list) -> tuple:
    """(rang de la séance dans son mois, nombre de séances du mois qui restent après elle)."""
    m = [s for s in seances if (s.year, s.month) == (jour.year, jour.month)]
    return sum(s <= jour for s in m), sum(s > jour for s in m)


def expo_mois(jour, seances: list, taille: float = EXPO_MOIS) -> float:
    """Exposition voulue après la clôture de ce jour : achat avant les 5 dernières séances, vente à découvert avant les 5 premières."""
    rang, reste = place(jour, seances)
    if 1 <= reste <= SEANCES:
        return taille
    return -taille if reste == 0 or rang < SEANCES else 0.0


def clotures(dc, titres=("SHY", "BIL"), jours: int = 460) -> pd.DataFrame:
    """Clôtures, dividendes compris, avec le dernier prix comme clôture du jour."""
    now, titres = datetime.now(timezone.utc), list(titres)
    d = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=titres, timeframe=TimeFrame.Day, start=now - timedelta(days=jours),
                                           end=now.replace(hour=0, minute=0, second=0, microsecond=0), adjustment=Adjustment.ALL, feed=DataFeed.SIP)).df["close"].unstack(level=0)
    d.index = pd.DatetimeIndex(d.index).tz_convert(bz.NY).normalize().tz_localize(None)
    t = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=titres, feed=DataFeed.IEX))
    d.loc[pd.Timestamp(bz.datetime.now(bz.NY).date())] = {s: float(t[s].price) for s in titres}
    return d[titres].sort_index().dropna()


def canada(dc, jours: int = 1100) -> pd.DataFrame:
    """Actions canadiennes en dollars canadiens (EWC / FXC) et IEF. Flux complet : FXC s'échange trop peu sur IEX. Le dernier prix a un quart d'heure, le même pour les trois."""
    now, titres = datetime.now(timezone.utc), ["EWC", "FXC", "IEF"]
    lire = lambda pas, debut, fin: dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=titres, timeframe=pas, start=debut, end=fin, adjustment=Adjustment.ALL, feed=DataFeed.SIP)).df["close"].unstack(level=0)
    d = lire(TimeFrame.Day, now - timedelta(days=jours), now.replace(hour=0, minute=0, second=0, microsecond=0))
    d.index = pd.DatetimeIndex(d.index).tz_convert(bz.NY).normalize().tz_localize(None)
    jour = pd.Timestamp(bz.datetime.now(bz.NY).date())
    try:
        m = lire(TimeFrame.Minute, now - timedelta(hours=6), now - timedelta(minutes=16)).reindex(columns=titres)
        m = m[pd.DatetimeIndex(m.index).tz_convert(bz.NY).normalize().tz_localize(None) == jour]
    except KeyError:                            # aucun échange depuis 6 heures : week-end ou jour férié
        m = pd.DataFrame(columns=titres)
    d = d[d.index < jour]
    if len(m) and m[["EWC", "IEF"]].notna().any().all():      # sinon la dernière clôture reste celle d'hier, et `poids_fonds` refuse de décider
        d.loc[jour] = m.ffill().iloc[-1]
    d = d.sort_index().ffill(limit=2).dropna()
    return pd.DataFrame({"actions": d.EWC / d.FXC, "IEF": d.IEF})


def poids_fonds(d: pd.DataFrame, jour, seances: list) -> float:
    """Exposition en actions voulue après la clôture de ce jour (l'inverse en Trésor à 10 ans). `d` : actions puis obligations, dividendes compris, sur 2 ans au moins."""
    d = d[d.index <= pd.Timestamp(jour)]
    if len(d) < 400 or d.index[-1] != pd.Timestamp(jour):
        raise ValueError(f"{len(d)} jours de prix, dernier le {d.index[-1]:%d/%m/%Y}" if len(d) else "aucun prix")
    r = d.pct_change().fillna(0.0).to_numpy()
    derive = lambda w, x: w * (1 + x[0]) / (w * (1 + x[0]) + (1 - w) * (1 + x[1]))
    seuil = 0.0
    for s in SEUILS:                            # écart du fonds ce soir, pour chaque seuil de rééquilibrage
        w = 0.6
        for x in r:
            w = derive(w, x); e = w - 0.6
            if abs(e) > s:
                w = 0.6
        seuil += e / len(SEUILS)
    fin = np.append(d.index[1:].to_period("M") != d.index[:-1].to_period("M"), False)
    w, mois = 0.6, []
    for x, f in zip(r, fin):                    # fonds remis à 60/40 au dernier jour de chaque mois
        w = derive(w, x); mois.append(w - 0.6)
        if f:
            w = 0.6
    reste = place(jour, seances)[1]
    rdv = -np.sign(mois[-1]) if 1 <= reste <= SEANCES else np.sign(mois[-4]) if reste == 0 else 0.0      # 1re séance du mois suivant : le mouvement se défait
    return float(np.clip((-seuil / ECHELLE + rdv) / 2, -PLAFOND, PLAFOND) * TAILLE_FONDS)


def signal_2ans(d: pd.DataFrame, jour, fin_de_mois: bool) -> float:
    """De -1 à +1, tel que décidé à la dernière clôture de mois (aujourd'hui compris si c'est le dernier jour) ; réduit quand les taux s'agitent."""
    x = (d.SHY / d.BIL)
    x = x[x.index <= pd.Timestamp(jour)] if fin_de_mois else x[x.index < pd.Timestamp(jour.replace(day=1))]
    if len(x) <= max(DUREES) or x.index[-1] < pd.Timestamp(jour) - timedelta(days=40):
        raise ValueError(f"{len(x)} jours de prix seulement")
    agitation = EXPO_2ANS * x.pct_change().iloc[-FENETRE:].std() * 252 ** .5
    return float(sum(np.sign(x.iloc[-1] / x.iloc[-1 - n] - 1) for n in DUREES) / len(DUREES) * min(1.0, AGITATION_MAX / max(agitation, 1e-9)))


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
        tc.cancel_order_by_id(o.id)             # marché fermé (jour férié au Canada ou en Australie) : nouvel essai demain
        log.error(f"{ident} non exécuté (statut {o.status}), ordre retiré.")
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
    contrats = tuple(c for c in contrats if c not in SANS)
    if not contrats:
        return
    tenu = {p.symbol: int(round(float(p.qty))) for p in tc.get_all_positions() if p.symbol[:-1] in contrats}
    cote = "+" if expo > 0 else "-"
    bon = bool(expo) and len(tenu) == 1 and next(iter(tenu))[-1] == cote and not tc.a_rouler(next(iter(tenu)))
    if not tenu and not expo or bon and not retailler:
        return
    if bon:
        (t, q), = tenu.items()
        n = int(round(abs(expo) * capital / tc.valeur(t)))
        if n:
            if abs(n - q) > max(ECART * q, 0.5):
                ordre(tc, t, n - q, jour, "taille")
            return
        expo = 0.0                  # moins d'un demi-contrat : on ferme
    for t, q in tenu.items():
        if not ordre(tc, t, -q, jour, "fermer"):
            return                  # jamais deux positions à la fois ; nouvel essai demain
    if not expo:
        return
    t, n = choisir(tc, contrats, expo, capital)
    if n < 1:
        if not retailler:
            log.warning(f"Capital trop petit pour un contrat {t[:-1]} ({tc.valeur(t):,.0f} $) : pas de position.")
        return
    ordre(tc, t, n, jour, "ouvrir")


def tenu(tc, contrats: tuple) -> float:
    """Montant détenu sur ces contrats, en dollars, négatif à la vente."""
    return sum(float(p.market_value) * (1 if p.symbol[-1] == "+" else -1) for p in tc.get_all_positions() if p.symbol[:-1] in contrats)


def preparer():
    """(tc, dc, jour, séances) si la Bourse est ouverte et le calendrier lisible, sinon None."""
    tc, dc = bz.clients()
    jour = bz.datetime.now(bz.NY).date()
    if not tc.get_clock().is_open:
        return None
    seances = calendrier(tc, jour)
    if len(seances) < 15 or jour not in seances:
        log.error("Calendrier de la Bourse incomplet : positions en futures inchangées.")
        return None
    return tc, dc, jour, seances


def sans_casse(quoi: str, f):
    """Une règle en panne ne doit pas empêcher les autres de passer leurs ordres."""
    try:
        f()
    except Exception as e:
        log.error(f"{quoi} : {type(e).__name__} {e}. Position inchangée.")


def agir(prevu=None):
    """Quelques minutes avant la clôture de New York : tout sauf l'Australie."""
    p = preparer()
    if not p:
        return
    tc, dc, jour, seances = p
    capital, dernier = float(tc.get_account().equity), place(jour, seances)[1] == 0

    def fonds():
        w = poids_fonds(clotures(dc, ("SPY", "IEF"), 1100), jour, seances)
        aligner(tc, ACTIONS, w, capital, jour, retailler=True)
        sans_casse("Fonds de pension au Canada", toronto)
        ca = tenu(tc, TORONTO) / capital        # on couvre ce qu'on détient vraiment : Montréal peut être fermé, ou l'ordre refusé
        log.info(f"Fonds de pension : S&P 500 {w:+.0%}, Bourse de Toronto {ca:+.0%}, Trésor 10 ans {-(w + ca) * ZN_POUR_IEF:+.0%}")
        aligner(tc, DIX_ANS, -(w + ca) * ZN_POUR_IEF, capital, jour, retailler=True)

    def toronto():
        if not set(TORONTO) & SANS:
            aligner(tc, TORONTO, poids_fonds(canada(dc), jour, seances), capital, jour, retailler=True)

    def deux_ans():
        s = signal_2ans(clotures(dc), jour, dernier)
        log.info(f"Trésor : 2 ans {EXPO_2ANS * s:+.2f}x le capital, fin de mois {expo_mois(jour, seances):+.0%}")
        aligner(tc, DEUX_ANS, EXPO_2ANS * s, capital, jour, retailler=dernier)
    sans_casse("Trésor de fin de mois", lambda: aligner(tc, LONG, expo_mois(jour, seances), capital, jour))
    sans_casse("Fonds de pension", fonds)
    sans_casse("Canada de fin de mois", lambda: aligner(tc, CANADA, expo_mois(jour, seances, EXPO_CANADA), capital, jour))
    sans_casse("Trésor 2 ans", deux_ans)


def australie(prevu=None):
    """Le matin à New York : Sydney a fini sa séance de jour et cote encore la nuit. À la clôture de New York, elle est souvent fermée."""
    p = preparer()
    if p:
        tc, _, jour, seances = p
        sans_casse("Australie de fin de mois", lambda: aligner(tc, AUSTRALIE, expo_mois(jour, seances, EXPO_AUSTRALIE), float(tc.get_account().equity), jour))


def anomalies(tc, jour, part: dict) -> list:
    """Après la clôture."""
    seances, r = calendrier(tc, jour), []
    e = expo_mois(jour, seances)
    for c in (LONG, CANADA, AUSTRALIE):
        tenu = {k: v for k, v in part.items() if k[:-1] in c}
        if tenu and (not e or set(k[-1] for k in tenu) != {"+" if e > 0 else "-"}):
            r.append(f"Fin de mois : position {', '.join(tenu)} anormale après la clôture.")
    for c, maxi in ((DEUX_ANS, 1.25 * EXPO_2ANS), (LONG, 2 * EXPO_MOIS), (CANADA, 1.6 * EXPO_CANADA), (AUSTRALIE, 1.6 * EXPO_AUSTRALIE),
                    (ACTIONS, 1.2 * PLAFOND * TAILLE_FONDS), (TORONTO, 1.2 * PLAFOND * TAILLE_FONDS), (DIX_ANS, 2.4 * PLAFOND * TAILLE_FONDS * ZN_POUR_IEF)):
        t = {k: v for k, v in part.items() if k[:-1] in c}
        if len(t) > 1 or sum(t.values()) > maxi:
            r.append("Trop de contrats : " + ", ".join(f"{k} {v:.0%} du compte" for k, v in t.items()) + ".")
    return r


def rapport() -> str:
    tc, _ = bz.clients()
    o = [x for x in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, limit=500, symbols=list(TITRES))) if float(x.filled_qty or 0) > 0]
    if not o:
        return "Futures (obligations et fonds de pension) : pas encore d'ordre."
    pos, txt = {p.symbol: p for p in tc.get_all_positions()}, []
    for nom, contrats in (("Trésor 2 ans", DEUX_ANS), ("fin de mois", LONG + CANADA + AUSTRALIE), ("fonds de pension", ACTIONS + TORONTO + DIX_ANS)):
        gain = 0.0
        for c in contrats:
            for s, cote in (("+", 1), ("-", -1)):
                lot = [x for x in o if x.symbol == c + s]
                flux = sum(float(x.filled_qty) * tc.montant(c, float(x.filled_avg_price)) * (1 if x.side == OrderSide.SELL else -1) for x in lot)
                gain += cote * (flux + (float(pos[c + s].market_value) if c + s in pos else 0))
        txt.append(f"{nom} {gain:+,.0f} $")
    return "Futures, avant frais : " + ", ".join(txt)


def verifier():
    tc, dc = bz.clients()
    jour = bz.datetime.now(bz.NY).date()
    seances, capital = calendrier(tc, jour), float(tc.get_account().equity)
    log.info(f"Fin de mois : exposition voulue {expo_mois(jour, seances):+.0%} du capital en Trésor 30 ans.")
    log.info(f"Trésor 2 ans : {EXPO_2ANS * signal_2ans(clotures(dc), jour, place(jour, seances)[1] == 0):+.2f}x le capital.")
    log.info(f"Fonds de pension : S&P 500 {poids_fonds(clotures(dc, ('SPY', 'IEF'), 1100), jour, seances):+.0%} du capital.")
    if not set(TORONTO) & SANS:
        t, d = TORONTO[0] + "+", canada(dc)
        fin = d.index[-1].date()                # un jour sans Bourse : le poids de la dernière séance
        log.info(f"Fonds de pension, Canada : Bourse de Toronto {poids_fonds(d, fin, calendrier(tc, fin)):+.0%} du capital le {fin:%d/%m}, {tc.valeur(t):,.0f} $ par contrat {t[:-1]}.")
    for c, e in ((DEUX_ANS, EXPO_2ANS), (LONG, EXPO_MOIS), (CANADA, EXPO_CANADA), (AUSTRALIE, EXPO_AUSTRALIE)):
        if c[0] in SANS:
            continue
        t, n = choisir(tc, c, e, capital)
        log.info(f"{NOMS[t[:-1]]} ({t[:-1]}) : {tc.valeur(t):,.0f} $ par contrat, {n} contrats à chaque passage.")
    log.info("Aucun ordre envoyé.")


if __name__ == "__main__":
    if not bz.FUTURES:
        sys.exit("bot_taux.py ne sert qu'à la version IBKR (COURTIER=ibkr).")
    if "--verifier" in sys.argv:
        verifier()
    else:
        print(__doc__)
