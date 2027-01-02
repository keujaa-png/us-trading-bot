"""Compte Interactive Brokers derrière la même interface que le client Alpaca : les quatre robots tournent dessus sans changer une règle.

    COURTIER=ibkr python ibkr.py --verifier     # compte, marges, autorisations ; n'envoie RIEN

Prix, signaux et calendrier viennent toujours d'Alpaca (clés gratuites) : mêmes décisions que sur le compte paper. IBKR ne sert qu'au compte et aux ordres.

Verrou argent réel. Un compte paper IBKR commence par « D ». Tout autre compte est refusé tant que IBKR_COMPTE_REEL ne contient pas exactement
son numéro : c'est au propriétaire du compte de l'écrire, sur son serveur (voir ibkr-serveur/reel.sh).

Le compte doit être réservé aux robots : ils dimensionnent sur sa valeur totale et soldent tout QQQ, TQQQ et SQQQ qu'ils y trouvent.
IBKR ne refuse pas les doublons et oublie les ordres au bout d'un jour. Le journal local (SQLite, un fichier par compte) s'en charge :
un ordre y est inscrit AVANT de partir, et un identifiant déjà inscrit ne repart jamais.
"""
import atexit
import logging
import os
import re
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from alpaca.common.exceptions import APIError
from alpaca.data.enums import DataFeed
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus
from alpaca.trading.requests import GetCalendarRequest
from ib_async import IB, Future, MarketOrder, Stock, StartupFetch

from base_strategy import PAYS

NY = ZoneInfo("America/New_York")
LECTURES = StartupFetch.POSITIONS | StartupFetch.ORDERS_OPEN | StartupFetch.ORDERS_COMPLETE | StartupFetch.ACCOUNT_UPDATES | StartupFetch.EXECUTIONS
REPOS = 60                  # secondes sans usage après lesquelles la connexion est refaite (elle n'est pas lue entre deux rendez-vous)
ORDRE_MAX = 1.05            # aucun achat ne dépasse 105 % du capital, quoi que demande un robot
# Contrats à terme. Un robot en voit deux « titres » : « MNQ+ » (contrats achetés) et « MNQ- » (contrats vendus), toujours en quantité positive ; acheter « MNQ- », c'est vendre le contrat.
# bourse, montant par point, ETF qui suit le même marché et rapport de prix de secours, ordre maximal en fois le capital, jours d'avance pour passer à l'échéance suivante
FUTURES = {"MNQ": ("CME", 2, "QQQ", 41.5, 2.1, 7), "ZT": ("CBOT", 2000, "SHY", 1.256, 3.4, 7), "UB": ("CBOT", 1000, "TLT", 1.344, 0.7, 12), "MWN": ("CBOT", 100, "TLT", 1.344, 0.7, 12),
           "MES": ("CME", 5, "SPY", 10.11, 1.7, 7), "SXM": ("CDE", 50, "EWC", 36.55, 1.7, 7), "ZN": ("CBOT", 1000, "IEF", 1.17, 2.1, 7), "CGB": ("CDE", 1000, "IEF", 1.288, 0.9, 12), "XT": ("SNFE", 1000, "IEF", 1.062, 0.7, 8)}
DEVISES = {"CGB": ("CAD", "FXC", 0.010234), "SXM": ("CAD", "FXC", 0.010234), "XT": ("AUD", "FXA", 0.010089)}      # devise, ETF qui la suit, valeur d'une unité de la devise pour 1 $ d'ETF
CHEZ_IBKR = {"SXM": ("TSE60", "SXM")}        # IBKR range le contrat de Toronto (50 $) sous le nom de l'indice, comme le grand contrat SXF (200 $) : (symbole, classe)
FILET = "filet-"            # sortie de secours : laissée chez IBKR, elle part à l'heure dite même si le serveur est éteint
TROISIEME_VENDREDI = ("MNQ", "MES", "SXM")
LEVIER_MAX = 1.5


def levier() -> float:
    """IBKR_LEVIER : tous les robots se règlent sur la valeur du compte multipliée par ce nombre. 1 par défaut."""
    texte = os.getenv("IBKR_LEVIER", "").strip().replace(",", ".") or "1"
    try:
        x = float(texte)
    except ValueError:
        x = 0.0
    if not 0.25 <= x <= LEVIER_MAX:
        raise Refus(f"IBKR_LEVIER={texte} : il faut un nombre entre 0.25 et {LEVIER_MAX}.")
    return x


FINIS = {OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED, OrderStatus.EXPIRED}
ETATS = {"Filled": OrderStatus.FILLED, "Cancelled": OrderStatus.CANCELED, "ApiCancelled": OrderStatus.CANCELED, "Inactive": OrderStatus.REJECTED}
log = logging.getLogger("IBKR")
logging.getLogger("ib_async").setLevel(logging.CRITICAL)        # ses messages utiles sont repris ici, en français


class Refus(RuntimeError):
    """Configuration dangereuse ou incomplète : les robots ne doivent pas démarrer."""


class TropPetit(APIError):
    """Moins d'une action entière : IBKR ne vend pas de fractions par ce canal."""


def nom_futur(c) -> str | None:
    """Notre nom pour un contrat à terme d'IBKR, ou None s'il n'est pas à nous."""
    for nom, (symbole, classe) in CHEZ_IBKR.items():
        if c.symbol == symbole:
            return nom if c.tradingClass == classe or not c.tradingClass and nombre(c.multiplier) == FUTURES[nom][1] else None
    return c.symbol if c.symbol in FUTURES and c.symbol not in CHEZ_IBKR else None


