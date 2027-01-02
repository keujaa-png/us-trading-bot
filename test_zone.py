"""Tests hors ligne : faux compte et fausses données Alpaca. `python test_zone.py [barres.pkl]`"""
import os
import sys
import types
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

os.environ.update(ALPACA_API_KEY="x", ALPACA_SECRET_KEY="y", PAPER_TRADING="true")
os.environ.pop("GH_TOKEN", None)          # les tests ne doivent jamais toucher aux données de la vraie app
import bot_zone as bz
import lanceur
import zone_strategy as zs
from alpaca.common.exceptions import APIError
from alpaca.data.enums import DataFeed
from alpaca.trading.enums import OrderSide, OrderStatus

NY = bz.NY
FINI = types.SimpleNamespace(stdout="", stderr="", returncode=0)      # faux passage de bot_base.py, sans erreur


def barres_simulees(n=25, seed=0):
    rng = np.random.default_rng(seed)
    out, p, j = [], 500.0, date(2026, 3, 2)
    while n:
        if j.weekday() < 5:
            derive = rng.normal(0, 0.012)
            r = rng.normal(derive / 390, 0.0006, 390)
            c = p * np.cumprod(1 + r); o = np.r_[p, c[:-1]]
            h, l = np.maximum(o, c) * 1.0002, np.minimum(o, c) * 0.9998
            t = pd.date_range(datetime(j.year, j.month, j.day, 9, 30, tzinfo=NY), periods=390, freq="min")
            out.append(pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=rng.integers(1000, 9000, 390)), index=t))
            p = c[-1] * (1 + rng.normal(0, 0.004)); n -= 1
        j += timedelta(days=1)
    return pd.concat(out)


class Horloge:
    t = None


def prix(t, qqq):
    """Faux prix : TQQQ monte avec QQQ, SQQQ baisse."""
    return {"QQQ": qqq, "TQQQ": qqq / 8, "SQQQ": 20000 / qqq}[t]


class FauxDC:
    def __init__(self, d):
        self.d = d.tz_convert("UTC")

    def get_stock_bars(self, r):
        deb, fin = (x if x.tzinfo else x.replace(tzinfo=timezone.utc) for x in (r.start, r.end))
        now = Horloge.t
        if r.feed == DataFeed.SIP:
            assert fin <= now - timedelta(minutes=15), "données SIP trop récentes : refusées par l'offre gratuite"
        x = self.d[(self.d.index >= deb) & (self.d.index <= fin) & (self.d.index + timedelta(minutes=1) <= now)].copy()
        if r.feed == DataFeed.IEX:
            x["volume"] = (x.volume * 0.03).round()
        x.index = pd.MultiIndex.from_product([["QQQ"], x.index])
        return types.SimpleNamespace(df=x)

    def get_stock_latest_trade(self, r):
        x = self.d[self.d.index + timedelta(minutes=1) <= Horloge.t].iloc[-1]
        return {t: types.SimpleNamespace(price=prix(t, x.close), timestamp=Horloge.t - timedelta(seconds=2)) for t in bz.TITRES}


