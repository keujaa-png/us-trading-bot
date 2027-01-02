"""Tests hors ligne de la version IBKR avec contrats à terme : Nasdaq (MNQ), obligations (ZT, UB, MWN, ZN, CGB, XT) et S&P 500 (MES). `python test_futures.py`"""
import os

os.environ.update(COURTIER="ibkr", IBKR_FUTURES="oui")      # lus au chargement des robots
import logging
import types
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

import test_ibkr as ti
import test_soir as ts
import test_zone as tz
import bot_soir
import bot_taux as bx
import bot_zone as bz
import ibkr
import lanceur
from ib_async import IB, CommissionReport, Contract, Execution, Fill, OrderState, OrderStatus as Etat, PortfolioItem, Position, Trade
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus
from alpaca.data.enums import DataFeed
from alpaca.trading.requests import GetOrdersRequest

NY, H = bz.NY, tz.Horloge
NIV = {"ZT": 101.5, "UB": 104.0, "MWN": 104.0, "ZN": 104.9, "CGB": 115.0, "XT": 95.2, "MES": 7300.0, "SXM": 2090.0}
MARGE = {"MNQ": .08, "ZT": .007, "UB": .05, "MWN": .05, "ZN": .02, "CGB": .03, "XT": .03, "MES": .07, "SXM": .09}
ti.FIXES.update(SHY=80.9, TLT=77.8, BIL=91.0, IEF=89.6, SPY=723.0, FXC=67.56, FXA=64.21, EWC=57.17)
CHANGE = {"CGB": .6914, "SXM": .6914, "XT": .6478}
POINTS = {k: v[1] for k, v in ibkr.FUTURES.items()}
val = lambda n, px: ibkr.montant_local(n, px) * CHANGE.get(n, 1.0)      # valeur d'un contrat en dollars


