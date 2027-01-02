"""Tests hors ligne de la version IBKR : les quatre robots sur un faux compte IBKR tenu en dollars de Hong Kong. `python test_ibkr.py`

Le faux compte utilise les vrais objets de la bibliothèque ib_async, et chaque appel est vérifié contre la signature de la vraie classe.
"""
import inspect
import logging
import os
import shutil
import tempfile
import types
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

import test_zone as tz          # règle l'environnement de test
import test_soir as ts
from ib_async import IB, AccountValue, CommissionReport, Contract, Execution, Fill, OrderState, OrderStatus as Etat, PortfolioItem, Position, Trade, TradeLogEntry

import base_strategy as bs
import bot_base
import bot_protection as bp
import bot_soir
import bot_zone as bz
import ibkr
import lanceur
import serveur
from alpaca.common.exceptions import APIError
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus
from alpaca.trading.requests import GetOrdersRequest

NY, H = bz.NY, tz.Horloge
MARGES = {"TQQQ": .75, "SQQQ": .75, "SSO": .50, "QLD": .50, "VIXY": 1.0}
HKD = 7.8
FIXES = {t: 40.0 + 7 * i for i, t in enumerate(sorted({*bs.HOLDABLE, *bs.SIGNAL_TICKERS, "VIXY"} - set(bz.TITRES)))}


class Donnees(tz.FauxDC):
    def get_stock_bars(self, r):
        if r.symbol_or_symbols not in bs.PAYS: return super().get_stock_bars(r)
        assert r.feed.value == "sip" and r.end <= (H.t - timedelta(minutes=15, seconds=59)).astimezone(ibkr.timezone.utc).replace(tzinfo=None); return types.SimpleNamespace(df=pd.DataFrame({"close": [1.0, FIXES[r.symbol_or_symbols]]}))

    def get_stock_latest_trade(self, r):
        x = self.d[self.d.index + timedelta(minutes=1) <= H.t].iloc[-1]
        t = [r.symbol_or_symbols] if isinstance(r.symbol_or_symbols, str) else r.symbol_or_symbols
        return {s: types.SimpleNamespace(price=tz.prix(s, x.close) if s in bz.TITRES else FIXES[s], timestamp=H.t - timedelta(seconds=2)) for s in t}