class FauxTC:
    """Compte qui refuse ce qu'Alpaca refuserait : marge de 75 % sur TQQQ et SQQQ, pas de découvert, un seul sens à la fois."""
    marge = "75"

    def __init__(self, dc):
        self.dc, self.pos, self.ordres, self.ids, self.refus = dc, {}, [], set(), 0

    @property
    def q(self): return self.pos.get("QQQ", 0) + self.pos.get("TQQQ", 0) - self.pos.get("SQQQ", 0)      # > 0 : pari sur la hausse
    @q.setter
    def q(self, v): self.pos = {"QQQ": v} if v else {}
    def bouger(self, t, n): self.pos = {k: v for k, v in {**self.pos, t: self.pos.get(t, 0) + n}.items() if v}
    def get_asset(self, t): return types.SimpleNamespace(tradable=True, margin_requirement_long=self.marge, maintenance_margin_requirement=75.0)

    def get_clock(self): return types.SimpleNamespace(is_open=True)
    def get_account(self): return types.SimpleNamespace(equity="100000", buying_power=str(getattr(self, "pouvoir", 100000)))
    def get_all_positions(self): return [types.SimpleNamespace(symbol=t, qty=str(n)) for t, n in self.pos.items()]

    def submit_order(self, r):
        if r.client_order_id in self.ids:
            raise APIError('{"code":40010001,"message":"client_order_id must be unique"}')
        s = 1 if r.side == OrderSide.BUY else -1
        px = self.dc.get_stock_latest_trade(None)[r.symbol].price
        if s > 0 and r.symbol != "QQQ":
            assert not self.pos, "ne doit jamais renforcer ni mélanger des positions"
            if r.qty * px * 1.5 > getattr(self, "vrai_pouvoir", getattr(self, "pouvoir", 100000)):
                self.refus += 1; raise APIError('{"code":40310000,"message":"insufficient buying power"}')
        assert r.symbol in self.pos or s > 0 and r.symbol != "QQQ", "QQQ ne s'achète plus et rien ne se vend à découvert"
        self.ids.add(r.client_order_id); avant = self.pos.get(r.symbol, 0); self.bouger(r.symbol, int(s * r.qty))
        assert self.pos.get(r.symbol, 0) * avant >= 0, "vend plus que la position"
        o = types.SimpleNamespace(id=len(self.ordres), status=OrderStatus.FILLED, filled_avg_price=str(px), filled_qty=str(r.qty), side=r.side,
                                  client_order_id=r.client_order_id, filled_at=Horloge.t.astimezone(timezone.utc), submitted_at=Horloge.t, symbol=r.symbol)
        self.ordres.append(o)
        return o

    def get_order_by_id(self, i): return self.ordres[i]
    def get_orders(self, r): return list(reversed(self.ordres))
    def get_calendar(self, r):
        jours = [r.start + timedelta(days=i) for i in range((r.end - r.start).days + 1)]
        return [types.SimpleNamespace(date=j, open=datetime(j.year, j.month, j.day, 9, 30),
                                      close=datetime(j.year, j.month, j.day, 13 if j == getattr(self, "demi", None) else 16, 0))
                for j in jours if j.weekday() < 5]


class FauxDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return Horloge.t.astimezone(tz) if tz else Horloge.t


def installer(d):
    dc = FauxDC(d); tc = FauxTC(dc)
    bz.clients = lambda: (tc, dc)
    bz.datetime = FauxDatetime
    bz.time = types.SimpleNamespace(time=lambda: Horloge.t.timestamp(), sleep=lambda s: None)
    lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: (tc.__dict__.setdefault("base", []).append(Horloge.t), FINI)[1])
    return tc


def journee(j, depart=(8, 0), maxi=600):
    Horloge.t = datetime(j.year, j.month, j.day, *depart, tzinfo=NY)
    def dormir(s): Horloge.t += timedelta(seconds=s)
    lanceur.principal(maxi, maintenant=lambda: Horloge.t, dormir=dormir)


def reference(d):
    """Le backtest, écrit séparément, sur les mêmes barres : {(jour, minute): position voulue}."""
    jours = [(j, g) for j, g in d.groupby(d.index.date)]
    C = np.array([g.close.to_numpy() for _, g in jours]); O = np.array([g.open.iloc[0] for _, g in jours])
    V = np.array([(((g.high + g.low + g.close) / 3 * g.volume).cumsum() / g.volume.cumsum()).to_numpy() for _, g in jours])
    mv = np.abs(C / O[:, None] - 1); pos = {}
    for k in range(14, len(jours)):
        s = mv[k - 14:k].mean(0); p = 0
        for m in range(30, 390, 30):
            q = m - 1; px = C[k, q]; pc = C[k - 1, -1]
            U = max(max(O[k], pc) * (1 + s[q]), V[k, q]); L = min(min(O[k], pc) * (1 - s[q]), V[k, q])
            if p > 0 and px < V[k, q] or p < 0 and px > V[k, q]: p = 0
            if p == 0: p = 1 if px > U else -1 if px < L else 0
            pos[(jours[k][0], m)] = p
    return pos