class FauxIB(ti.FauxIB):
    """Ajoute les contrats à terme : position signée par échéance, gains versés en espèces, aucune mise à payer."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.fut, self.cours_ko, self.lectures, self.fermes, self.refus_filet, self.bloque_oca = {}, False, 0, set(), False, False      # {(contrat, échéance): [quantité signée, prix moyen]}

    def niveau(self, nom): return self.px("QQQ") * 41.5 if nom == "MNQ" else NIV[nom]
    def capital(self): return super().capital() + sum(q * (val(n, self.niveau(n)) - val(n, p)) for (n, _), (q, p) in self.fut.items())
    def marge(self): return super().marge() + sum(abs(q) * val(n, self.niveau(n)) * MARGE[n] for (n, _), (q, _) in self.fut.items())
    def contrat_f(self, nom, mois, bourse=""): return Contract(secType="FUT", conId=int(mois) * 10 + sorted(POINTS).index(nom), symbol="TSE60" if nom == "SXM" else nom, tradingClass=nom, lastTradeDateOrContractMonth=mois + "19", multiplier=str(POINTS[nom]), exchange=bourse, currency=ibkr.DEVISES.get(nom, ("USD",))[0])
    def positions(self, account=""): return super().positions(account) + [Position(account, self.contrat_f(n, m), q, p * POINTS[n]) for (n, m), (q, p) in self.fut.items()]
    def portfolio(self, account=""): return super().portfolio(account) + [PortfolioItem(self.contrat_f(n, m), q, self.niveau(n), q * self.niveau(n) * POINTS[n], p * POINTS[n], 0, 0, account) for (n, m), (q, p) in self.fut.items()]
    def qualifyContracts(self, *contracts):
        c = contracts[0]
        if c.secType != "FUT": return super().qualifyContracts(*contracts)
        assert (c.symbol, c.tradingClass) in (("TSE60", "SXM"), (c.symbol, "")) and c.symbol != "SXM", "nom inconnu d'IBKR"; n = ibkr.nom_futur(c); assert c.exchange == ibkr.FUTURES[n][0] and c.currency == ibkr.DEVISES.get(n, ("USD",))[0] and len(c.lastTradeDateOrContractMonth) == 6; return [self.contrat_f(n, c.lastTradeDateOrContractMonth, c.exchange)]
    def reqMarketDataType(self, marketDataType): assert marketDataType == 3
    def reqTickers(self, *contracts, regulatorySnapshot=False):
        self.lectures += 1
        if self.cours_ko: raise TimeoutError
        n = self.niveau(ibkr.nom_futur(contracts[0])); return [types.SimpleNamespace(marketPrice=lambda: n, close=n)]

    def whatIfOrder(self, contract, order):
        if contract.secType != "FUT": return super().whatIfOrder(contract, order)
        assert order.outsideRth and contract.exchange; n = ibkr.nom_futur(contract)
        if n in self.interdits: return OrderState(whatIfErrorCode=201, whatIfErrorString=self.interdits[n])
        k = ti.HKD if self.devise == "HKD" else 1; m = float(order.totalQuantity) * val(n, self.niveau(n)) * MARGE[n] * k
        return OrderState(initMarginChange=f"{m:.2f}", maintMarginChange=f"{m:.2f}", initMarginAfter=f"{self.marge() * k + m:.2f}", equityWithLoanAfter=f"{self.capital() * k:.2f}")

    def placeOrder(self, contract, order):
        if contract.secType != "FUT": return super().placeOrder(contract, order)
        assert self.lie and order.orderRef and order.orderType == "MKT" and order.outsideRth and contract.exchange == ibkr.FUTURES[ibkr.nom_futur(contract)][0]
        self.n += 1; order.orderId = self.n; t = Trade(contract, order, Etat(orderId=self.n, status="PendingSubmit", filled=0, remaining=order.totalQuantity)); self._trades.append(t); self.envoyes.append(t)
        if self.marche.get_clock().is_open and ibkr.nom_futur(contract) in self.fermes:
            t.orderStatus.status = "PreSubmitted"
        elif order.goodAfterTime:
            assert order.tif == "GTC" and order.goodAfterTime.endswith((" 09:30:00 US/Eastern", " 16:05:00 US/Eastern")) and self.depart(t) > H.t, order.goodAfterTime; t.orderStatus.status = "PreSubmitted"; self.file.append(t)
            if self.refus_filet and order.orderRef.startswith("filet-"): self.file.pop(); t.orderStatus.status = "Inactive"
        elif self.marche.get_clock().is_open:
            if self.bloque_oca and order.ocaGroup: t.orderStatus.status = "Inactive"; return t
            assert order.tif == "DAY"; self.executer(t, self.niveau(ibkr.nom_futur(contract)), H.t)
        else: raise AssertionError("partirait la nuit")      # les futures cotent la nuit : sans heure de départ, l'ordre partirait tout de suite
        return t

    def depart(self, t): return datetime.strptime(t.order.goodAfterTime, "%Y%m%d %H:%M:%S US/Eastern").replace(tzinfo=NY)
    def cancelOrder(self, order, manualCancelOrderTime=""): super().cancelOrder(order); self.file = [t for t in self.file if t.order is not order]

    def executer(self, t, px, quand):
        if t.contract.secType != "FUT": return super().executer(t, px, quand)
        n, m, q, o = ibkr.nom_futur(t.contract), t.contract.lastTradeDateOrContractMonth[:6], int(t.order.totalQuantity) * (1 if t.order.action == "BUY" else -1), t.order
        a, p = self.fut.pop((n, m), [0, 0.0]); assert a or not o.goodAfterTime, "sortie oubliée : ouvre une position à l'envers"; assert a * q >= 0 or abs(q) <= abs(a), "retourne la position"
        if a * q < 0: self.dollars += -q * (val(n, px) - val(n, p)); b = [a + q, p]
        else: b = [a + q, (a * p + q * px) / (a + q)]
        if b[0]: self.fut[(n, m)] = b
        assert self.capital() >= self.marge() - 1, "marge dépassée"
        f = Fill(t.contract, Execution(execId=f"{o.orderId}.0", time=quand.astimezone(timezone.utc), acctNumber=o.account, side="BOT" if q > 0 else "SLD", shares=abs(q), price=px, orderRef=o.orderRef), CommissionReport(), quand)
        t.fills.append(f); self._fills.append(f); t.orderStatus.status, t.orderStatus.filled, t.orderStatus.remaining, t.orderStatus.avgFillPrice = "Filled", abs(q), 0, px
        for x in [x for x in self._trades if o.ocaGroup and x.order.ocaGroup == o.ocaGroup and x is not t and not x.isDone()]: assert (x.order.ocaType, o.ocaType) == (1, 1); FauxIB.cancelOrder(self, x.order)      # IBKR annule le reste du groupe

    def avancer(self):      # chaque ordre part à son heure, robot en marche ou non
        for o in [o for o in self.file if o.contract.secType == "FUT" and self.depart(o) <= H.t]:
            h = self.depart(o); self.file.remove(o); px = self.dc.d[self.dc.d.index >= h].iloc[0].open if h.hour == 9 else self.dc.d[self.dc.d.index < h].iloc[-1].close
            assert h.hour != 9 or self.dc.d[self.dc.d.index >= h].index[0].astimezone(NY).date() == h.date(), "mauvais jour"; self.executer(o, px * 41.5, h + timedelta(seconds=1))
        if any(o.contract.secType != "FUT" for o in self.file): ti.FauxIB.avancer(self)


def installer(d, capital=1_000_000.0, **k):
    garde, ti.FauxIB = ti.FauxIB, FauxIB; c, ib = ti.installer(d, **k); ti.FauxIB = garde; ib.dollars = capital; bx.bz = bz; lanceur.datetime = vrai_dt; return c, ib


vrai_dt = lanceur.datetime


def prix(pente, titres=("SHY", "BIL")):
    """SHY qui bat BIL (pente > 0) ou non ; SPY et IEF au hasard, jusqu'au jour du test."""
    i = pd.bdate_range(end="2026-07-31", periods=900); t = np.arange(900); g = np.random.default_rng(5)
    d = pd.DataFrame({"SHY": 80 * np.exp(pente * t), "BIL": 91.0, "SPY": 500 * np.cumprod(1 + g.normal(.0004, .011, 900)), "IEF": 90 * np.cumprod(1 + g.normal(0, .004, 900)), "actions": 80 * np.cumprod(1 + g.normal(.0003, .010, 900))}, index=i)[list(titres)]
    return d[d.index <= pd.Timestamp(H.t.astimezone(NY).date())]