class FauxIB:
    def __init__(self, marche, dc, compte="DU123", devise="HKD", autres=()):
        self.marche, self.dc, self.comptes, self.devise = marche, dc, [compte, *autres], devise
        self.dollars, self.pos, self.file, self._trades, self._fills = 100_000.0, {}, [], [], []
        self.lie, self.connexions, self.pannes, self.muet, self.interdits, self.envoyes, self.n = False, 0, 0, False, {}, [], 0

    # connexion
    def isConnected(self): return self.lie
    def disconnect(self): self.lie = False
    def connect(self, host="", port=0, clientId=1, timeout=4, readonly=False, account="", raiseSyncErrors=False, fetchFields=None):
        assert not self.lie and raiseSyncErrors
        if self.pannes:
            self.pannes -= 1; raise ConnectionRefusedError
        self.lie = True; self.connexions += 1; self.avancer(); j = H.t.astimezone(NY).date()      # IBKR oublie ce qui n'est pas du jour
        self._fills = [f for f in self._fills if f.execution.time.astimezone(NY).date() == j]
        self._trades = [t for t in self._trades if not t.isDone()]
    def managedAccounts(self): return list(self.comptes)
    def sleep(self, secs=0.02): assert self.lie or secs == 5; self.avancer(); H.t += timedelta(seconds=secs) if secs >= .1 else timedelta(0); return True

    # compte
    def px(self, t): return self.dc.get_stock_latest_trade(types.SimpleNamespace(symbol_or_symbols=t))[t].price
    def capital(self): return self.dollars + sum(q * self.px(t) for t, q in self.pos.items())
    def marge(self): return sum(abs(q) * self.px(t) * MARGES.get(t, .25) for t, q in self.pos.items())
    def accountValues(self, account=""):
        assert self.lie and account == self.comptes[0]; k = HKD if self.devise == "HKD" else 1; self.avancer()
        v = {"NetLiquidation": self.capital(), "AvailableFunds": self.capital() - self.marge(), "TotalCashValue": self.dollars, "InitMarginReq": self.marge(), "MaintMarginReq": self.marge()}
        return [AccountValue(account, a, f"{b * k:.2f}", self.devise, "") for a, b in v.items()] + [AccountValue(account, "ExchangeRate", str(k), "USD", ""), AccountValue(account, "ExchangeRate", "1.00", "BASE", ""),
                AccountValue(account, "NetLiquidation", "1.7976931348623157E308", "BASE", ""), AccountValue(account, "CashBalance", f"{self.dollars:.2f}", "USD", ""), AccountValue(account, "DayTradesRemaining", "-1", "", ""), AccountValue(account, "SMA", "0.00", self.devise, "")]
    def contrat(self, t): return Contract(secType="STK", conId=1 + sorted([*FIXES, *bz.TITRES]).index(t), symbol=t, exchange="SMART", currency="USD")
    def positions(self, account=""): self.avancer(); return [Position(account, self.contrat(t), q, 1.0) for t, q in self.pos.items()] + [Position(account, self.contrat("GLD"), 0, 0)] * ("GLD" not in self.pos)
    def portfolio(self, account=""): return [PortfolioItem(self.contrat(t), q, self.px(t), q * self.px(t), 1.0, 0, 0, account) for t, q in self.pos.items()]
    def qualifyContracts(self, *contracts): return [self.contrat(c.symbol) if c.symbol in FIXES or c.symbol in bz.TITRES else None for c in contracts]

    # ordres
    def whatIfOrder(self, contract, order):
        t = contract.symbol; assert order.account == self.comptes[0]
        if t in self.interdits:
            return OrderState(whatIfErrorCode=201, whatIfErrorString=self.interdits[t])
        k = HKD if self.devise == "HKD" else 1; m = float(order.totalQuantity) * self.px(t) * MARGES.get(t, .25) * k
        return OrderState(initMarginChange=f"{m:.2f}", maintMarginChange=f"{m:.2f}", initMarginAfter=f"{self.marge() * k + m:.2f}", equityWithLoanAfter=f"{self.capital() * k:.2f}")

    def placeOrder(self, contract, order):
        assert self.lie and order.orderRef and order.account == self.comptes[0] and order.orderType == "MKT" and order.tif == "DAY" and not order.outsideRth
        assert float(order.totalQuantity) == int(order.totalQuantity) >= 1
        self.n += 1; order.orderId = self.n; t = Trade(contract, order, Etat(orderId=self.n, status="PendingSubmit", filled=0, remaining=order.totalQuantity)); self._trades.append(t); self.envoyes.append(t)
        if self.muet:
            return t
        if not self.marche.get_clock().is_open:
            t.log.append(TradeLogEntry(H.t, "ValidationError", "Warning 399: will not be placed at the exchange until 09:30", 399)); t.orderStatus.status = "ValidationError"; self.file.append(t)
        else:
            self.executer(t, self.px(contract.symbol), H.t)
        return t

    def executer(self, t, px, quand):
        s, q, o = t.contract.symbol, int(t.order.totalQuantity) * (1 if t.order.action == "BUY" else -1), t.order
        assert self.pos.get(s, 0) + q >= 0, "vente à découvert"
        self.pos = {k: v for k, v in {**self.pos, s: self.pos.get(s, 0) + q}.items() if v}; self.dollars -= q * px
        assert self.capital() >= self.marge() - 1, "marge dépassée"
        moitie = abs(q) // 2          # deux exécutions par ordre, comme en vrai
        for n, a in enumerate(x for x in (moitie, abs(q) - moitie) if x):
            f = Fill(t.contract, Execution(execId=f"{o.orderId}.{n}", time=quand.astimezone(timezone.utc), acctNumber=o.account, side="BOT" if q > 0 else "SLD", shares=a, price=px, orderRef=o.orderRef), CommissionReport(), quand)
            t.fills.append(f); self._fills.append(f)
        t.orderStatus.status, t.orderStatus.filled, t.orderStatus.remaining, t.orderStatus.avgFillPrice = "Filled", abs(q), 0, px

    def avancer(self):
        t = H.t.astimezone(NY)
        if self.file and self.marche.get_clock().is_open:
            ouv = datetime(t.year, t.month, t.day, 9, 30, tzinfo=NY); x = self.dc.d[self.dc.d.index >= ouv].iloc[0].open; lot, self.file = self.file, []
            for o in lot:
                self.executer(o, tz.prix(o.contract.symbol, x), ouv + timedelta(seconds=1))
    def cancelOrder(self, order, manualCancelOrderTime=""): next(t for t in self._trades if t.order is order).orderStatus.status = "Cancelled"
    def trades(self): return list(self._trades)
    def fills(self): return list(self._fills)
    def reqAllOpenOrders(self): return [t for t in self._trades if not t.isDone()]


