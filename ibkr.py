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
from alpaca.data.requests import StockLatestTradeRequest
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus
from ib_async import IB, MarketOrder, Stock, StartupFetch

NY = ZoneInfo("America/New_York")
LECTURES = StartupFetch.POSITIONS | StartupFetch.ORDERS_OPEN | StartupFetch.ORDERS_COMPLETE | StartupFetch.ACCOUNT_UPDATES | StartupFetch.EXECUTIONS
REPOS = 60                  # secondes sans usage après lesquelles la connexion est refaite (elle n'est pas lue entre deux rendez-vous)
ORDRE_MAX = 1.05            # aucun achat ne dépasse 105 % du capital, quoi que demande un robot
FINIS = {OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED, OrderStatus.EXPIRED}
ETATS = {"Filled": OrderStatus.FILLED, "Cancelled": OrderStatus.CANCELED, "ApiCancelled": OrderStatus.CANCELED, "Inactive": OrderStatus.REJECTED}
log = logging.getLogger("IBKR")
logging.getLogger("ib_async").setLevel(logging.CRITICAL)        # ses messages utiles sont repris ici, en français


class Refus(RuntimeError):
    """Configuration dangereuse ou incomplète : les robots ne doivent pas démarrer."""


class TropPetit(APIError):
    """Moins d'une action entière : IBKR ne vend pas de fractions par ce canal."""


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
        self.compte, self.journal, self.vu, self.contrats = None, None, 0.0, {}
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
        """Montants en dollars. `buying_power` suit la convention d'Alpaca : deux fois la marge disponible."""
        v, base, taux = self._valeurs()
        x = lambda nom, defaut=0.0: nombre(v.get((nom, base)), defaut * taux) / taux
        libre, nuit = max(x("AvailableFunds"), 0.0), x("SMA") or float("inf")      # SMA : limite de la nuit ; 0 quand elle ne s'applique pas à ce type de compte
        capital = x("NetLiquidation")
        return SimpleNamespace(equity=str(capital), cash=str(x("TotalCashValue")), last_equity=str(x("PreviousDayEquityWithLoanValue", capital)), buying_power=str(2 * libre),
                               regt_buying_power=str(2 * max(min(libre, nuit), 0.0)), initial_margin=str(x("InitMarginReq")), maintenance_margin=str(x("MaintMarginReq")),
                               multiplier="2", base=base, taux=taux, dollars=nombre(v.get(("CashBalance", "USD"))), allers_retours=v.get(("DayTradesRemaining", ""), v.get(("DayTradesRemaining", base), "?")))

    def get_all_positions(self) -> list:
        ib = self._pret()
        cours = {p.contract.conId: nombre(p.marketPrice) for p in ib.portfolio(self.compte)}
        out = []
        for p in ib.positions(self.compte):
            q, c = nombre(p.position), p.contract
            if not q:
                continue
            action = c.secType == "STK" and c.currency == "USD"
            nom = c.symbol if action else f"{c.symbol}/{c.secType}/{c.currency}"      # inconnu des robots : signalé après la clôture
            px = cours.get(c.conId) or (self._prix(nom) if action else nombre(p.avgCost))
            out.append(SimpleNamespace(symbol=nom, qty=str(q), market_value=str(q * px), current_price=str(px), avg_entry_price=str(nombre(p.avgCost)),
                                       unrealized_pl=str(q * (px - nombre(p.avgCost)))))
        return out

    def _prix(self, titre: str) -> float:
        return float(self.donnees.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=titre, feed=DataFeed.IEX))[titre].price)

    def _contrat(self, titre: str):
        if titre not in self.contrats:
            c = Stock(titre, "SMART", "USD")
            ok = self._pret().qualifyContracts(c)
            if not ok or ok[0] is None or not ok[0].conId:
                raise APIError(f"{titre} introuvable chez IBKR.")
            self.contrats[titre] = ok[0]
        return self.contrats[titre]

    def _essai(self, titre: str, sens: int, qte: int):
        """Simulation d'IBKR (« what-if ») : marge et refus éventuel, sans rien envoyer."""
        contrat = self._contrat(titre)
        s = self._pret().whatIfOrder(contrat, MarketOrder("BUY" if sens > 0 else "SELL", qte, account=self.compte, tif="DAY"))
        if s.whatIfErrorCode:
            raise refus(s.whatIfErrorString or f"refus {s.whatIfErrorCode}")
        return s

    def get_asset(self, titre: str):
        """Marge exigée par IBKR sur CE compte pour un achat, en % de la valeur."""
        s, valeur = self._essai(titre, 1, 10), 10 * self._prix(titre) * self._valeurs()[2]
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
        prix = self._prix(titre)
        qte = int(float(r.qty)) if r.qty else int(float(r.notional) / prix + (0.5 if sens < 0 else 0))
        if sens < 0:            # jamais de vente à découvert, même si une vente attend déjà
            ouverts = sum(int(nombre(t.orderStatus.remaining) or nombre(t.order.totalQuantity)) for t in self._ouverts([titre]) if t.order.action == "SELL")
            qte = min(qte, int(sum(nombre(p.position) for p in ib.positions(self.compte) if p.contract.symbol == titre and p.contract.secType == "STK")) - ouverts)
        if qte < 1:
            raise TropPetit(f"{titre} : moins d'une action à {'acheter' if sens > 0 else 'vendre'}.")
        contrat = self._contrat(titre)
        if sens > 0:
            capital = float(self.get_account().equity)
            if qte * prix > ORDRE_MAX * capital:
                raise APIError(f"Achat de {qte} {titre} bloqué : {qte * prix / capital:.0%} du capital en un seul ordre.")
            s = self._essai(titre, sens, qte)
            if s.equityWithLoanAfter and nombre(s.equityWithLoanAfter) < nombre(s.initMarginAfter):
                raise APIError(f"insufficient buying power: {qte} {titre} dépasse la marge disponible.")
        self.journal.inscrire(ident, titre, sens, qte)
        t = ib.placeOrder(contrat, MarketOrder("BUY" if sens > 0 else "SELL", qte, orderRef=ident, account=self.compte, tif="DAY", outsideRth=False))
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

    def close_position(self, titre: str):
        q = next((float(p.qty) for p in self.get_all_positions() if p.symbol == titre), 0)
        return self.submit_order(SimpleNamespace(symbol=titre, qty=q, notional=None, side=OrderSide.SELL, client_order_id=f"base-{datetime.now(NY):%Y%m%d-%H}-{titre}-sell"))

    def _ouverts(self, titres=None) -> list:
        """Ordres en attente chez IBKR sur ce compte, y compris ceux d'un autre programme."""
        return [t for t in self._pret().reqAllOpenOrders() if t.order.account in ("", self.compte) and not t.isDone() and (not titres or t.contract.symbol in titres)]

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
        for ident, o in attente.items():
            faits = [f.execution for f in self.ib.fills() if f.execution.orderRef == ident and f.execution.acctNumber in ("", self.compte)]
            q = sum(nombre(e.shares) for e in faits)
            if q >= float(o.qty):
                self.journal.noter(ident, OrderStatus.FILLED, q, sum(nombre(e.shares) * nombre(e.price) for e in faits) / q, max(e.time for e in faits))
            elif ident in trades:
                self._suivre(trades[ident])
            elif maintenant() - o.submitted_at > timedelta(days=4):         # IBKR ne garde pas la trace des ordres plus vieux
                log.warning(f"{ident} : plus aucune trace chez IBKR, sorti du suivi.")
                self.journal.noter(ident, OrderStatus.EXPIRED, q)

    def get_order_by_id(self, ident: str):
        self._pret().sleep(0.2)
        self._actualiser()
        return self.journal.lire(ident)[0]

    def get_orders(self, r) -> list:
        titres = set(r.symbols or [])
        self._actualiser()
        if r.status == QueryOrderStatus.OPEN:
            return [objet(t.order.orderRef or str(t.order.permId), t.contract.symbol, 1 if t.order.action == "BUY" else -1, int(nombre(t.order.totalQuantity)), maintenant(),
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
        _compte = Compte(marche, donnees, client)
    return _compte


def verifier() -> int:
    """Tout ce qui empêcherait les robots de bien tourner sur ce compte. Renvoie le nombre de problèmes. Aucun ordre."""
    import base_strategy as bs
    import bot_protection as bp
    import bot_zone as bz
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.trading.client import TradingClient
    cles = os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"]
    c = compte(TradingClient(*cles, paper=True), StockHistoricalDataClient(*cles), client=73)
    a, pb = c.get_account(), 0
    capital = float(a.equity)

    def dire(ok, texte, bloque=True):
        nonlocal pb
        pb += bloque and not ok
        log.log(logging.INFO if ok else logging.ERROR if bloque else logging.WARNING, ("OK         " if ok else "PROBLÈME   " if bloque else "ATTENTION  ") + texte)
    dire(True, f"Compte {c.compte} ({'paper' if est_paper(c.compte) else 'ARGENT RÉEL'}) : {capital:,.0f} $, tenu en {a.base}")
    dire(capital >= 25_000, f"Capital : {capital:,.0f} $" + ("" if capital >= 25_000 else ". Sous 25 000 $, la répartition en actions entières est imprécise et les allers-retours du jour peuvent être limités"), bloque=False)
    investi = sum(float(p.market_value) for p in c.get_all_positions())
    convertis = investi > 0 or a.dollars >= 0.9 * capital
    dire(convertis, f"Dollars disponibles : {a.dollars:,.0f} $" + ("" if convertis else ". Convertis l'argent du compte en dollars, sinon IBKR t'en prêtera, avec des intérêts"), bloque=False)
    dire(a.allers_retours == "-1", "Allers-retours dans la journée : " + ("non limités" if a.allers_retours == "-1" else f"{a.allers_retours} restants (il en faut un par jour à la zone de bruit)" if a.allers_retours != "?" else "non précisé par IBKR"), bloque=False)
    for t in sorted({*bs.HOLDABLE, bz.HAUSSE, bz.BAISSE, bp.SYMBOLE}):
        try:
            x = c.get_asset(t)
            dire(t not in (bz.HAUSSE, bz.BAISSE) or x.marginable, f"{t} : autorisé, marge {float(x.margin_requirement_long):.0f} %" + ("" if x.marginable else " (pas d'achat à crédit : il faut un compte sur marge)"))
        except Exception as e:
            dire(False, f"{t} : {e}")
    log.info("Aucun ordre envoyé. " + ("Rien ne bloque." if not pb else f"{pb} point(s) à régler."))
    return pb


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if "--verifier" not in sys.argv:
        print(__doc__)
    else:
        try:
            sys.exit(1 if verifier() else 0)
        except (Refus, ConnectionError) as e:
            sys.exit(f"ARRÊT : {e}")