def racine(titre: str) -> tuple:
    """(contrat, +1 ou -1) pour un titre de futures, (None, 1) pour une action."""
    return (titre[:-1], 1 if titre[-1] == "+" else -1) if titre[-1] in "+-" and titre[:-1] in FUTURES else (None, 1)


def echeance(nom: str, jour) -> str:
    """Mois du contrat à traiter ce jour-là (mars, juin, septembre, décembre), en quittant le précédent assez tôt : avant la livraison pour les obligations, avant le 3e vendredi pour les indices."""
    a, m = jour.year, (jour.month + 2) // 3 * 3
    while True:
        fin = datetime(a, m, 1).date()
        if nom in TROISIEME_VENDREDI:
            fin += timedelta(days=(4 - fin.weekday()) % 7 + 14)
        elif nom == "XT":               # Sydney : le 15 du mois
            fin += timedelta(days=14)
        if fin > jour + timedelta(days=FUTURES[nom][5]):
            return f"{a}{m:02d}"
        a, m = (a + 1, 3) if m == 12 else (a, m + 3)


def montant_local(nom: str, cours: float) -> float:
    """Valeur d'un contrat dans sa devise. À Sydney, le cours est 100 moins le taux : on en tire le prix de l'obligation (10 ans, coupon de 6 %)."""
    if nom != "XT":
        return cours * FUTURES[nom][1]
    y = (100 - cours) / 200
    return 1000 * (sum(3 / (1 + y) ** k for k in range(1, 21)) + 100 / (1 + y) ** 20)


def nombre(x, defaut=0.0) -> float:
    try:
        v = float(x)
        return v if abs(v) < 1e300 else defaut          # IBKR écrit 1,8e308 pour « vide »
    except (TypeError, ValueError):
        return defaut


def refus(message: str) -> APIError:
    """Les robots reconnaissent « buying power » pour réessayer avec la moitié."""
    m = re.sub(r"<[^>]+>", " ", message)
    faute_de_marge = re.search(r"insufficient|margin|equity with loan|available funds|cash (needed|required)", m, re.I) and not re.search(r"permission|not supported", m, re.I)
    return APIError(("insufficient buying power: " if faute_de_marge else "") + m)


def est_paper(compte: str) -> bool:
    return compte.upper().startswith("D")


def autoriser(compte: str):
    if not est_paper(compte) and os.getenv("IBKR_COMPTE_REEL", "").strip().upper() != compte.upper():
        raise Refus(f"Le compte {compte} est en ARGENT RÉEL et n'est pas autorisé (IBKR_COMPTE_REEL). Aucun ordre ne partira.")


class Journal:
    COLONNES = "ident, titre, sens, qte, envoye, statut, fait, prix, quand"

    def __init__(self, chemin: str):
        if os.path.dirname(chemin):
            os.makedirs(os.path.dirname(chemin), exist_ok=True)
        self.db = sqlite3.connect(chemin, timeout=20, isolation_level=None)
        self.db.execute("create table if not exists ordres (ident text primary key, titre text, sens int, qte int, envoye text, statut text, fait real, prix real, quand text)")
        self.db.execute("create table if not exists infos (cle text primary key, valeur text)")

    def info(self, cle, valeur=None):
        if valeur is not None:
            self.db.execute("insert or replace into infos values (?, ?)", (cle, valeur))
        x = self.db.execute("select valeur from infos where cle = ?", (cle,)).fetchone()
        return x and x[0]

    def connu(self, ident) -> bool:
        return self.db.execute("select 1 from ordres where ident = ?", (ident,)).fetchone() is not None

    def inscrire(self, ident, titre, sens, qte):
        try:
            self.db.execute("insert into ordres values (?, ?, ?, ?, ?, ?, 0, null, null)",
                            (ident, titre, sens, qte, maintenant().isoformat(), OrderStatus.PENDING_NEW.value))
        except sqlite3.IntegrityError:
            raise APIError("client_order_id must be unique") from None

    def noter(self, ident, statut: OrderStatus, fait=0.0, prix=None, quand=None):
        self.db.execute("update ordres set statut = ?, fait = ?, prix = ?, quand = ? where ident = ?", (statut.value, fait, prix, quand and quand.isoformat(), ident))

    def lire(self, ident=None) -> list:
        q = f"select {self.COLONNES} from ordres" + (" where ident = ?" if ident else "") + " order by envoye desc, rowid desc"
        return [objet(*x) for x in self.db.execute(q, (ident,) if ident else ())]


def maintenant() -> datetime:
    return datetime.now(timezone.utc)


def objet(ident, titre, sens, qte, envoye, statut, fait, prix, quand):
    """Un ordre, avec les noms de champs d'Alpaca."""
    d = lambda x: datetime.fromisoformat(x) if isinstance(x, str) else x
    return SimpleNamespace(id=ident, client_order_id=ident, symbol=titre, side=OrderSide.BUY if sens > 0 else OrderSide.SELL, qty=str(qte), filled_qty=str(fait or 0),
                           filled_avg_price=None if prix is None else str(prix), submitted_at=d(envoye), filled_at=d(quand), status=OrderStatus(statut))