def etude(d):
    """Poids du S&P pour la séance suivante, calculé comme dans l'étude (science.py), sans reprendre le code du robot."""
    r1, r2 = (d[c].pct_change().fillna(0).to_numpy() for c in d.columns); n = len(d); mo = pd.Series(d.index.to_period("M"), d.index).to_numpy(); S1 = np.zeros(n)
    for dl in [k / 1000 for k in range(26)]:
        w = .6
        for t in range(n):
            w = w * (1 + r1[t]) / (w * (1 + r1[t]) + (1 - w) * (1 + r2[t])); S1[t] += (w - .6) / 26
            if abs(w - .6) > dl: w = .6
    w, S2 = .6, []
    for t in range(n):
        w = w * (1 + r1[t]) / (w * (1 + r1[t]) + (1 - w) * (1 + r2[t])); S2.append(w - .6)
        if t + 1 < n and mo[t + 1] != mo[t]: w = .6
    un = pd.Series(1, d.index); rang = un.groupby(mo).cumsum(); reste = un[::-1].groupby(mo[::-1]).cumsum()[::-1]; S2 = pd.Series(S2, d.index); p = pd.Series(0., d.index)
    p[reste <= 5] = -np.sign(S2.shift(1))[reste <= 5]; p[rang == 1] = np.sign(S2.shift(4))[rang == 1]
    return ((-pd.Series(S1, d.index).shift(1) / .015 + p) / 2).clip(-3, 3) * .5