def test_equivalence(d, nom):
    tc = installer(d); ref = reference(d); vu = {}
    orig = bz.controle
    def espion(prevu):
        orig(prevu); vu[(prevu.date(), prevu.hour * 60 + prevu.minute - 570)] = int(np.sign(tc.q))
    bz.controle = espion
    for j in sorted({k[0] for k in ref}):
        journee(j)
        assert tc.q == 0, "doit finir à plat"
    bz.controle = orig
    egal = np.mean([vu[k] == ref[k] for k in ref])
    print(f"{nom} : {len(ref)} contrôles, identiques au backtest {egal:.2%}, {len(tc.ordres)} ordres, trades dans les deux sens {({np.sign(v) for v in ref.values()})}")
    assert egal > 0.985          # le VWAP en direct est approché (volume IEX) : de rares écarts sont normaux
    return tc


if __name__ == "__main__":
    lanceur.TRESOR_ACTIF = False      # testé à part : test_tresor.py
    import logging
    logging.disable(logging.CRITICAL)
    assert lanceur.ZONE_ACTIVE is True and (bz.HAUSSE, bz.BAISSE, bz.EXPO_ZONE, bz.EXPO_MAX) == ("TQQQ", "SQQQ", 2.0, 2.0), "réglage choisi par Jack le 30 déc. 2026"
    lanceur.SOIR_ACTIF = lanceur.PROTECTION_ACTIVE = False      # tests à part : test_soir.py, test_protection.py
    lanceur.ZONE_ACTIVE = False     # d'abord le mode « zone coupée »
    d = barres_simulees(); j0 = sorted(set(d.index.date))[-1]
    for h in ((4, 1), (9, 34), (15, 5), (15, 45)):      # zone coupée : Dual Momentum une seule fois à 15h50, rien d'autre
        tc = installer(d); os.environ["GITHUB_OUTPUT"] = "/tmp/sortie"; n = 0; Horloge.t = datetime(j0.year, j0.month, j0.day, *h, tzinfo=NY)
        while n < 10:
            open("/tmp/sortie", "w").close(); n += 1
            journee(j0, (Horloge.t.hour, Horloge.t.minute), 330)
            if "suite=oui" not in open("/tmp/sortie").read():
                break
            Horloge.t += timedelta(seconds=40)
        assert n <= 3 and not tc.ordres and [(t.hour, t.minute) for t in tc.base] == [(15, 50)], (h, n)
    del os.environ["GITHUB_OUTPUT"]
    print("ok zone coupée : seul Dual Momentum tourne, à 15h50")
    lanceur.ZONE_ACTIVE = True
    d = barres_simulees()
    tc = test_equivalence(d, "données simulées")
    print(bz.rapport())
    # sortie au VWAP seul : un retour dans la zone ne fait plus sortir ; un passage de l'autre côté de tout retourne la position
    assert [zs.decider(*x) for x in ((1, 101, 102, 98, 100), (1, 99.9, 102, 98, 100), (-1, 99, 102, 98, 100), (-1, 100.1, 102, 98, 100), (0, 101, 102, 98, 100), (1, 97, 102, 98, 100), (-1, 103, 102, 98, 100), (0, 101, 100.5, 98, 102))] == [1, 0, -1, 0, 0, -1, 1, 0]; print("ok sortie au VWAP seul")
    # deux passages au même moment : le second ne double pas la position
    jours = sorted(set(d.index.date)); tc = installer(d)
    ref = reference(d); (j, m) = next(k for k, v in ref.items() if v)
    h = datetime(j.year, j.month, j.day, 9, 30, tzinfo=NY) + timedelta(minutes=m); Horloge.t = h
    vraie = tc.get_all_positions; tc.get_all_positions = lambda: []      # le 2e passage ne voit pas encore la position
    bz.controle(h); q1 = tc.q; bz.controle(h); assert tc.q == q1 != 0 and len(tc.ordres) == 1; print("ok double passage bloqué")
    # taille : le maximum permis avec 75 % de marge (1x, 1,4x, 1,9x), jamais plus de 2x le capital, et rien si le compte est déjà trop investi
    px = float(tc.ordres[0].filled_avg_price)
    vrai = bz.expo_visee; bz.expo_visee = lambda p: bz.EXPO_ZONE      # marché calme
    for pouvoir, expo in ((50000, .95), (75000, 1.425), (100000, 1.9), (200000, 2.0), (0, 0)):
        tc = installer(d); tc.pouvoir = pouvoir; Horloge.t = h; bz.controle(h)
        assert abs(tc.q) == int(100000 * expo / 3 // px) and not tc.refus, (pouvoir, tc.q)
    print("ok exposition au Nasdaq : 0,95x, 1,43x, 1,9x, jamais plus de 2x, 0")
    # pouvoir d'achat réel plus bas qu'annoncé : second essai avec la moitié ; marge illisible : comptée à 100 %
    tc = installer(d); tc.vrai_pouvoir = 60000; Horloge.t = h; bz.controle(h); assert tc.refus == 1 and abs(tc.q) == int(100000 * 1.9 / 3 // px) // 2 and "moitie" in tc.ordres[0].client_order_id
    tc = installer(d); tc.vrai_pouvoir = 0; Horloge.t = h; bz.controle(h); assert tc.refus == 2 and not tc.pos
    tc = installer(d); tc.marge = "illisible"; Horloge.t = h; bz.controle(h); assert abs(tc.q) == int(47500 // px); print("ok ordre refusé : moitié, puis abandon ; marge illisible : prudence")
    bz.expo_visee = vrai
    # marché agité : 2,5 % de risque par jour, même calcul que le backtest ; données insuffisantes : 1x
    c = d.groupby(d.index.date).close.last(); r = c.pct_change(); k = list(c.index).index(j); attendu = min(2.0, .025 / r.iloc[k - 14:k].std())
    tc = installer(d); Horloge.t = h; assert abs(bz.expo_visee(bz.seances_passees(tc.dc, j)[0]) - attendu) < 1e-9
    for sigma, expo in ((.01, 2.0), (.025, 1.0), (.05, .5)):
        s = [{"cloture": 100 * (1 + sigma) if q % 2 else 100.0} for q in range(15)]; x = np.array([q["cloture"] for q in s]); assert abs(bz.expo_visee(s) - min(2, .025 / np.std(x[1:] / x[:-1] - 1, ddof=1))) < 1e-9 and abs(bz.expo_visee(s) - expo) < .08 * expo
    assert bz.expo_visee([{"cloture": 100.0}] * 15) == 1.0 and bz.expo_visee([]) == 1.0; vrai = bz.expo_visee; bz.expo_visee = lambda p: .5; tc = installer(d); Horloge.t = h; bz.controle(h); bz.expo_visee = vrai
    assert abs(tc.q) == int(50000 / 3 // px); print("ok marché agité : taille réduite, même calcul que le backtest")
    # chaque signal donne le bon ETF : hausse -> TQQQ, baisse -> SQQQ ; les deux à la fois (ne devrait jamais arriver) : tout est soldé avant de continuer
    dl = barres_simulees(80, seed=4); rl = reference(dl); quand = lambda jj, mm: datetime(jj.year, jj.month, jj.day, 9, 30, tzinfo=NY) + timedelta(minutes=mm)
    for v, titre in ((1, "TQQQ"), (-1, "SQQQ")):
        hh = quand(*next(k for k, x in rl.items() if x == v and k[1] > 30))
        tc = installer(dl); Horloge.t = hh; bz.controle(hh); assert list(tc.pos) == [titre] and bz.sens(bz.positions(tc)) == v
        tc = installer(dl); tc.pos = {"TQQQ": 30, "SQQQ": 20}; Horloge.t = hh; bz.controle(hh)
        assert list(tc.pos) == [titre] and [("melange" in o.client_order_id) for o in tc.ordres] == [True, True, False]
    print("ok TQQQ à la hausse, SQQQ à la baisse, mélange soldé")
    # dernier jour de la semaine ou du mois : QQQ soldé avant Dual Momentum ; sinon après
    vus = set(); d2 = barres_simulees(80, seed=4); ref2 = reference(d2)
    for (jj, mm), v in ref2.items():
        if mm != 360 or not v:
            continue
        tc = installer(d2); etat = []
        lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: (etat.append(tc.q), FINI)[1]); journee(jj)
        fin = jj.weekday() == 4 or (jj + timedelta(days=1)).month != jj.month; vus.add(fin)
        assert (etat[0] == 0) == fin and tc.q == 0, (jj, etat)
    assert vus == {True, False}; print("ok QQQ soldé avant le rééquilibrage de Dual Momentum")
    # position impossible à solder : Dual Momentum passe quand même, et l'exécution finit en erreur
    jj = next(k[0] for k, v in ref2.items() if k[1] == 360 and v and k[0].weekday() == 4)
    tc = installer(d2); vrai = bz.ordre; bz.ordre = lambda tc_, x, q, a, t: False if a.startswith("fin") else vrai(tc_, x, q, a, t)
    [h.setLevel(100) for h in logging.getLogger().handlers if h is not lanceur.ALERTES]; logging.disable(logging.NOTSET); journee(jj); logging.disable(logging.CRITICAL); bz.ordre = vrai
    assert len(tc.base) == 1 and any("restée ouverte" in x for x in lanceur.ALERTES.lignes); print("ok clôture ratée signalée, Dual Momentum non bloqué")
    # reliquat de la veille soldé à 10h00
    tc = installer(d); tc.q = 40; h = datetime(j.year, j.month, j.day, 10, 0, tzinfo=NY); Horloge.t = h; bz.controle(h)
    assert "reliquat" in tc.ordres[0].client_order_id and tc.ordres[0].side == OrderSide.SELL; print("ok reliquat soldé")
    # lancement tardif, demi-séance, week-end, relais
    tc = installer(d); journee(j, (12, 7)); assert tc.q == 0 and len(tc.base) == 1; print("ok lancement en cours de séance")
    tc = installer(d); tc.demi = j; journee(j); assert not tc.ordres and tc.base[0].hour == 12 and tc.base[0].minute == 50; print("ok demi-séance : Dual Momentum seul")
    tc = installer(d); journee(date(2026, 3, 7)); assert not tc.ordres and not hasattr(tc, "base"); print("ok week-end")
    tc = installer(d); os.environ["GITHUB_OUTPUT"] = "/tmp/sortie"; open("/tmp/sortie", "w").close()
    journee(j, (6, 0), 330); assert "suite=oui" in open("/tmp/sortie").read()
    journee(j, (11, 31), 330); assert open("/tmp/sortie").read().strip().endswith("suite=demain") and tc.q == 0 and len(tc.base) == 1; print("ok relais entre deux exécutions")
    for h in ((4, 1), (4, 29), (5, 0), (9, 50)):      # départ à toute heure : au plus 3 exécutions, toute la séance couverte
        tc = installer(d); n = 0; Horloge.t = datetime(j.year, j.month, j.day, *h, tzinfo=NY)
        while n < 10:
            open("/tmp/sortie", "w").close(); n += 1; avant = Horloge.t
            journee(j, (Horloge.t.hour, Horloge.t.minute), 330)
            if "suite=oui" not in open("/tmp/sortie").read():
                break
            assert Horloge.t - avant > timedelta(minutes=60), "relais immédiat"
            Horloge.t += timedelta(seconds=40)
        assert n <= 3 and len(tc.base) == 1 and tc.q == 0, (h, n)
    print("ok départ à toute heure, sans relais en boucle")
    del os.environ["GITHUB_OUTPUT"]
    if len(sys.argv) > 1:
        x = pd.read_pickle(sys.argv[1]); test_equivalence(x, "vraies barres NQ")