class Compte:
    def __init__(self, marche, donnees, client: int = 71, ib=None):
        self.marche, self.donnees, self.client, self.ib = marche, donnees, client, ib or IB()
        self.compte, self.journal, self.vu, self.contrats, self.rapports = None, None, 0.0, {}, {}
        atexit.register(self.fermer)

    # --- connexion

    def fermer(self):
        if self.ib.isConnected():
            self.ib.disconnect()

    def _pret(self):
        """Connexion fraîche, compte choisi et autorisé. Appelé avant chaque lecture et chaque ordre."""
        if self.ib.isConnected() and time.monotonic() - self.vu < REPOS:
            self.ib.sleep(0.05)
            if self.ib.isConnected():
                self.vu = time.monotonic()
                return self.ib
        for essai in range(3):
            self.fermer()
            try:
                self.ib.connect(os.getenv("IBKR_HOTE", "127.0.0.1"), int(os.getenv("IBKR_PORT", "4002")), clientId=self.client, timeout=20,
                                account=os.getenv("IBKR_COMPTE", "").strip(), raiseSyncErrors=True, fetchFields=LECTURES)
                break
            except Exception as e:
                log.warning(f"Connexion à IBKR impossible ({type(e).__name__}), essai {essai + 1} sur 3.")
                if essai == 2:
                    raise ConnectionError("IBKR ne répond pas : passerelle arrêtée, ou connexion hebdomadaire à valider sur le téléphone.") from e
                self.ib.sleep(5)
        self._choisir()
        self.vu = time.monotonic()
        return self.ib

    def _choisir(self):
        voulu, geres = os.getenv("IBKR_COMPTE", "").strip(), [c for c in self.ib.managedAccounts() if c]
        if voulu and voulu not in geres:
            raise Refus(f"Le compte {voulu} (IBKR_COMPTE) n'est pas accessible avec cet identifiant.")
        if not voulu and len(geres) != 1:
            raise Refus(f"{len(geres)} comptes derrière cet identifiant : écrire celui des robots dans IBKR_COMPTE.")
        compte = voulu or geres[0]
        autoriser(compte)
        if compte == self.compte:
            return
        journal = Journal(os.path.join(os.getenv("IBKR_JOURNAL", "etat"), f"ordres-{compte}.db"))
        if not journal.info("depart"):          # premier contact : les robots ne doivent pas prendre des titres achetés par quelqu'un d'autre
            deja = [p.contract.symbol for p in self.ib.positions(compte) if nombre(p.position)]
            if deja:
                raise Refus(f"Le compte {compte} contient déjà des titres ({', '.join(sorted(deja))}). Les robots ont besoin d'un compte à eux, vide au départ.")
            journal.info("depart", maintenant().isoformat())
        self.compte, self.journal = compte, journal
        log.info(f"Compte IBKR {compte} ({'PAPER' if est_paper(compte) else 'ARGENT RÉEL'}).")

    # --- compte

    def _valeurs(self) -> tuple[dict, str, float]:
        """({(nom, devise): valeur}, devise du compte, valeur d'un dollar dans cette devise)."""
        v = {(x.tag, x.currency): x.value for x in self._pret().accountValues(self.compte)}
        base = next((d for t, d in v if t == "NetLiquidation" and d and d != "BASE"), None)
        if not base:
            raise RuntimeError("Valeur du compte IBKR illisible.")
        taux = 1.0 if base == "USD" else nombre(v.get(("ExchangeRate", "USD")))
        if taux <= 0:
            raise RuntimeError(f"Cours du dollar en {base} illisible sur le compte IBKR.")
        return v, base, taux

    def get_account(self):
        """Montants en dollars. `equity` est la valeur du compte multipliée par le levier choisi : c'est la base de calcul de toutes les tailles.
        `reel` est la vraie valeur. `buying_power` suit la convention d'Alpaca : deux fois la marge réellement disponible."""
        v, base, taux = self._valeurs()
        x = lambda nom, defaut=0.0: nombre(v.get((nom, base)), defaut * taux) / taux
        libre, nuit = max(x("AvailableFunds"), 0.0), x("SMA") or float("inf")      # SMA : limite de la nuit ; 0 quand elle ne s'applique pas à ce type de compte
        capital = x("NetLiquidation")
        return SimpleNamespace(equity=str(capital * levier()), reel=capital, cash=str(x("TotalCashValue")), last_equity=str(x("PreviousDayEquityWithLoanValue", capital)), buying_power=str(2 * libre),
                               regt_buying_power=str(2 * max(min(libre, nuit), 0.0)), initial_margin=str(x("InitMarginReq")), maintenance_margin=str(x("MaintMarginReq")),
                               multiplier="2", base=base, taux=taux, dollars=nombre(v.get(("CashBalance", "USD"), x("TotalCashValue") if base == "USD" else None)), allers_retours=v.get(("DayTradesRemaining", ""), v.get(("DayTradesRemaining", base), "?")))

    def get_all_positions(self) -> list:
        ib = self._pret()
        cours = {p.contract.conId: nombre(p.marketPrice) for p in ib.portfolio(self.compte)}
        out, futures = [], {}
        for p in ib.positions(self.compte):
            q, c = nombre(p.position), p.contract
            if not q:
                continue
            nom = nom_futur(c) if c.secType == "FUT" else None
            if nom:
                titre = nom + ("+" if q > 0 else "-")
                px = self.montant(nom, cours.get(c.conId) or self._cours(nom, c))
                a = futures.setdefault(titre, [0.0, 0.0, []]); a[0] += abs(q); a[1] += abs(q) * px; a[2].append(c.conId)
                continue
            action = c.secType == "STK" and c.currency == "USD"
            nom = c.symbol if action else f"{c.symbol}/{c.secType}/{c.currency}"      # inconnu des robots : signalé après la clôture
            px = cours.get(c.conId) or (self._prix(nom) if action else nombre(p.avgCost))
            out.append(SimpleNamespace(symbol=nom, qty=str(q), market_value=str(q * px), current_price=str(px), avg_entry_price=str(nombre(p.avgCost)),
                                       unrealized_pl=str(q * (px - nombre(p.avgCost)))))
        return out + [SimpleNamespace(symbol=t, qty=str(q), market_value=str(v), current_price=str(v / q), avg_entry_price="0", unrealized_pl="0", contrats=ids) for t, (q, v, ids) in futures.items()]

    # --- contrats à terme

    def _tenus(self, titre: str) -> list:
        """[(contrat, quantité)] détenus sous ce titre, le plus gros d'abord ; plusieurs seulement pendant un changement d'échéance."""
        nom, cote = racine(titre)
        return sorted(((p.contract, abs(nombre(p.position))) for p in self._pret().positions(self.compte)
                       if p.contract.secType == "FUT" and nom_futur(p.contract) == nom and nombre(p.position) * cote > 0), key=lambda x: -x[1])

    def a_rouler(self, titre: str) -> bool:
        """Le contrat détenu n'est plus celui de l'échéance à traiter."""
        vise = self._contrat(titre).conId
        return any(c.conId != vise for c, _ in self._tenus(titre))

    def valeur(self, titre: str) -> float:
        """Montant d'un contrat, en dollars."""
        nom = racine(titre)[0]
        return self.montant(nom, self._cours(nom, self._contrat(titre)))

    def montant(self, nom: str, cours: float) -> float:
        """Le même, pour un cours donné. Le change vient d'un ETF sur la devise : il ne sert qu'à dimensionner."""
        _, etf, rapport = DEVISES.get(nom, ("USD", None, 1.0))
        return montant_local(nom, cours) * (self._prix(etf) * rapport if etf else 1.0)

    def _cours(self, nom: str, contrat) -> float:
        """Cours du contrat, pour dimensionner seulement. Lu une fois par jour chez IBKR (différé de 15 min, gratuit), puis suivi avec l'ETF du même marché."""
        _, _, etf, secours, _, _ = FUTURES[nom]
        prix, jour = self._prix(etf), datetime.now(NY).date()
        if self.rapports.get(nom, (None,))[0] != jour:
            r = None
            try:
                if not contrat.exchange:
                    contrat.exchange = FUTURES[nom][0]
                ib = self._pret(); ib.reqMarketDataType(3)
                t = ib.reqTickers(contrat)[0]
                r = next((x / prix for x in (nombre(t.marketPrice()), nombre(t.close)) if x == x and x > 0), None)
            except Exception as e:
                log.warning(f"Cours de {nom} illisible chez IBKR ({type(e).__name__}).")
            connu = nombre(self.journal.info(f"rapport-{nom}")) or secours
            if r is None or abs(r / connu - 1) > 0.15:
                log.warning(f"{nom} : cours {'absent' if r is None else 'anormal'}, estimé d'après {etf}.")
                r = connu
            else:
                self.journal.info(f"rapport-{nom}", repr(r))
            self.rapports[nom] = (jour, r)
        return prix * self.rapports[nom][1]

    def _ouverture(self) -> str:
        """Prochaine ouverture de Wall Street, au format d'IBKR."""
        ici = datetime.now(NY)
        for c in self.marche.get_calendar(GetCalendarRequest(start=ici.date(), end=ici.date() + timedelta(days=10))):
            o = c.open if c.open.tzinfo else c.open.replace(tzinfo=NY)
            if o > ici:
                return f"{o:%Y%m%d %H:%M:%S} US/Eastern"
        raise APIError("Prochaine ouverture illisible.")

    def _prix(self, titre: str) -> float:
        if titre in PAYS:       # trop peu échangés sur IEX : dernier prix du flux complet, vieux d'un quart d'heure
            fin = datetime.now(timezone.utc) - timedelta(minutes=16)
            b = self.donnees.get_stock_bars(StockBarsRequest(symbol_or_symbols=titre, timeframe=TimeFrame.Minute, start=fin - timedelta(days=5), end=fin, feed=DataFeed.SIP)).df
            return float(b["close"].iloc[-1])
        return float(self.donnees.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=titre, feed=DataFeed.IEX))[titre].price)

    def _contrat(self, titre: str):
        nom, _ = racine(titre)
        cle = (nom, echeance(nom, datetime.now(NY).date())) if nom else titre
        if cle not in self.contrats:
            symbole, classe = CHEZ_IBKR.get(nom, (nom, ""))
            c = Future(symbole, cle[1], FUTURES[nom][0], currency=DEVISES.get(nom, ("USD",))[0], tradingClass=classe) if nom else Stock(titre, "SMART", "USD")
            ok = self._pret().qualifyContracts(c)
            if not ok or ok[0] is None or not ok[0].conId:
                raise APIError(f"{titre} introuvable chez IBKR.")
            if nom and nom != "XT" and nombre(ok[0].multiplier, FUTURES[nom][1]) != FUTURES[nom][1]:
                raise APIError(f"{nom} : taille de contrat inattendue ({ok[0].multiplier}).")
            self.contrats[cle] = ok[0]
        return self.contrats[cle]

    def _essai(self, titre: str, sens: int, qte: int):
        """Simulation d'IBKR (« what-if ») : marge et refus éventuel, sans rien envoyer."""
        contrat = self._contrat(titre)
        s = self._pret().whatIfOrder(contrat, MarketOrder("BUY" if sens * racine(titre)[1] > 0 else "SELL", qte, account=self.compte, tif="DAY", outsideRth=bool(racine(titre)[0])))
        if s.whatIfErrorCode:
            raise refus(s.whatIfErrorString or f"refus {s.whatIfErrorCode}")
        return s

    def get_asset(self, titre: str):
        """Marge exigée par IBKR sur CE compte pour un achat, en % de la valeur."""
        nom, n = racine(titre)[0], 1 if racine(titre)[0] else 10
        s, valeur = self._essai(titre, 1, n), n * (self.valeur(titre) if nom else self._prix(titre)) * self._valeurs()[2]
        marge, maintien = (100 * nombre(x) / valeur for x in (s.initMarginChange, s.maintMarginChange))
        if marge <= 0:
            raise APIError(f"Marge de {titre} illisible.")
        return SimpleNamespace(tradable=True, marginable=marge < 99, margin_requirement_long=str(round(marge, 1)), maintenance_margin_requirement=round(maintien, 1), commission=nombre(s.commissionAndFees))

    # --- ordres

    def submit_order(self, r):
        ident, sens, titre = r.client_order_id or f"auto-{maintenant():%Y%m%d%H%M%S%f}", 1 if r.side == OrderSide.BUY else -1, r.symbol
        ib = self._pret()
        if self.journal.connu(ident):
            raise APIError("client_order_id must be unique")
        nom, cote = racine(titre)
        prix = self.valeur(titre) if nom else self._prix(titre)
        contrat = None
        qte = int(float(r.qty)) if r.qty else int(float(r.notional) / prix + (0.5 if sens < 0 else 0))
        if sens < 0:            # jamais de vente à découvert, même si une vente attend déjà
            ouverts = sum(int(nombre(t.orderStatus.remaining) or nombre(t.order.totalQuantity)) for t in self._ouverts([titre]) if self._titre(t)[1] < 0)
            if nom:             # on ferme le contrat réellement détenu, même si l'échéance à traiter a changé
                tenus = self._tenus(titre)
                contrat = tenus[0][0] if tenus else None
                qte = min(qte, int(tenus[0][1]) if tenus else 0, int(sum(q for _, q in tenus)) - ouverts)
            else:
                qte = min(qte, int(sum(nombre(p.position) for p in ib.positions(self.compte) if p.contract.symbol == titre and p.contract.secType == "STK")) - ouverts)
        if qte < 1:
            raise TropPetit(f"{titre} : moins d'{'un contrat' if nom else 'une action'} à {'acheter' if sens > 0 else 'vendre'}.")
        if contrat is None:
            contrat = self._contrat(titre)
        elif not contrat.exchange:         # IBKR ne donne pas la bourse dans la liste des positions
            contrat.exchange = FUTURES[nom][0]
        if sens > 0:
            capital = float(self.get_account().equity)
            if qte * prix > (FUTURES[nom][4] if nom else ORDRE_MAX) * capital:
                raise APIError(f"Achat de {qte} {titre} bloqué : {qte * prix / capital:.0%} du capital en un seul ordre.")
            s = self._essai(titre, sens, qte)
            if s.equityWithLoanAfter and nombre(s.equityWithLoanAfter) < nombre(s.initMarginAfter):
                raise APIError(f"insufficient buying power: {qte} {titre} dépasse la marge disponible.")
        plus = {"tif": "DAY", "outsideRth": bool(nom)}      # futures : la séance officielle du Trésor finit à 15h00, il faut pouvoir traiter jusqu'à 16h00
        if nom and not self.marche.get_clock().is_open:      # les futures cotent la nuit : la vente doit attendre l'ouverture de la Bourse
            plus.update(tif="GTC", goodAfterTime=self._ouverture())
        groupe = next((t.order.ocaGroup for t in self._ouverts([titre], filets=True) if t.order.orderRef.startswith(FILET)), "") if nom and sens < 0 else ""
        if groupe:              # même groupe que la sortie de secours : IBKR l'annule lui-même dès que cette vente est faite
            plus.update(ocaGroup=groupe, ocaType=1)
        return self._envoyer(ident, titre, sens, qte, contrat, plus)

    def _envoyer(self, ident: str, titre: str, sens: int, qte: int, contrat, plus: dict):
        """Inscrit l'ordre au journal, l'envoie et attend qu'IBKR l'ait reçu."""
        ib, cote = self.ib, racine(titre)[1]
        self.journal.inscrire(ident, titre, sens, qte)
        t = ib.placeOrder(contrat, MarketOrder("BUY" if sens * cote > 0 else "SELL", qte, orderRef=ident, account=self.compte, **plus))
        fin = time.monotonic() + 10
        while t.orderStatus.status in ("PendingSubmit", "ApiPending", "") and time.monotonic() < fin:
            ib.sleep(0.1)
        if t.orderStatus.status in ("PendingSubmit", "ApiPending", ""):        # coupure entre la passerelle et IBKR : l'ordre partirait plus tard, au mauvais moment
            ib.cancelOrder(t.order)
            ib.sleep(3)
            self._suivre(t)
            if not self.journal.lire(ident)[0].status == OrderStatus.FILLED:
                raise APIError(f"{ident} : pas de réponse d'IBKR, ordre annulé.")
        self._suivre(t)
        o = self.journal.lire(ident)[0]
        if o.status in (OrderStatus.REJECTED, OrderStatus.CANCELED) and not float(o.filled_qty):
            raise refus(next((x.message for x in reversed(t.log) if x.errorCode), "") or t.orderStatus.whyHeld or f"ordre {t.orderStatus.status} par IBKR")
        return o

    def deposer_sortie(self, titre: str, qte: int, ident: str, quand: datetime | None = None):
        """Ordre de fermeture d'un contrat, gardé par IBKR jusqu'à `quand` (sinon la prochaine ouverture de Wall Street)."""
        self._pret()
        if self.journal.connu(ident):
            raise APIError("client_order_id must be unique")
        tenus = self._tenus(titre)
        qte = min(int(qte), int(tenus[0][1]) if tenus else 0)
        if qte < 1:
            raise TropPetit(f"{titre} : rien à fermer.")
        contrat = tenus[0][0]
        if not contrat.exchange:
            contrat.exchange = FUTURES[racine(titre)[0]][0]
        plus = {"tif": "GTC", "outsideRth": True, "goodAfterTime": f"{quand.astimezone(NY):%Y%m%d %H:%M:%S} US/Eastern" if quand else self._ouverture()}
        if ident.startswith(FILET):
            plus.update(ocaGroup=ident, ocaType=1)
        return self._envoyer(ident, titre, -1, qte, contrat, plus)

    def filets(self) -> dict:
        """Sorties de secours en attente : {titre: quantité}."""
        return {self._titre(t)[0]: int(nombre(t.order.totalQuantity)) for t in self._ouverts(filets=True) if t.order.orderRef.startswith(FILET)}

    def retirer_filets(self) -> bool:
        """À appeler dès qu'il n'y a plus rien à protéger : oubliée, une sortie de secours ouvrirait une position à l'envers. True s'il n'en reste aucune."""
        for _ in range(3):
            restes = [t.order.orderRef for t in self._ouverts(filets=True) if t.order.orderRef.startswith(FILET)]
            if not restes:
                return True
            for ident in restes:
                self.cancel_order_by_id(ident)
        return not self.filets()

    def close_position(self, titre: str):
        q = next((float(p.qty) for p in self.get_all_positions() if p.symbol == titre), 0)
        return self.submit_order(SimpleNamespace(symbol=titre, qty=q, notional=None, side=OrderSide.SELL, client_order_id=f"base-{datetime.now(NY):%Y%m%d-%H}-{titre}-sell"))

    def _ouverts(self, titres=None, filets: bool = False) -> list:
        """Ordres en attente chez IBKR sur ce compte, y compris ceux d'un autre programme ; les sorties de secours seulement si on les demande."""
        return [t for t in self._pret().reqAllOpenOrders() if t.order.account in ("", self.compte) and not t.isDone() and (not titres or self._titre(t)[0] in titres)
                and (filets or not (t.order.orderRef or "").startswith(FILET))]

    def _titre(self, t) -> tuple:
        """(titre vu par les robots, sens vu par les robots) d'un ordre en attente."""
        sens = 1 if t.order.action == "BUY" else -1
        if t.contract.secType != "FUT":
            return t.contract.symbol, sens
        o = self.journal.lire(t.order.orderRef) if t.order.orderRef else []
        return (o[0].symbol, 1 if o[0].side == OrderSide.BUY else -1) if o else (nom_futur(t.contract) or t.contract.symbol, sens)

    def _suivre(self, t):
        s = t.orderStatus
        fait = nombre(s.filled) or sum(nombre(f.execution.shares) for f in t.fills)
        prix = nombre(s.avgFillPrice) or (sum(nombre(f.execution.shares) * nombre(f.execution.price) for f in t.fills) / fait if fait else 0)
        etat = ETATS.get(s.status, OrderStatus.PARTIALLY_FILLED if fait else OrderStatus.ACCEPTED)
        if etat == OrderStatus.FILLED and not (fait and prix):         # le détail de l'exécution suit de peu le statut
            etat = OrderStatus.ACCEPTED
        self.journal.noter(t.order.orderRef, etat, fait, prix or None, max((f.execution.time for f in t.fills), default=maintenant()) if fait else None)

    def _actualiser(self):
        """Met le journal à jour avec ce qu'IBKR sait des ordres encore en attente."""
        attente = {o.id: o for o in self.journal.lire() if o.status not in FINIS} if self._pret() else {}
        if not attente:
            return
        trades = {t.order.orderRef: t for t in self.ib.trades() if t.order.orderRef in attente}
        orphelins, auj = [], datetime.now(NY).date()
        for ident, o in attente.items():
            faits = [f.execution for f in self.ib.fills() if f.execution.orderRef == ident and f.execution.acctNumber in ("", self.compte)]
            q = sum(nombre(e.shares) for e in faits)
            if q >= float(o.qty):
                self.journal.noter(ident, OrderStatus.FILLED, q, sum(nombre(e.shares) * nombre(e.price) for e in faits) / q, max(e.time for e in faits))
            elif ident in trades:
                self._suivre(trades[ident])
            elif o.submitted_at.astimezone(NY).date() < auj:         # IBKR ne redonne ni les ordres ni les exécutions des jours passés
                orphelins.append(o)
        if orphelins:
            self._rapprocher(orphelins)

    def _rapprocher(self, orphelins: list):
        """Ordres d'un jour passé dont IBKR ne dit plus rien (serveur coupé avant de noter la réponse) : le compte dit s'ils ont été exécutés. Le prix est estimé, il ne sert qu'aux résultats affichés."""
        ouverts = {t.order.orderRef for t in self._ouverts(filets=True)}
        tenu = {p.symbol: float(p.qty) for p in self.get_all_positions()}
        for o in sorted((o for o in orphelins if o.id not in ouverts), key=lambda o: (o.symbol, o.id.startswith(FILET), o.submitted_at)):
            sens = 1 if o.side == OrderSide.BUY else -1
            net = sum(float(x.filled_qty) * (1 if x.side == OrderSide.BUY else -1) for x in self.journal.lire() if x.symbol == o.symbol)
            q = min(float(o.qty), sens * (tenu.get(o.symbol, 0.0) - net))
            if q < 1:
                self.journal.noter(o.id, OrderStatus.CANCELED)
                continue
            prix, quand = self._estimer(o)
            self.journal.noter(o.id, OrderStatus.FILLED, q, prix, quand)
            if o.id.startswith(FILET):
                log.error(f"La sortie de secours du {quand.astimezone(NY):%d/%m} a fermé {q:.0f} {o.symbol} pendant que le serveur était arrêté (prix estimé : {prix:.2f}).")
            else:
                log.warning(f"{o.id} : {q:.0f} {o.symbol} retrouvés d'après le compte, prix estimé {prix:.2f}.")

    def _estimer(self, o) -> tuple:
        """(prix, heure) probables d'un ordre passé, d'après l'ETF du même marché."""
        nom, t = racine(o.symbol)[0], o.submitted_at.astimezone(NY)
        etf, rapport = (FUTURES[nom][2], self._cours(nom, self._contrat(o.symbol)) and self.rapports[nom][1]) if nom else (o.symbol, 1.0)
        try:
            lire = lambda pas, debut, fin: self.donnees.get_stock_bars(StockBarsRequest(symbol_or_symbols=etf, timeframe=pas, start=debut, end=fin, feed=DataFeed.SIP)).df
            if o.id.startswith("soir-") and o.id.endswith("vente"):       # partie à l'ouverture suivante
                b = lire(TimeFrame.Day, t.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1), min(t + timedelta(days=6), datetime.now(NY) - timedelta(minutes=16)))
                j = b.index[0][1].astimezone(NY)
                return float(b["open"].iloc[0]) * rapport, j.replace(hour=9, minute=30).astimezone(timezone.utc)
            if o.id.startswith(FILET):
                t = t.replace(hour=16, minute=5, second=0, microsecond=0)
            b = lire(TimeFrame.Minute, t - timedelta(minutes=30), t + timedelta(minutes=1))
            return float(b["close"].iloc[-1]) * rapport, t.astimezone(timezone.utc)
        except Exception as e:
            log.warning(f"Prix de {o.id} estimé au cours actuel ({type(e).__name__}).")
            return self._prix(etf) * rapport, t.astimezone(timezone.utc)

    def get_order_by_id(self, ident: str):
        self._pret().sleep(0.2)
        self._actualiser()
        return self.journal.lire(ident)[0]

    def cancel_order_by_id(self, ident: str):
        """Retire un ordre resté en attente (marché fermé, par exemple) : il ne doit pas partir plus tard."""
        for t in self._ouverts(filets=True):
            if t.order.orderRef == ident:
                self.ib.cancelOrder(t.order)
                self.ib.sleep(2)
                self._suivre(t)

    def get_orders(self, r) -> list:
        titres = set(r.symbols or [])
        self._actualiser()
        if r.status == QueryOrderStatus.OPEN:
            return [objet(t.order.orderRef or str(t.order.permId), *self._titre(t), int(nombre(t.order.totalQuantity)), maintenant(),
                          OrderStatus.ACCEPTED.value, nombre(t.orderStatus.filled), None, None) for t in self._ouverts(titres)]
        utc = lambda d: d if d is None or d.tzinfo else d.replace(tzinfo=timezone.utc)
        lot = [o for o in self.journal.lire() if (not titres or o.symbol in titres) and (r.status == QueryOrderStatus.ALL or o.status in FINIS)
               and (not r.after or o.submitted_at > utc(r.after)) and (not r.until or o.submitted_at < utc(r.until))]
        return lot[:r.limit or 50]

    # --- horaires : ceux d'Alpaca

    def get_clock(self): return self.marche.get_clock()
    def get_calendar(self, r): return self.marche.get_calendar(r)