def signatures():
    """Chaque méthode du faux compte existe dans la vraie bibliothèque, avec des paramètres compatibles."""
    for nom in ("isConnected", "disconnect", "connect", "managedAccounts", "sleep", "accountValues", "positions", "portfolio", "qualifyContracts", "whatIfOrder", "placeOrder", "cancelOrder", "trades", "fills", "reqAllOpenOrders"):
        vraie = inspect.signature(getattr(IB, nom)).parameters; fausse = inspect.signature(getattr(FauxIB, nom)).parameters
        assert set(fausse) - {"self"} <= set(vraie) or nom == "cancelOrder", (nom, set(fausse) - set(vraie))
    assert {"host", "port", "clientId", "timeout", "account", "raiseSyncErrors", "fetchFields"} <= set(inspect.signature(IB.connect).parameters)


DOSSIER = tempfile.mkdtemp()


def installer(d, neuf=True, **k):
    dc = Donnees(d); marche = ts.Compte(dc); ib = FauxIB(marche, dc, **k)
    if neuf:
        shutil.rmtree(DOSSIER, ignore_errors=True)
    os.environ.update(COURTIER="ibkr", IBKR_JOURNAL=DOSSIER); [os.environ.pop(x, None) for x in ("IBKR_COMPTE", "IBKR_COMPTE_REEL")]
    c = ibkr._compte = ibkr.Compte(marche, dc, ib=ib); bz.clients = lambda: (c, dc)
    def dormir(s=0): H.t += timedelta(seconds=s)
    horloge = types.SimpleNamespace(time=lambda: H.t.timestamp(), sleep=dormir, monotonic=lambda: H.t.timestamp())
    for m in (bz, ibkr, bot_base, serveur, bp):
        m.datetime = tz.FauxDatetime
    for m in (bz, ibkr, bot_base, serveur, bp):
        m.time = horloge
    lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: (c.__dict__.setdefault("base", []).append(H.t), tz.FINI)[1])
    return c, ib


def ordre(c, titre, q, ident, montant=None):
    return c.submit_order(types.SimpleNamespace(symbol=titre, qty=None if montant else abs(q), notional=montant, side=OrderSide.BUY if q > 0 else OrderSide.SELL, client_order_id=ident))


def refuse(f, mot):
    try:
        f()
    except Exception as e:
        assert mot in str(e), str(e); return type(e).__name__
    raise AssertionError(f"aurait dû être refusé : {mot}")