if __name__ == "__main__":
    logging.disable(logging.CRITICAL); assert bz.FUTURES and (bz.HAUSSE, bz.BAISSE, bz.LEVIER) == ("MNQ+", "MNQ-", 1) and lanceur.TAUX_ACTIF and not lanceur.TRESOR_ACTIF
    import inspect
    for nom in ("reqMarketDataType", "reqTickers", "qualifyContracts"): assert set(inspect.signature(getattr(FauxIB, nom)).parameters) <= set(inspect.signature(getattr(IB, nom)).parameters) | {"self"}, nom
    d = tz.barres_simulees(70, seed=8); ref = tz.reference(d); s = ts.signaux(d); jours = sorted({k[0] for k in ref}); j0 = jours[0]; midi = datetime(j0.year, j0.month, j0.day, 12, 0, tzinfo=NY)
    # échéances : jamais un contrat proche de la livraison, toujours un mois trimestriel
    for k in range(900):
        j = date(2027, 1, 1) + timedelta(days=k)
        for n in ibkr.FUTURES:
            e = ibkr.echeance(n, j); a, m = int(e[:4]), int(e[4:]); f = date(a, m, 15) if n == "XT" else date(a, m, 1) if n not in ("MNQ", "MES", "SXM") else date(a, m, 1) + timedelta(days=(4 - date(a, m, 1).weekday()) % 7 + 14); assert m % 3 == 0 and ibkr.FUTURES[n][5] < (f - j).days <= 110, (n, j, e)
    assert ibkr.echeance("MNQ", date(2027, 3, 11)) == "202703" and ibkr.echeance("MNQ", date(2027, 3, 12)) == "202706" and ibkr.echeance("ZT", date(2027, 2, 22)) == "202706"; print("ok échéances sur 900 jours")
    K = lambda s_, cl, x: ibkr.nom_futur(Contract(secType="FUT", symbol=s_, tradingClass=cl, multiplier=x)); assert [K("TSE60", "SXM", "50"), K("TSE60", "", "50"), K("TSE60", "SXF", "200"), K("TSE60", "", "200"), K("SXM", "", "50"), K("CGB", "CGB", "1000"), K("ES", "ES", "50")] == ["SXM", "SXM", None, None, None, "CGB", None]; print("ok petit contrat de Toronto reconnu sous le nom d'IBKR (TSE60), le grand ignoré")

    # un contrat acheté, un contrat vendu : sens, montant, marge, clôture limitée à ce qui est détenu
    c, ib = installer(d); H.t = midi; v = ib.niveau("MNQ") * 2; assert abs(c.valeur("MNQ+") / v - 1) < 1e-6 and ib.lectures == 1 and c.valeur("MNQ-") and ib.lectures == 1
    assert abs(float(c.get_asset("MNQ+").margin_requirement_long) - 8) < .1 and abs(float(c.get_asset("ZT-").margin_requirement_long) - .7) < .1
    ti.ordre(c, "MNQ-", 5, "a"); assert [x[0] for x in ib.fut.values()] == [-5] and ib.envoyes[-1].order.action == "SELL"; p, = c.get_all_positions(); assert (p.symbol, float(p.qty)) == ("MNQ-", 5) and abs(float(p.market_value) / (5 * v) - 1) < 1e-6
    ti.refuse(lambda: ti.ordre(c, "MNQ+", -1, "b"), "moins d'un contrat"); ti.ordre(c, "MNQ-", -99, "c"); assert not ib.fut and ib.envoyes[-1].order.action == "BUY" and int(ib.envoyes[-1].order.totalQuantity) == 5
    ti.refuse(lambda: ti.ordre(c, "MNQ+", int(2.3e6 / v), "d"), "du capital en un seul ordre"); ib.interdits["MNQ"] = "No trading permission"; ti.refuse(lambda: ti.ordre(c, "MNQ+", 1, "e"), "No trading permission"); assert not ib.fut; print("ok achat et vente de contrats, jamais plus que la position, ordre géant bloqué")
    # cours illisible : estimé avec l'ETF, à partir du dernier rapport connu
    c, ib = installer(d); H.t = midi; ib.cours_ko = True; assert abs(c.valeur("MNQ+") / (ib.niveau("MNQ") * 2) - 1) < .02 and abs(c.valeur("ZT+") / 203000 - 1) < .02 and abs(c.valeur("UB+") / 104000 - 1) < .02; print("ok cours IBKR illisible : estimé avec l'ETF")

    # séances complètes : zone et achat du soir prennent les mêmes décisions qu'avec les ETF, au même moment
    lanceur.PROTECTION_ACTIVE = lanceur.TAUX_ACTIF = False; c, ib = installer(d)
    for j in jours:
        tz.journee(j); q = [x[0] for x in ib.fut.values()]; assert (len(q) == 1 and q[0] > 0 if s[j] else not q) and len(ib.file) == int(s[j]), (j, ib.fut)
    o = sorted((x for x in c.journal.lire() if not x.id.startswith("filet-")), key=lambda x: x.submitted_at); filets = [x for x in c.journal.lire() if x.id.startswith("filet-")]; entrees = [x for x in o if x.id.startswith("zone-") and x.id.split("-")[-1] in ("hausse", "baisse")]
    assert len(filets) == len(entrees) and {x.status for x in filets} == {OrderStatus.CANCELED} and not c.filets(); print(f"ok {len(filets)} sorties de secours déposées, une par entrée, toutes annulées par la vente normale")
    futures = [(x.id, x.symbol.replace("MNQ+", "H").replace("MNQ-", "B"), x.side) for x in o]
    bz.HAUSSE, bz.BAISSE, bz.LEVIER, bz.MARGE_MIN, bz.FUTURES, bz.TITRES = "TQQQ", "SQQQ", 3, 50.0, False, ("QQQ", "TQQQ", "SQQQ"); lanceur.datetime = vrai_dt
    tc = ts.installer(d); [tz.journee(j) for j in jours]; alpaca = [(x.client_order_id, x.symbol.replace("TQQQ", "H").replace("SQQQ", "B"), x.side) for x in tc.ordres]
    bz.HAUSSE, bz.BAISSE, bz.LEVIER, bz.MARGE_MIN, bz.FUTURES, bz.TITRES = "MNQ+", "MNQ-", 1, 5.0, True, ("QQQ", "MNQ+", "MNQ-"); assert futures == alpaca, [x for x in zip(futures, alpaca) if x[0] != x[1]][:3]
    # serveur coupé net au pire moment : la sortie de secours fait le travail chez IBKR, sans jamais ouvrir de position à l'envers
    class Coupure(BaseException): pass
    def couper(f, quand=lambda *a: True):
        def g(*a, **k): r = f(*a, **k); (_ for _ in ()).throw(Coupure()) if quand(*a) else None; return r
        return g
    def jouer(j, **k):
        try: tz.journee(j, **k); return False
        except Coupure: c.fermer(); return True
    lanceur.SOIR_ACTIF = False; je, me = next((j, m) for (j, m), p in ref.items() if p > 0 and ref.get((j, m - 30), 0) == 0 and m < 300 and jours.index(j) < 50); jb, mb = next((j, m) for (j, m), p in ref.items() if p < 0 and ref.get((j, m - 30), 0) == 0 and m < 300 and jours.index(j) < 50); vrai_c, vrai_s, vrai_a = bz.controle, bz.sans_filet, bot_soir.achat
    for nom, j, m in (("acheteuse", je, me), ("vendeuse", jb, mb)):
        c, ib = installer(d); bz.controle = couper(vrai_c, lambda p: p.hour * 60 + p.minute - 570 == m); assert jouer(j) and ib.fut and list(c.filets().values()) == [abs(x[0]) for x in ib.fut.values()]; c.fermer(); bz.controle = vrai_c
        lanceur.ALERTES.lignes.clear(); logging.disable(logging.NOTSET); suivant = jours[jours.index(j) + 1]; H.t = datetime(suivant.year, suivant.month, suivant.day, 8, tzinfo=NY); pos_ = c.get_all_positions(); c.get_orders(GetOrdersRequest(status=QueryOrderStatus.ALL)); logging.disable(logging.CRITICAL); f = [x for x in c.journal.lire() if x.id.startswith("filet-")]
        assert not pos_ and not ib.fut and len(f) == 1 and f[0].status == OrderStatus.FILLED and f[0].filled_at.astimezone(NY).strftime("%d %H:%M") == f"{j:%d} 16:05" and abs(float(f[0].filled_avg_price) / (d[d.index.date == j].close.iloc[-1] * 41.5) - 1) < .02, f
        assert str(j) in bz.rapport(); assert not jouer(suivant) and not ib.fut and not c.filets(); print(f"ok serveur coupé en séance avec une position {nom} : fermée à 16h05 par IBKR, journal remis à jour, reprise normale le lendemain")
    # coupé juste après la vente normale, avant le ménage : IBKR a déjà annulé la sortie de secours
    c, ib = installer(d); bz.sans_filet = lambda tc: (_ for _ in ()).throw(Coupure()) if any(t.order.ocaGroup and t.isDone() and not t.order.goodAfterTime for t in ib._trades) else vrai_s(tc); assert jouer(je) and not ib.fut and not ib.file; bz.sans_filet = vrai_s; suivant = jours[jours.index(je) + 1]; assert not jouer(suivant) and not ib.fut and not c.filets() and not [x for x in c.journal.lire() if x.id.startswith("filet-") and float(x.filled_qty)]; print("ok serveur coupé juste après la vente : aucune position à l'envers")
    # refusée par IBKR : signalé, et redéposée au contrôle suivant ; vente bloquée par le groupe : la sortie de secours est retirée et la vente repart
    c, ib = installer(d); ib.refus_filet = True; lanceur.ALERTES.lignes.clear(); logging.disable(logging.NOTSET); logging.getLogger().addHandler(lanceur.ALERTES); alertes_ = []
    def apres(p): r = vrai_c(p); alertes_.extend(x for x in lanceur.ALERTES.lignes if "non déposée" in x); ib.refus_filet = False; vus_.append((bool(ib.fut), bool(c.filets()))); return r
    vus_ = []; bz.controle = apres; H.t = datetime(je.year, je.month, je.day, 9, 30, tzinfo=NY) + timedelta(minutes=me)
    while H.t.hour < 16: ib.refus_filet = not vus_; apres(H.t); H.t = H.t.replace(second=0, microsecond=0) + timedelta(minutes=30 - H.t.minute % 30)
    assert alertes_ and vus_[0] == (True, False) and all(a == b for a, b in vus_[1:]) and any(b for _, b in vus_[1:]), vus_; bz.controle = vrai_c
    c, ib = installer(d); ib.bloque_oca = True; assert not jouer(je) and not ib.fut and not c.filets() and any(x.id.endswith("-bis") and x.status == OrderStatus.FILLED for x in c.journal.lire()); logging.getLogger().removeHandler(lanceur.ALERTES); logging.disable(logging.CRITICAL); print("ok sortie de secours refusée ou gênante : signalé, redéposée, et la vente passe quand même")
    # achat du soir : revente déposée dans la minute ; serveur arrêté jusqu'au lendemain 11 h
    lanceur.SOIR_ACTIF = True; c, ib = installer(d); js = next(j for j in jours[:-3] if s[j]); bot_soir.achat = couper(vrai_a); assert jouer(js) and sum(x[0] for x in ib.fut.values()) > 0 and len(ib.file) == 1 and not c.filets(); bot_soir.achat = vrai_a; suivant = jours[jours.index(js) + 1]; H.t = datetime(suivant.year, suivant.month, suivant.day, 11, tzinfo=NY); assert not c.get_all_positions() and next(f for f in ib._fills if f.execution.orderRef.endswith("vente")).execution.time.astimezone(NY).strftime("%H:%M") == "09:30"; print("ok achat du soir puis serveur arrêté : revendu à l'ouverture suivante")
    c, ib = installer(d); expo = []
    for j in jours[:20]: tz.journee(j)
    for t in ib.envoyes:
        if t.order.orderRef.startswith("zone") and t.order.orderRef.split("-")[-1] in ("hausse", "baisse"): expo.append(float(t.order.totalQuantity) * 2 * t.orderStatus.avgFillPrice / 1e6)
    nuits = [x for x in c.journal.lire() if x.id.startswith("soir") and x.id.endswith("vente") and x.status == OrderStatus.FILLED]; assert nuits and all(x.filled_at.astimezone(NY).strftime("%H:%M") == "09:30" for x in nuits) and 1.2 < max(expo) <= 2.05
    assert {t.order.action for t in ib.envoyes if t.order.orderRef.endswith("baisse")} == {"SELL"}; print(f"ok {len(jours)} séances : {len(o)} ordres aux mêmes moments et dans le même sens qu'avec les ETF, taille jusqu'à {max(expo):.2f}x le capital"); print("  ", bz.rapport().replace("\n", " | ")); print("  ", bot_soir.rapport())
    # gain de la zone compté dans le bon sens pour une vente
    c, ib = installer(d); H.t = midi; ti.ordre(c, "MNQ-", 2, "zone-x-baisse"); vrai = ib.niveau; ib.niveau = lambda n: vrai(n) * (.99 if n == "MNQ" else 1); ti.ordre(c, "MNQ-", -2, "zone-x-fin0"); assert "+1.00%" in bz.rapport() and abs(ib.dollars - 1e6 - 4 * vrai("MNQ") * .01) < 1, bz.rapport(); print("ok un contrat vendu gagne quand le Nasdaq baisse")

    # Trésor : calendrier, comparé à l'étude écrite séparément
    fer = {date(2027, *x) for x in ((1, 1), (1, 18), (2, 15), (3, 26), (5, 31), (6, 18), (7, 5), (9, 6), (11, 25), (12, 24))}; cal = [x.date() for x in pd.bdate_range("2027-01-01", "2028-02-29") if x.date() not in fer]
    u = pd.Series(1, pd.DatetimeIndex(cal)); mo = u.index.to_period("M"); voulu = ((u[::-1].groupby(mo[::-1]).cumsum()[::-1] <= 5).astype(int) - (u.groupby(mo).cumsum() <= 5).astype(int)).to_numpy()
    for k, j in enumerate(cal[:-45]): assert np.sign(bx.expo_mois(j, [x for x in cal if j.replace(day=1) <= x <= j + timedelta(days=62)])) == voulu[k + 1], j
    print("ok calendrier : achat les 5 dernières séances, vente les 5 premières")
    # signal du 2 ans : décidé en fin de mois, comparé à un calcul séparé
    rng = np.random.default_rng(3); i = pd.bdate_range("2025-01-01", "2026-12-31"); x = pd.DataFrame({"SHY": 80 * np.cumprod(1 + rng.normal(0, .001, len(i))), "BIL": 91 * np.cumprod(1 + np.full(len(i), .0001))}, index=i); r = (x.SHY / x.BIL); brut = (np.sign(r / r.shift(189) - 1) + np.sign(r / r.shift(252) - 1)) / 2 * (.08 / (3 * r.pct_change().rolling(63).std() * 252 ** .5)).clip(upper=1)
    fin = brut[pd.Series(i.to_period("M")).ne(pd.Series(i.to_period("M")).shift(-1)).to_numpy()]
    for j in i[290:]: dernier = j in fin.index; assert abs(bx.signal_2ans(x, j.date(), dernier) - (fin[fin.index <= j] if dernier else fin[fin.index < j.replace(day=1)]).iloc[-1]) < 1e-9, j
    print("ok signal du 2 ans figé entre deux fins de mois")
    for sig, att in ((.0005, 1.0), (.003, None)):      # taux calmes : taille pleine ; taux de 1980 : taille réduite, même sens, et un prix aberrant ne fait pas plus que réduire
        z = x.copy(); z["SHY"] = 80 * np.cumprod(1 + np.random.default_rng(8).normal(.0006, sig, len(i))); s = bx.signal_2ans(z, i[-1].date(), True); ag = 3 * (z.SHY / z.BIL).pct_change().iloc[-63:].std() * 252 ** .5; assert s == att if att else 0 < s < 1 and abs(s * ag - .08) < 1e-9, (sig, s, ag)
    print(f"ok taux agités : position à 2 ans ramenée de 3x à {3 * s:.1f}x le capital")

    # fonds de pension : même poids que l'étude, jour par jour, fins de mois comprises
    H.t = datetime(2026, 7, 31, 16, tzinfo=NY); q = prix(0, ("SPY", "IEF")); ref_ = etude(q); cal_ = [x.date() for x in q.index] + [x.date() for x in pd.bdate_range("2026-08-03", "2026-10-30")]; ecarts = []
    for k in range(700, len(q) - 24): j = q.index[k].date(); ecarts.append(abs(bx.poids_fonds(q, j, [x for x in cal_ if j.replace(day=1) <= x <= j + timedelta(days=62)]) - ref_.iloc[k + 1]))
    assert max(ecarts) < 1e-3 and ref_.abs().max() > .3, max(ecarts); print(f"ok fonds de pension : même poids que l'étude sur {len(ecarts)} jours (écart max {max(ecarts):.5f})")
    # Canada : prix d'EWC ramenés en dollars canadiens, dernier prix d'il y a un quart d'heure, FXC muet toléré, EWC muet refusé
    jj = pd.bdate_range("2023-07-03", "2026-07-30"); g = np.random.default_rng(9); base = pd.DataFrame({"EWC": 40 * np.cumprod(1 + g.normal(0, .01, len(jj))), "FXC": 70 * np.cumprod(1 + g.normal(0, .004, len(jj))), "IEF": 90 * np.cumprod(1 + g.normal(0, .004, len(jj)))}, index=jj.tz_localize(NY)); muets = set()
    class FauxPrix:
        def get_stock_bars(self, r):
            assert r.feed == DataFeed.SIP and (r.timeframe.unit_value.value == "Day" or r.end.replace(tzinfo=timezone.utc) <= H.t.astimezone(timezone.utc) - timedelta(minutes=15))
            if r.timeframe.unit_value.value == "Day": x = base
            else: m_ = pd.date_range("2026-07-31 15:00", "2026-07-31 15:42", freq="min", tz=NY); x = pd.DataFrame({"EWC": 50.0, "FXC": 69.0, "IEF": 91.0}, index=m_); x.iloc[-1] = [51.0, 68.0, 92.0]
            if "tout" in muets and r.timeframe.unit_value.value != "Day": return types.SimpleNamespace(df=pd.DataFrame())
            x = x.drop(columns=[c_ for c_ in muets if r.timeframe.unit_value.value != "Day"]); x.index = x.index.tz_convert("UTC"); return types.SimpleNamespace(df=x.stack().swaplevel().sort_index().rename("close").to_frame())
    vraie_date, bx.datetime = bx.datetime, tz.FauxDatetime; H.t = datetime(2026, 7, 31, 15, 58, tzinfo=NY)
    q = bx.canada(FauxPrix()); assert list(q.columns) == ["actions", "IEF"] and q.index[-1] == pd.Timestamp("2026-07-31") and abs(q.actions.iloc[-1] - 51 / 68) < 1e-9 and q.IEF.iloc[-1] == 92 and len(q) == len(jj) + 1 and abs(q.actions.iloc[5] - base.EWC.iloc[5] / base.FXC.iloc[5]) < 1e-12
    muets.add("FXC"); q = bx.canada(FauxPrix()); assert abs(q.actions.iloc[-1] - 51 / base.FXC.iloc[-1]) < 1e-9; muets.add("EWC"); q = bx.canada(FauxPrix()); assert q.index[-1] == pd.Timestamp("2026-07-30"); ti.refuse(lambda: bx.poids_fonds(q, date(2026, 7, 31), cal_), "dernier le 30/07/2026"); muets.add("tout"); assert bx.canada(FauxPrix()).index[-1] == pd.Timestamp("2026-07-30"); bx.datetime = vraie_date; print("ok prix du Canada tirés de New York, rien décidé sans cours du jour")
    # deux mois avec tout : zone, soir, 2 ans, fin de mois ; aucune alerte, positions justes chaque soir
    lanceur.TAUX_ACTIF = True; c, ib = installer(d); pente = [-.0001]; bx.clotures = lambda dc, titres=("SHY", "BIL"), jours=460: prix(pente[0], titres); bx.canada = lambda dc, jours=1100: prix(0, ("actions", "IEF")); lanceur.ALERTES.lignes.clear(); logging.disable(logging.NOTSET); [h.setLevel(100) for h in logging.getLogger().handlers if h is not lanceur.ALERTES]; logging.getLogger().addHandler(lanceur.ALERTES)
    ib.dollars -= 0; ib.pos = {"BIL": int(1e6 / ti.FIXES["BIL"])}; ib.dollars = 1e6 - ib.pos["BIL"] * ti.FIXES["BIL"]; c.journal = None; os.makedirs(ti.DOSSIER, exist_ok=True); H.t = midi; ib.pos, garde = {}, ib.pos; c.get_account(); ib.pos = garde
    lu = lambda n: sum(q for (a, _), (q, _) in ib.fut.items() if a == n); w = [x.date() for x in pd.bdate_range(j0.replace(day=1), jours[-1] + timedelta(days=70))]; vus = []; alertes = []; vf = []
    for j in jours:
        if j == jours[25]: pente[0] = .0001
        tz.journee(j); alertes += lanceur.ALERTES.lignes; e = np.sign(bx.expo_mois(j, [x for x in w if x >= j.replace(day=1)])); assert np.sign(lu("UB")) == e and abs(lu("UB")) in (0, 3), (j, ib.fut); vus.append(lu("ZT")); assert len({k[0] for k in ib.fut}) == len(ib.fut)
        assert np.sign(lu("CGB")) == np.sign(lu("XT")) == e and (not e or abs(abs(lu("CGB")) - .65 * ib.capital() / val("CGB", 115)) < 1.6 and abs(abs(lu("XT")) - .43 * ib.capital() / val("XT", 95.2)) < 1.6), (j, ib.fut, ib.capital()); wf = bx.poids_fonds(prix(0, ("SPY", "IEF")), j, [x for x in w if x >= j.replace(day=1)]); wc = bx.poids_fonds(prix(0, ("actions", "IEF")), j, [x for x in w if x >= j.replace(day=1)]); vf.append((lu("MES") * 36500 / ib.capital(), lu("ZN") * 104900 / ib.capital(), wf, lu("SXM") * val("SXM", 2090) / ib.capital(), wc))
    assert not alertes, alertes[:3]
    assert set(np.sign(vus)) == {-1, 1} and min(vus) == -15 and max(vus) >= 14, vus; ech = {m for t in ib.envoyes if t.contract.symbol == "ZT" for m in [t.contract.lastTradeDateOrContractMonth[:6]]}; assert ech == {"202606", "202609"}, ech; print(f"ok {len(jours)} séances avec les cinq stratégies : 2 ans {vus[0]:+d} puis {vus[-1]:+d} contrats, échéances {' et '.join(sorted(ech))}, aucune alerte"); print("  ", bx.rapport())
    a = np.array(vf); assert np.abs(a[:, 0] - a[:, 2]).max() < .08 and np.abs(a[:, 1] + 1.25 * (a[:, 2] + a[:, 3])).max() < .10 and np.abs(a[:, 3] - a[:, 4]).max() < .08 and len(set(np.sign(a[:, 0]))) >= 2 and len(set(np.sign(a[:, 3]))) >= 2, a; heures = {t.order.orderRef.split("-")[2]: f.execution.time.astimezone(NY).strftime("%H:%M") for t in ib.envoyes if t.order.orderRef.startswith("taux") for f in t.fills}; assert heures["XT+"] == heures["XT"] == "10:05" if "XT" in heures else heures["XT+"] == "10:05", heures; print(f"ok fonds de pension suivi au contrat près (S&P de {a[:, 0].min():+.0%} à {a[:, 0].max():+.0%}, Toronto de {a[:, 3].min():+.0%} à {a[:, 3].max():+.0%}, Trésor en face des deux), Canada 8 contrats, Australie 6 à 10h05")
    # petit compte : contrat dix fois plus petit, ou rien ; refus ; double passage
    fermer = lambda j: datetime(j.year, j.month, j.day, 15, 58, 45, tzinfo=NY); k = next(x for x in jours if bx.expo_mois(x, [y for y in w if y >= x.replace(day=1)]) > 0)
    for cap, att in ((1e6, {"UB": 3}), (1e5, {"MWN": 3}), (1e4, {})):
        c, ib = installer(d, capital=cap); H.t = fermer(k); bx.agir(); q = {n: a for (n, _), (a, _) in ib.fut.items() if n in ("UB", "MWN")}; assert q == att, (cap, ib.fut); n = len(ib.envoyes); bx.agir(); assert len(ib.envoyes) == n
    c, ib = installer(d); H.t = fermer(k); ib.interdits["UB"] = "No trading permission"; lanceur.ALERTES.lignes.clear(); bx.agir(); assert len(lanceur.ALERTES.lignes) == 1 and lu("ZT") == 15 and lu("CGB") == 8; print("ok petit compte en MWN, refus signalé, un seul ordre par passage")
    vrai = bx.clotures; bx.clotures = lambda dc, titres=("SHY", "BIL"), jours=460: prix(.0001, titres).iloc[-100:]; c, ib = installer(d); H.t = fermer(k); ib.fut = {("ZT", ibkr.echeance("ZT", k)): [-15, 101.5]}; c.journal = None; ib.fut, garde = {}, ib.fut; c.get_account(); ib.fut = garde; bx.agir(); assert lu("ZT") == -15 and lu("UB") == 3 and lu("CGB") == 8 and not lu("MES"); bx.clotures = vrai; print("ok prix illisibles : le 2 ans ne change pas, le reste passe")
    # Canada illisible, fermé ou coupé : la couverture ne suit que ce qui est détenu, le reste passe
    bon = bx.canada; k2 = next(x for x, y in zip(jours, vf) if abs(y[4]) > .1)
    for panne in ("prix", "fermé", "coupé"):
        c, ib = installer(d); H.t = fermer(k2); lanceur.ALERTES.lignes.clear()
        if panne == "prix": bx.canada = lambda dc, jours=1100: bon(dc).iloc[:-1]
        elif panne == "fermé": ib.fermes = {"SXM", "CGB"}
        else: bx.SANS.add("SXM")
        bx.agir(); bx.canada = bon; bx.SANS.clear(); wf = bx.poids_fonds(prix(0, ("SPY", "IEF")), k2, [x for x in w if x >= k2.replace(day=1)]); assert not lu("SXM") and lu("MES") and abs(lu("ZN") * 104900 / 1e6 + 1.25 * wf) < .06 and any("Canada" in x or "SXM" in x for x in lanceur.ALERTES.lignes) == (panne != "coupé"), (panne, ib.fut, lanceur.ALERTES.lignes)
    c, ib = installer(d); H.t = fermer(k2); c.get_account(); ib.fut = {("SXM", ibkr.echeance("SXM", k2)): [4, 2090.0]}; bx.canada = lambda dc, jours=1100: bon(dc).iloc[:-1]; bx.agir(); bx.canada = bon; assert lu("SXM") == 4 and abs(lu("ZN") * 104900 / ib.capital() + 1.25 * (wf + 4 * val("SXM", 2090) / ib.capital())) < .06, ib.fut; print("ok Canada illisible, fermé ou coupé : position inchangée et couverture juste")
    # Montréal fermé : l'ordre est retiré, signalé, et repasse le lendemain ; contrat coupé par IBKR_SANS
    c, ib = installer(d); H.t = fermer(k); ib.fermes = {"CGB"}; lanceur.ALERTES.lignes.clear(); bx.agir(); assert not lu("CGB") and [t.orderStatus.status for t in ib.envoyes if t.contract.symbol == "CGB"] == ["Cancelled"] and len(lanceur.ALERTES.lignes) == 1 and "retiré" in lanceur.ALERTES.lignes[0], lanceur.ALERTES.lignes
    ib.fermes = set(); H.t = fermer(jours[jours.index(k) + 1]); bx.agir(); assert lu("CGB") == 8; print("ok marché canadien fermé : ordre retiré, repassé le lendemain")
    bx.SANS.add("CGB"); c, ib = installer(d); H.t = fermer(k); bx.agir(); assert not lu("CGB") and lu("UB") == 3; bx.SANS.clear(); print("ok contrat coupé par IBKR_SANS")
    # levier x1,25 : mêmes contrats, 1,25 fois plus gros, et aucune alerte après la clôture
    os.environ["IBKR_LEVIER"] = "1.25"; c, ib = installer(d); H.t = fermer(k); bx.agir(); assert abs(lu("ZT")) in (18, 19) and lu("UB") in (3, 4) and lu("CGB") == 10, ib.fut
    part = {p.symbol: float(p.market_value) / float(c.get_account().equity) for p in c.get_all_positions()}; assert not bx.anomalies(c, k, part); n, px = bz.taille(c, c.donnees, "MNQ+", 2.0); assert abs(n * px - 2.5e6) <= px + 1e-6 or n * px < 2.5e6; print(f"ok levier x1,25 : {dict((a, q) for (a, _), (q, _) in ib.fut.items())}, zone jusqu'à {n * px / ib.capital():.2f}x le compte"); del os.environ["IBKR_LEVIER"]
    ti.shutil.rmtree(ti.DOSSIER, ignore_errors=True)