_compte = None


def compte(marche, donnees, client: int = 71) -> Compte:
    """Le même objet pendant toute la vie du programme ; deux programmes en même temps ont besoin de deux numéros de client."""
    global _compte
    if _compte is None:
        _compte = Compte(marche, donnees, int(os.getenv("IBKR_CLIENT", client)))
    return _compte


def verifier() -> int:
    """Tout ce qui empêcherait les robots de bien tourner sur ce compte. Renvoie le nombre de problèmes. Aucun ordre."""
    import base_strategy as bs
    import bot_protection as bp
    import bot_taux
    import bot_zone as bz
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.trading.client import TradingClient
    cles = os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"]
    c = compte(TradingClient(*cles, paper=True), StockHistoricalDataClient(*cles), client=73)
    a, pb = c.get_account(), 0
    capital, k = a.reel, levier()

    def dire(ok, texte, bloque=True):
        nonlocal pb
        pb += bloque and not ok
        log.log(logging.INFO if ok else logging.ERROR if bloque else logging.WARNING, ("OK         " if ok else "PROBLÈME   " if bloque else "ATTENTION  ") + texte)
    dire(True, f"Compte {c.compte} ({'paper' if est_paper(c.compte) else 'ARGENT RÉEL'}) : {capital:,.0f} $, tenu en {a.base}")
    dire(capital >= 25_000, f"Capital : {capital:,.0f} $" + ("" if capital >= 25_000 else ". Sous 25 000 $, la répartition en actions entières est imprécise et les allers-retours du jour peuvent être limités"), bloque=False)
    dire(True, f"Levier : x{k:g}. Chaque taille est calculée sur {capital * k:,.0f} $" if k != 1 else "Levier : aucun (x1)")
    investi = sum(float(p.market_value) for p in c.get_all_positions())
    convertis = investi > 0 or a.dollars >= 0.9 * capital
    dire(convertis, f"Dollars disponibles : {a.dollars:,.0f} $" + ("" if convertis else ". Convertis l'argent du compte en dollars, sinon IBKR t'en prêtera, avec des intérêts"), bloque=False)
    dire(a.allers_retours == "-1", "Allers-retours dans la journée : " + ("non limités" if a.allers_retours == "-1" else f"{a.allers_retours} restants (il en faut un par jour à la zone de bruit)" if a.allers_retours != "?" else "non précisé par IBKR"), bloque=False)
    try:
        c._prix("SPY")
    except Exception as e:
        if re.search(r"401|403|[Uu]nauthorized|[Ff]orbidden", str(e)):
            dire(False, "Alpaca refuse les clés qui servent à lire les prix. Lance : bash cles.sh")
            return pb
        raise
    for t in sorted({*bs.HOLDABLE, bz.HAUSSE, bz.BAISSE, bp.SYMBOLE, *(bot_taux.TITRES if bz.FUTURES else ())}):
        try:
            x = c.get_asset(t)
            if racine(t)[0]:
                dire(True, f"{bot_taux.NOMS.get(t[:-1], 'Nasdaq')}, {t[:-1]} {'acheté' if t[-1] == '+' else 'vendu'} : autorisé, échéance {echeance(t[:-1], datetime.now(NY).date())}, {c.valeur(t):,.0f} $ par contrat, marge {float(x.margin_requirement_long):.1f} %")
                continue
            dire(t not in (bz.HAUSSE, bz.BAISSE) or x.marginable, f"{t} : autorisé, marge {float(x.margin_requirement_long):.0f} %" + ("" if x.marginable else " (pas d'achat à crédit : il faut un compte sur marge)"))
        except Exception as e:
            loin = racine(t)[0] in DEVISES        # Montréal et Sydney demandent parfois une autorisation à part : les autres robots tournent sans elles
            dire(False, f"{t} : {e}" + (f". Demande l'autorisation à IBKR, ou écris IBKR_SANS={racine(t)[0]} dans .env" if loin else ""), bloque=not loin)
    log.info("Aucun ordre envoyé. " + ("Rien ne bloque." if not pb else f"{pb} point(s) à régler."))
    return pb