if __name__ == "__main__":
    lanceur.TRESOR_ACTIF = False      # testé à part : test_tresor.py
    logging.disable(logging.CRITICAL); signatures(); print("ok appels conformes à la bibliothèque IBKR")
    d = tz.barres_simulees(70, seed=8); ref = tz.reference(d); s = ts.signaux(d); jours = sorted({k[0] for k in ref}); j0 = jours[0]; midi = datetime(j0.year, j0.month, j0.day, 12, 0, tzinfo=NY)

    # argent réel : refusé sans le numéro exact, écrit par le propriétaire
    for ecrit, passe in (("", False), ("oui", False), ("U99", False), ("U777", True), (" u777 ", True)):
        c, ib = installer(d, compte="U777"); os.environ["IBKR_COMPTE_REEL"] = ecrit; H.t = midi
        if passe: assert float(c.get_account().equity) == 100_000
        else: assert refuse(lambda: ordre(c, "SSO", 5, "x"), "ARGENT RÉEL") == "Refus" and not ib.envoyes
    c, ib = installer(d, autres=("DU456",)); H.t = midi; refuse(c.get_account, "2 comptes"); os.environ["IBKR_COMPTE"] = "DU999"; refuse(c.get_account, "n'est pas accessible")
    c, ib = installer(d, autres=("DU456",)); os.environ["IBKR_COMPTE"] = "DU123"; H.t = midi; assert float(c.get_account().equity) == 100_000
    c, ib = installer(d); ib.pos = {"QQQ": 10}; H.t = midi; refuse(c.get_account, "contient déjà des titres"); assert not ib.envoyes; print("ok argent réel verrouillé, bon compte, compte vide au départ")

    # montants en dollars sur un compte tenu en HKD ou en USD, marge propre au compte
    for devise in ("HKD", "USD"):
        c, ib = installer(d, devise=devise); H.t = midi; a = c.get_account(); assert float(a.equity) == 100_000 and float(a.buying_power) == float(a.regt_buying_power) == 200_000 and a.base == devise
        for t, m in (("TQQQ", 75), ("SSO", 50), ("VIXY", 100), ("GLD", 25)): assert abs(float(c.get_asset(t).margin_requirement_long) - m) < .2
        assert not ib.envoyes
    print("ok compte en HKD ou USD, marges lues chez IBKR sans rien envoyer")

    import alpaca.data.historical, alpaca.trading.client
    dits = []; vrai = ibkr.log.log; ibkr.log.log = lambda n, x: dits.append((n, x))
    for cas, bloquants, mots in ((lambda i: None, 0, ()), (lambda i: setattr(i, "dollars", 9000.0), 0, ("Sous 25 000 $",)), (lambda i: i.interdits.update(TQQQ="No trading permission", VIXY="No trading permission"), 2, ("TQQQ : No trading", "VIXY : No trading"))):
        c, ib = installer(d); H.t = midi; cas(ib); dits.clear(); assert ibkr.verifier() == bloquants and all(any(m in x for _, x in dits) for m in mots) and not ib.envoyes and len(dits) == 5 + len({*bs.HOLDABLE, "TQQQ", "SQQQ", "VIXY"})
    MARGES["TQQQ"] = 1.0; c, ib = installer(d); H.t = midi; assert ibkr.verifier() == 1; MARGES["TQQQ"] = .75; ibkr.log.log = vrai; ibkr.log.log = lambda n, x: dits.append((n, x)); c, ib = installer(d); H.t = midi; dits.clear(); garde = ibkr.Compte._prix
    def refuse_cles(self, t): raise RuntimeError("<html><title>401 Authorization Required</title></html>")
    ibkr.Compte._prix = refuse_cles; assert ibkr.verifier() == 1 and "cles.sh" in dits[-1][1] and len(dits) == 6; ibkr.Compte._prix = garde; ibkr.log.log = vrai; print("ok vérification avant démarrage")

    # ordres : doublon, montant, vente limitée à la position, trop petit, trop gros, marge, interdit
    c, ib = installer(d); H.t = midi; o = ordre(c, "SSO", 100, "a"); p = FIXES["SSO"]; assert o.status == OrderStatus.FILLED and float(o.filled_avg_price) == p and float(o.filled_qty) == 100 and ib.pos == {"SSO": 100}
    refuse(lambda: ordre(c, "SSO", 100, "a"), "client_order_id"); assert len(ib.envoyes) == 1
    neuf = ibkr.Compte(c.marche, c.donnees, ib=FauxIB(c.marche, c.donnees)); refuse(lambda: ordre(neuf, "SSO", 100, "a"), "client_order_id"); print("ok doublon bloqué, même après un redémarrage")
    ordre(c, "SSO", -1, "b", montant=10.4 * p); assert ib.pos["SSO"] == 90; ordre(c, "SSO", 1, "c", montant=10.9 * p); assert ib.pos["SSO"] == 100
    assert refuse(lambda: ordre(c, "SSO", 1, "d", montant=.9 * p), "moins d'une action") == "TropPetit"; ordre(c, "SSO", -500, "e"); assert not ib.pos; refuse(lambda: ordre(c, "SSO", -1, "f"), "moins d'une action")
    refuse(lambda: ordre(c, "GLD", int(106_000 / FIXES["GLD"]), "g"), "du capital en un seul ordre"); refuse(lambda: ordre(c, "VIXY", int(104_000 / FIXES["VIXY"]), "h"), "buying power")
    ib.interdits["TQQQ"] = "Order rejected - reason:No trading permission<br>for complex ETP"; refuse(lambda: ordre(c, "TQQQ", 5, "i"), "No trading permission"); assert "buying power" not in str(ibkr.refus(ib.interdits["TQQQ"]))
    assert not ib.pos and len(ib.envoyes) == 4; print("ok actions entières, jamais à découvert, ordre géant ou hors marge bloqué avant l'envoi")
    # IBKR muet : l'ordre est annulé, il ne partira pas plus tard
    ib.muet = True; refuse(lambda: ordre(c, "SSO", 5, "j"), "pas de réponse"); assert ib.envoyes[-1].orderStatus.status == "Cancelled" and c.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN)) == []; print("ok IBKR muet : ordre annulé")
    # panne de connexion : réessaie, puis erreur claire ; connexion refaite après une longue attente
    c, ib = installer(d); H.t = midi; ib.pannes = 2; c.get_account(); n = ib.connexions; H.t += timedelta(seconds=30); c.get_account(); assert ib.connexions == n; H.t += timedelta(minutes=30); c.get_account(); assert ib.connexions == n + 1
    H.t += timedelta(minutes=5); ib.pannes = 3; assert refuse(c.get_account, "IBKR ne répond pas") == "ConnectionError"; assert float(c.get_account().equity) == 100_000; print("ok coupures de connexion")

    # 56 séances d'affilée, zone + soir : mêmes décisions que la version Alpaca, au même moment
    lanceur.PROTECTION_ACTIVE = False
    tc = ts.installer(d); [tz.journee(j) for j in jours]; alpaca = [(o.client_order_id, o.symbol, o.side) for o in tc.ordres]
    c, ib = installer(d)
    for j in jours:
        tz.journee(j); assert set(ib.pos) == ({"TQQQ"} if s[j] else set()) and len(ib.file) == int(s[j]), (j, ib.pos)
    o = sorted(c.journal.lire(), key=lambda x: x.submitted_at); assert [(x.id, x.symbol, x.side) for x in o] == alpaca, "décisions différentes d'Alpaca"
    finis = [x for x in o if x.status == OrderStatus.FILLED]; assert len(finis) >= len(o) - 1 and len(ib.envoyes) == len(o) and not any("matin" in x.id or "reliquat" in x.id for x in o)
    nuits = [x for x in finis if x.id.startswith("soir") and x.id.endswith("vente")]; assert len(nuits) > 5 and all(x.filled_at.astimezone(NY).strftime("%H:%M") == "09:30" for x in nuits)
    reel = -sum(float(x.filled_qty) * float(x.filled_avg_price) * (1 if x.side == OrderSide.BUY else -1) for x in finis); assert abs(reel + 100_000 - ib.dollars) < 1 or ib.file or ib.pos
    print(f"ok {len(jours)} séances : {len(o)} ordres identiques à la version Alpaca (moment, titre, sens)"); print("  ", bz.rapport().replace("\n", " | ")); print("  ", bot_soir.rapport())

    # redémarrage du serveur la nuit, alors qu'une revente est déposée : elle part à l'ouverture, sans doublon
    j = next(a for a, b in zip(jours, jours[1:]) if s[a]); suivant = jours[jours.index(j) + 1]
    c, ib = installer(d); tz.journee(j); q = dict(ib.pos); assert q and len(ib.file) == 1
    c2 = ibkr._compte = ibkr.Compte(c.marche, c.donnees, ib=ib); bz.clients = lambda: (c2, c.donnees); assert len(c2.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=["TQQQ"]))) == 1
    H.t = datetime(suivant.year, suivant.month, suivant.day, 9, 33, tzinfo=NY); n = len(ib.envoyes); bot_soir.matin(); assert not ib.pos and len(ib.envoyes) == n and bot_soir.rapport() and c2.journal.lire(f"soir-{j:%Y%m%d}-vente")[0].status == OrderStatus.FILLED; print("ok redémarrage pendant la nuit")
    # une vente attend déjà : pas de seconde vente du même titre
    c, ib = installer(d); tz.journee(j); refuse(lambda: ordre(c, "TQQQ", -5, "double"), "moins d'une action"); assert len(ib.file) == 1; print("ok pas de double vente")

    # Dual Momentum : premier achat, puis bascule des filtres ; protection VIXY ; le tout sur le même compte
    idx = pd.bdate_range(end=pd.Timestamp(j), periods=400); t = np.arange(400)
    def clotures(credit): return pd.DataFrame({k: 100 * np.exp((.0004 + .00002 * i) * t) for i, k in enumerate(bs.SIGNAL_TICKERS)} | {"HYG": 100 + credit * t * .01, "SHY": 100 + t * .001}, index=idx)
    bot_base.period_end_flags = lambda tc: (True, True); bot_base.load_dotenv = lambda: None; lanceur.PROTECTION_ACTIVE = True
    idl = pd.bdate_range(end=pd.Timestamp(j), periods=800); tl = np.arange(800); plat = {s: 100 + tl * .001 for s in bs.PAYS}
    def pays(ouvert): return pd.DataFrame(plat | {"EWJ": 100 * np.exp(.004 * tl), "EWG": 100 * np.exp(.003 * tl), "EFA": 100 * np.exp((.0009 if ouvert else .0001) * tl), "EEM": 100 * np.exp(.0002 * tl), "SPY": 100 * np.exp(.0004 * tl)}, index=idl)
    bot_base.fetch_monde = lambda dc: pays(False)
    c, ib = installer(d); f = datetime(j.year, j.month, j.day, 15, 50, tzinfo=NY); H.t = f; bot_base.fetch_closes = lambda dc: clotures(1); bot_base.run()
    cible = bs.decide(clotures(1), True, True)["targets"]; part = {k: q * ib.px(k) / ib.capital() for k, q in ib.pos.items()}
    assert set(part) == set(cible) and all(-.002 <= cible[k] - part[k] <= ib.px(k) / ib.capital() + .002 for k in cible) and {"SSO", "QLD"} <= set(part); n = len(ib.envoyes)
    H.t = f + timedelta(minutes=2); bot_base.run(); assert len(ib.envoyes) == n; print(f"ok Dual Momentum : {len(part)} titres à la bonne taille, une seule fois")
    vrai = bp.signal; bp.signal = lambda m: (30.0, 25.0, 0.20); bp._lecture.clear(); H.t = f.replace(hour=15, minute=58, second=30); bp.agir(); v = ib.pos["VIXY"] * ib.px("VIXY") / ib.capital(); assert .19 < v <= .20
    H.t += timedelta(days=1); bp.signal = lambda m: (20.0, 25.0, 0.0); bp._lecture.clear(); bp.agir(); assert "VIXY" not in ib.pos; bp.signal = vrai; print("ok protection VIXY : 20 % puis vendue")
    H.t = f + timedelta(days=1, minutes=3); bot_base.fetch_closes = lambda dc: clotures(-1); bot_base.run(); assert abs(ib.pos["SSO"] * ib.px("SSO") / ib.capital() - .10) < .003; print("ok filtre crédit : moitié du levier vendue")
    ib.interdits["QLD"] = "No trading permission"; avant = len(ib.envoyes)
    k = jours[jours.index(j) + 2]; bot_base.fetch_closes = lambda dc: clotures(1); H.t = datetime(k.year, k.month, k.day, 15, 51, tzinfo=NY); vus = []; vrai = bot_base.log.error; bot_base.log.error = vus.append; bot_base.run(); bot_base.log.error = vrai; assert any("No trading permission" in x for x in vus) and len(ib.envoyes) > avant and ib.pos["SSO"] * ib.px("SSO") / ib.capital() > .19; print("ok un titre refusé n'arrête pas les autres")

    # bascule « pays » : les pays s'achètent quand elle s'ouvre, se vendent quand elle se ferme ; cours illisibles avec un pays en main : on ne touche à rien
    c, ib = installer(d); H.t = f; bot_base.run(); assert not set(ib.pos) & set(bs.PAYS); H.t = f + timedelta(days=1); bot_base.fetch_monde = lambda dc: pays(True); bot_base.run()
    w = {k: ib.pos.get(k, 0) * ib.px(k) / ib.capital() for k in ("EWJ", "EWG")}; assert all(.12 < v <= .1334 for v in w.values()) and .97 < sum(q * ib.px(k) for k, q in ib.pos.items()) / ib.capital() <= 1.001, w
    vus = []; vrai = lanceur.log.error; lanceur.log.error = vus.append; lanceur.controle_final(j); lanceur.log.error = vrai; assert not vus, vus
    def casse(dc): raise ConnectionError("réseau")
    dodo, bot_base.time.sleep = bot_base.time.sleep, lambda s: None; H.t = f + timedelta(days=2); bot_base.fetch_monde = casse; n = len(ib.envoyes)
    try: bot_base.run(); raise SystemExit("aurait dû s'arrêter")
    except RuntimeError as e: assert "pays est détenu" in str(e) and len(ib.envoyes) == n
    bot_base.fetch_monde = lambda dc: pays(False); bot_base.run(); assert not set(ib.pos) & set(bs.PAYS)
    H.t += timedelta(minutes=3); bot_base.fetch_monde = casse; vus = []; vrai = bot_base.log.warning; bot_base.log.warning = vus.append; bot_base.run(); bot_base.log.warning = vrai; bot_base.time.sleep = dodo; assert any("reste sur les secteurs US" in x for x in vus); bot_base.fetch_monde = lambda dc: pays(False)
    print("ok bascule pays : achat à l'ouverture, vente à la fermeture, rien à l'aveugle si les cours manquent")

    # levier x1,25 : toutes les tailles suivent, la vraie valeur du compte et la marge disponible ne changent pas
    os.environ["IBKR_LEVIER"] = "1,25"; c, ib = installer(d); H.t = f; x = c.get_account(); assert float(x.equity) == 125_000 and x.reel == 100_000 and float(x.buying_power) == 200_000
    bot_base.fetch_closes = lambda dc: clotures(1); bot_base.run(); part = {k: q * ib.px(k) / ib.capital() for k, q in ib.pos.items()}; assert all(-.003 <= 1.25 * cible[k] - part[k] <= ib.px(k) / ib.capital() + .003 for k in cible) and 1.2 < sum(part.values()) <= 1.25, part
    vus = []; vrai = lanceur.log.error; lanceur.log.error = vus.append; lanceur.controle_final(j); lanceur.log.error = vrai; assert not vus, vus
    for faux in ("2", "0", "abc"): os.environ["IBKR_LEVIER"] = faux; assert refuse(c.get_account, "IBKR_LEVIER") == "Refus"
    del os.environ["IBKR_LEVIER"]; assert float(c.get_account().equity) == ib.capital(); print(f"ok levier x1,25 : {sum(part.values()):.0%} du compte investi, valeurs absurdes refusées")

    # serveur : signe de vie seulement si IBKR répond ; alerte par mail à chaque erreur ; jamais de clé GitHub
    vus = []; serveur.prevenir = lambda fin, texte="": vus.append(fin); c, ib = installer(d); H.t = midi; assert serveur.signe_de_vie() and vus == [""]
    H.t += timedelta(minutes=5); ib.pannes = 3; assert not serveur.signe_de_vie() and vus == [""]; vus.clear(); a = H.t; serveur.dormir(3600); assert abs((H.t - a).total_seconds() - 3600) < 5 and 11 <= len(vus) <= 13
    c, ib = installer(d, compte="U777"); H.t = midi; assert refuse(serveur.signe_de_vie, "ARGENT RÉEL") == "Refus"; print("ok serveur : signes de vie, panne, compte non autorisé")
    # le serveur enchaîne trois séances tout seul
    class Fin(Exception): pass
    c, ib = installer(d); lanceur.PROTECTION_ACTIVE = False; H.t = datetime(jours[3].year, jours[3].month, jours[3].day, 8, 0, tzinfo=NY); vrai, passages = lanceur.principal, []
    def principal(m, dormir, reprise):
        passages.append(reprise)
        if len(passages) > 3: raise ibkr.Refus("fin du test")
        vrai(m, maintenant=lambda: H.t.astimezone(NY), dormir=dormir, reprise=reprise)
    lanceur.principal = principal; refuse(serveur.boucle, "fin du test"); lanceur.principal = vrai
    faits = sorted({x.astimezone(NY).date() for x in c.base}); assert faits == jours[3:6] and not lanceur.ALERTES.lignes, (faits, lanceur.ALERTES.lignes); print("ok serveur : trois séances d'affilée sans GitHub")
    shutil.rmtree(DOSSIER, ignore_errors=True)
