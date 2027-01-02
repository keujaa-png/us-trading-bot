"""Tests hors ligne de la version IBKR avec contrats à terme : Nasdaq (MNQ) et Trésor (ZT, UB, MWN). `python test_futures.py`"""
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
from alpaca.trading.requests import GetOrdersRequest

NY, H = bz.NY, tz.Horloge
NIV = {"ZT": 101.5, "UB": 104.0, "MWN": 104.0}
MARGE = {"MNQ": .08, "ZT": .007, "UB": .05, "MWN": .05}
ti.FIXES.update(SHY=80.9, TLT=77.8, BIL=91.0)
POINTS = {k: v[1] for k, v in ibkr.FUTURES.items()}


class FauxIB(ti.FauxIB):
    """Ajoute les contrats à terme : position signée par échéance, gains versés en espèces, aucune mise à payer."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.fut, self.cours_ko, self.lectures = {}, False, 0      # {(contrat, échéance): [quantité signée, prix moyen]}

    def niveau(self, nom): return self.px("QQQ") * 41.5 if nom == "MNQ" else NIV[nom]
    def capital(self): return super().capital() + sum(q * POINTS[n] * (self.niveau(n) - p) for (n, _), (q, p) in self.fut.items())
    def marge(self): return super().marge() + sum(abs(q) * POINTS[n] * self.niveau(n) * MARGE[n] for (n, _), (q, _) in self.fut.items())
    def contrat_f(self, nom, mois, bourse=""): return Contract(secType="FUT", conId=int(mois) * 10 + sorted(POINTS).index(nom), symbol=nom, lastTradeDateOrContractMonth=mois + "19", multiplier=str(POINTS[nom]), exchange=bourse, currency="USD")
    def positions(self, account=""): return super().positions(account) + [Position(account, self.contrat_f(n, m), q, p * POINTS[n]) for (n, m), (q, p) in self.fut.items()]
    def portfolio(self, account=""): return super().portfolio(account) + [PortfolioItem(self.contrat_f(n, m), q, self.niveau(n), q * self.niveau(n) * POINTS[n], p * POINTS[n], 0, 0, account) for (n, m), (q, p) in self.fut.items()]
    def qualifyContracts(self, *contracts):
        c = contracts[0]
        if c.secType != "FUT": return super().qualifyContracts(*contracts)
        assert c.exchange == ibkr.FUTURES[c.symbol][0] and len(c.lastTradeDateOrContractMonth) == 6; return [self.contrat_f(c.symbol, c.lastTradeDateOrContractMonth, c.exchange)]
    def reqMarketDataType(self, marketDataType): assert marketDataType == 3
    def reqTickers(self, *contracts, regulatorySnapshot=False):
        self.lectures += 1
        if self.cours_ko: raise TimeoutError
        n = self.niveau(contracts[0].symbol); return [types.SimpleNamespace(marketPrice=lambda: n, close=n)]

    def whatIfOrder(self, contract, order):
        if contract.secType != "FUT": return super().whatIfOrder(contract, order)
        assert order.outsideRth and contract.exchange; n = contract.symbol
        if n in self.interdits: return OrderState(whatIfErrorCode=201, whatIfErrorString=self.interdits[n])
        k = ti.HKD if self.devise == "HKD" else 1; m = float(order.totalQuantity) * POINTS[n] * self.niveau(n) * MARGE[n] * k
        return OrderState(initMarginChange=f"{m:.2f}", maintMarginChange=f"{m:.2f}", initMarginAfter=f"{self.marge() * k + m:.2f}", equityWithLoanAfter=f"{self.capital() * k:.2f}")

    def placeOrder(self, contract, order):
        if contract.secType != "FUT": return super().placeOrder(contract, order)
        assert self.lie and order.orderRef and order.orderType == "MKT" and order.outsideRth and contract.exchange == ibkr.FUTURES[contract.symbol][0]
        self.n += 1; order.orderId = self.n; t = Trade(contract, order, Etat(orderId=self.n, status="PendingSubmit", filled=0, remaining=order.totalQuantity)); self._trades.append(t); self.envoyes.append(t)
        if self.marche.get_clock().is_open:
            assert order.tif == "DAY" and not order.goodAfterTime; self.executer(t, self.niveau(contract.symbol), H.t)
        else:       # la nuit, les futures cotent : sans heure de départ, l'ordre partirait tout de suite
            assert order.tif == "GTC" and order.goodAfterTime.endswith(" 09:30:00 US/Eastern"), "partirait la nuit"; t.orderStatus.status = "PreSubmitted"; self.file.append(t)
        return t

    def executer(self, t, px, quand):
        if t.contract.secType != "FUT": return super().executer(t, px, quand)
        n, m, q, o = t.contract.symbol, t.contract.lastTradeDateOrContractMonth[:6], int(t.order.totalQuantity) * (1 if t.order.action == "BUY" else -1), t.order
        a, p = self.fut.pop((n, m), [0, 0.0]); assert a * q >= 0 or abs(q) <= abs(a), "retourne la position"
        if a * q < 0: self.dollars += -q * POINTS[n] * (px - p); b = [a + q, p]
        else: b = [a + q, (a * p + q * px) / (a + q)]
        if b[0]: self.fut[(n, m)] = b
        assert self.capital() >= self.marge() - 1, "marge dépassée"
        f = Fill(t.contract, Execution(execId=f"{o.orderId}.0", time=quand.astimezone(timezone.utc), acctNumber=o.account, side="BOT" if q > 0 else "SLD", shares=abs(q), price=px, orderRef=o.orderRef), CommissionReport(), quand)
        t.fills.append(f); self._fills.append(f); t.orderStatus.status, t.orderStatus.filled, t.orderStatus.remaining, t.orderStatus.avgFillPrice = "Filled", abs(q), 0, px

    def avancer(self):
        t = H.t.astimezone(NY)
        if self.file and self.marche.get_clock().is_open:
            ouv = datetime(t.year, t.month, t.day, 9, 30, tzinfo=NY); x = self.dc.d[self.dc.d.index >= ouv].iloc[0].open; lot, self.file = self.file, []
            for o in lot:
                if o.contract.secType == "FUT":
                    assert datetime.strptime(o.order.goodAfterTime, "%Y%m%d %H:%M:%S US/Eastern").date() == t.date(), "mauvais jour"
                    self.executer(o, x * 41.5, ouv + timedelta(seconds=1))
                else: self.file.append(o); ti.FauxIB.avancer(self)


def installer(d, capital=1_000_000.0, **k):
    garde, ti.FauxIB = ti.FauxIB, FauxIB; c, ib = ti.installer(d, **k); ti.FauxIB = garde; ib.dollars = capital; bx.bz = bz; lanceur.datetime = vrai_dt; return c, ib


vrai_dt = lanceur.datetime


def prix(pente):
    """SHY qui bat BIL (pente > 0) ou non, sur 320 séances avant le 1er juin 2026."""
    i = pd.bdate_range(end="2026-07-31", periods=420); t = np.arange(420); return pd.DataFrame({"SHY": 80 * np.exp(pente * t), "BIL": 91.0}, index=i)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL); assert bz.FUTURES and (bz.HAUSSE, bz.BAISSE, bz.LEVIER) == ("MNQ+", "MNQ-", 1) and lanceur.TAUX_ACTIF and not lanceur.TRESOR_ACTIF
    import inspect
    for nom in ("reqMarketDataType", "reqTickers", "qualifyContracts"): assert set(inspect.signature(getattr(FauxIB, nom)).parameters) <= set(inspect.signature(getattr(IB, nom)).parameters) | {"self"}, nom
    d = tz.barres_simulees(70, seed=8); ref = tz.reference(d); s = ts.signaux(d); jours = sorted({k[0] for k in ref}); j0 = jours[0]; midi = datetime(j0.year, j0.month, j0.day, 12, 0, tzinfo=NY)
    # échéances : jamais un contrat proche de la livraison, toujours un mois trimestriel
    for k in range(900):
        j = date(2027, 1, 1) + timedelta(days=k)
        for n in ibkr.FUTURES:
            e = ibkr.echeance(n, j); a, m = int(e[:4]), int(e[4:]); f = date(a, m, 1) if n != "MNQ" else date(a, m, 1) + timedelta(days=(4 - date(a, m, 1).weekday()) % 7 + 14); assert m % 3 == 0 and ibkr.FUTURES[n][5] < (f - j).days <= 110, (n, j, e)
    assert ibkr.echeance("MNQ", date(2027, 3, 11)) == "202703" and ibkr.echeance("MNQ", date(2027, 3, 12)) == "202706" and ibkr.echeance("ZT", date(2027, 2, 22)) == "202706"; print("ok échéances sur 900 jours")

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
    o = sorted(c.journal.lire(), key=lambda x: x.submitted_at); futures = [(x.id, x.symbol.replace("MNQ+", "H").replace("MNQ-", "B"), x.side) for x in o]
    bz.HAUSSE, bz.BAISSE, bz.LEVIER, bz.MARGE_MIN, bz.FUTURES, bz.TITRES = "TQQQ", "SQQQ", 3, 50.0, False, ("QQQ", "TQQQ", "SQQQ"); lanceur.datetime = vrai_dt
    tc = ts.installer(d); [tz.journee(j) for j in jours]; alpaca = [(x.client_order_id, x.symbol.replace("TQQQ", "H").replace("SQQQ", "B"), x.side) for x in tc.ordres]
    bz.HAUSSE, bz.BAISSE, bz.LEVIER, bz.MARGE_MIN, bz.FUTURES, bz.TITRES = "MNQ+", "MNQ-", 1, 5.0, True, ("QQQ", "MNQ+", "MNQ-"); assert futures == alpaca, [x for x in zip(futures, alpaca) if x[0] != x[1]][:3]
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
    rng = np.random.default_rng(3); i = pd.bdate_range("2025-01-01", "2026-12-31"); x = pd.DataFrame({"SHY": 80 * np.cumprod(1 + rng.normal(0, .001, len(i))), "BIL": 91 * np.cumprod(1 + np.full(len(i), .0001))}, index=i); r = (x.SHY / x.BIL); brut = (np.sign(r / r.shift(189) - 1) + np.sign(r / r.shift(252) - 1)) / 2
    fin = brut[pd.Series(i.to_period("M")).ne(pd.Series(i.to_period("M")).shift(-1)).to_numpy()]
    for j in i[290:]: dernier = j in fin.index; assert bx.signal_2ans(x, j.date(), dernier) == fin[fin.index <= j].iloc[-1] if dernier else bx.signal_2ans(x, j.date(), False) == fin[fin.index < j.replace(day=1)].iloc[-1], j
    print("ok signal du 2 ans figé entre deux fins de mois")

    # deux mois avec tout : zone, soir, 2 ans, fin de mois ; aucune alerte, positions justes chaque soir
    lanceur.TAUX_ACTIF = True; c, ib = installer(d); pente = [-.0001]; bx.clotures = lambda dc: prix(pente[0]); lanceur.ALERTES.lignes.clear(); logging.disable(logging.NOTSET); [h.setLevel(100) for h in logging.getLogger().handlers if h is not lanceur.ALERTES]; logging.getLogger().addHandler(lanceur.ALERTES)
    ib.dollars -= 0; ib.pos = {"BIL": int(1e6 / ti.FIXES["BIL"])}; ib.dollars = 1e6 - ib.pos["BIL"] * ti.FIXES["BIL"]; c.journal = None; os.makedirs(ti.DOSSIER, exist_ok=True); H.t = midi; ib.pos, garde = {}, ib.pos; c.get_account(); ib.pos = garde
    lu = lambda n: sum(q for (a, _), (q, _) in ib.fut.items() if a == n); w = [x.date() for x in pd.bdate_range(j0.replace(day=1), jours[-1] + timedelta(days=70))]; vus = []; alertes = []
    for j in jours:
        if j == jours[25]: pente[0] = .0001
        tz.journee(j); alertes += lanceur.ALERTES.lignes; e = np.sign(bx.expo_mois(j, [x for x in w if x >= j.replace(day=1)])); assert np.sign(lu("UB")) == e and abs(lu("UB")) in (0, 3), (j, ib.fut); vus.append(lu("ZT")); assert len([k for k in ib.fut if k[0] in ("ZT", "UB")]) <= 2
    assert not alertes, alertes[:3]
    assert set(np.sign(vus)) == {-1, 1} and min(vus) == -15 and max(vus) >= 14, vus; ech = {m for t in ib.envoyes if t.contract.symbol == "ZT" for m in [t.contract.lastTradeDateOrContractMonth[:6]]}; assert ech == {"202606", "202609"}, ech; print(f"ok {len(jours)} séances avec les cinq stratégies : 2 ans {vus[0]:+d} puis {vus[-1]:+d} contrats, échéances {' et '.join(sorted(ech))}, aucune alerte"); print("  ", bx.rapport())
    # petit compte : contrat dix fois plus petit, ou rien ; refus ; double passage
    fermer = lambda j: datetime(j.year, j.month, j.day, 15, 58, 45, tzinfo=NY); k = next(x for x in jours if bx.expo_mois(x, [y for y in w if y >= x.replace(day=1)]) > 0)
    for cap, att in ((1e6, {"UB": 3}), (1e5, {"MWN": 3}), (1e4, {})):
        c, ib = installer(d, capital=cap); H.t = fermer(k); bx.agir(); q = {n: a for (n, _), (a, _) in ib.fut.items() if n != "ZT"}; assert q == att, (cap, ib.fut); n = len(ib.envoyes); bx.agir(); assert len(ib.envoyes) == n
    c, ib = installer(d); H.t = fermer(k); ib.interdits["UB"] = "No trading permission"; lanceur.ALERTES.lignes.clear(); bx.agir(); assert len(lanceur.ALERTES.lignes) == 1 and lu("ZT") == 15; print("ok petit compte en MWN, refus signalé, un seul ordre par passage")
    vrai = bx.clotures; bx.clotures = lambda dc: prix(.0001).iloc[-100:]; c, ib = installer(d); H.t = fermer(k); ib.fut = {("ZT", ibkr.echeance("ZT", k)): [-15, 101.5]}; c.journal = None; ib.fut, garde = {}, ib.fut; c.get_account(); ib.fut = garde; bx.agir(); assert lu("ZT") == -15 and lu("UB") == 3; bx.clotures = vrai; print("ok prix illisibles : le 2 ans ne change pas")
    ti.shutil.rmtree(ti.DOSSIER, ignore_errors=True)