def essai_sortie() -> int:
    """Paper seulement : dépose puis retire une sortie de secours de 1 contrat, datée de 5 jours plus tard, pour vérifier qu'IBKR accepte ce type d'ordre. Rien n'est exécuté."""
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.trading.client import TradingClient
    cles = os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"]
    c = compte(TradingClient(*cles, paper=True), StockHistoricalDataClient(*cles), client=75)
    ib = c._pret()
    if not est_paper(c.compte):
        raise Refus("Essai réservé au compte paper.")
    nom = f"essai-{maintenant():%Y%m%d%H%M%S}"
    t = ib.placeOrder(c._contrat("MNQ+"), MarketOrder("SELL", 1, orderRef=nom, account=c.compte, tif="GTC", outsideRth=True, ocaGroup=nom, ocaType=1,
                                                      goodAfterTime=f"{datetime.now(NY) + timedelta(days=5):%Y%m%d} 16:05:00 US/Eastern"))
    fin = time.monotonic() + 15
    while t.orderStatus.status in ("PendingSubmit", "ApiPending", "") and time.monotonic() < fin:
        ib.sleep(0.2)
    recu = t.orderStatus.status
    messages = [x.message for x in t.log if x.errorCode]
    ib.cancelOrder(t.order)
    fin = time.monotonic() + 15
    while not t.isDone() and time.monotonic() < fin:
        ib.sleep(0.2)
    restes = [x for x in ib.reqAllOpenOrders() if (x.order.orderRef or "").startswith("essai-") and not x.isDone()]
    bon = recu in ("PreSubmitted", "Submitted") and not restes and not sum(nombre(f.execution.shares) for f in t.fills)
    log.info(f"{'OK      ' if bon else 'PROBLÈME'} Sortie de secours : reçue « {recu} », puis « {t.orderStatus.status} », {len(restes)} essai encore en attente. {' / '.join(messages)[:200]}")
    return 0 if bon else 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if "--essai-sortie" in sys.argv:
        sys.exit(essai_sortie())
    if "--verifier" not in sys.argv:
        print(__doc__)
    else:
        try:
            sys.exit(1 if verifier() else 0)
        except (Refus, ConnectionError) as e:
            sys.exit(f"ARRÊT : {e}")
