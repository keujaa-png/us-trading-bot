"""Tests hors ligne de la protection krach et des quatre robots ensemble. `python test_protection.py`"""
import logging
import types
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

import test_zone as tz
import test_soir as ts
import bot_protection as bp
import bot_zone as bz
import lanceur
from alpaca.trading.enums import OrderSide, OrderStatus

NY, H, FINI = bz.NY, tz.Horloge, tz.FINI


class Compte(ts.Compte):
    """TQQQ et SQQQ gérés par test_soir ; VIXY à part, avec son propre prix."""
    def __init__(self, dc):
        super().__init__(dc); self.v, self.pv, self.journal = 0, 25.0, []

    def get_all_positions(self):
        return super().get_all_positions() + ([types.SimpleNamespace(symbol="VIXY", qty=str(self.v), market_value=str(self.v * self.pv))] if self.v else [])

    def submit_order(self, r):
        if r.symbol != "VIXY":
            o = super().submit_order(r); self.journal.append((H.t.astimezone(NY), r.client_order_id)); return o
        if r.client_order_id in self.ids: raise tz.APIError('{"message":"client_order_id must be unique"}')
        assert self.ouvert(); self.ids.add(r.client_order_id); self.v += int(r.qty) * (1 if r.side == OrderSide.BUY else -1); assert self.v >= 0
        o = types.SimpleNamespace(id=len(self.ordres), status=OrderStatus.FILLED, filled_avg_price=str(self.pv), filled_qty=str(r.qty), side=r.side,
                                  client_order_id=r.client_order_id, filled_at=H.t, submitted_at=H.t, symbol="VIXY")
        self.ordres.append(o); self.journal.append((H.t.astimezone(NY), r.client_order_id)); return o

    def get_orders(self, r):
        x = super().get_orders(r); return [o for o in x if not r.symbols or o.symbol in r.symbols]


def installer(d, vix, baisse=lambda j: False):
    """vix : fonction(jour) -> (VIX, VIX3M), None si illisible. baisse : S&P 500 sous sa moyenne 200 j ce jour-là (True), entre ses moyennes 200 et 50 j (False), au-dessus des deux ("haut"), illisible (None)."""
    tc = ts.installer(d); c = Compte(tc.dc); bz.clients = lambda: (c, c.dc)
    vrai = c.dc.get_stock_latest_trade
    c.dc.get_stock_latest_trade = lambda r: {"VIXY": types.SimpleNamespace(price=c.pv)} if r is not None and r.symbol_or_symbols == "VIXY" else vrai(r)
    lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: (c.__dict__.setdefault("base", []).append((H.t, c.q)), FINI)[1])
    def lu(i):
        def f(nom):
            x = vix(H.t.astimezone(NY).date())
            if x is None: raise ValueError("illisible")
            return x[0 if nom == "VIX" else 1], H.t.astimezone(NY) - timedelta(minutes=c.__dict__.get("age", 15))
        return f
    def clotures(dc):
        b = baisse(H.t.astimezone(NY).date())
        if b is None: raise ValueError("illisible")
        return {"SPY": pd.Series([80.0] * 200 + [110.0] * 49 + [100.0] if b is False else [100.0] * 249 + [110.0 if b == "haut" else 90.0])}
    bp.bot_base = types.SimpleNamespace(fetch_closes=clotures); bp.SOURCES = [("test", lu(0))]; bp._lecture.clear(); t0 = [0.0]
    bp.time = types.SimpleNamespace(monotonic=lambda: H.t.timestamp())
    return c


if __name__ == "__main__":
    lanceur.TRESOR_ACTIF = False      # testé à part : test_tresor.py
    logging.disable(logging.CRITICAL)
    assert lanceur.PROTECTION_ACTIVE and (bp.PART, bp.PART_FORTE) == (0.10, 0.20)
    d = tz.barres_simulees(40, seed=8); ref = tz.reference(d); jours = sorted({k[0] for k in ref}); s = ts.signaux(d); a, b = jours[4], jours[9]
    alerte = lambda j: (30.0, 25.0) if a <= j < b else (15.0, 18.0)
    c = installer(d, alerte); etat = {}
    for j in jours:
        tz.journee(j); etat[j] = c.v; assert (c.v > 0) == (a <= j < b) and (c.q > 0) == s[j], j
    v = [x for x in c.journal if x[1].startswith("prot-")]
    assert [x[1][5:] for x in v] == [f"{a:%Y%m%d}-achat", f"{b:%Y%m%d}-vente"] and all(x[0].strftime("%H:%M:%S") == "15:58:30" for x in v) and etat[a] == 400
    print(f"ok achat le 1er jour d'alerte (400 VIXY = 10 %), gardé {jours.index(b) - jours.index(a)} séances, vendu le jour où elle s'arrête"); print("  ", bp.rapport())
    # ordre dans la même minute : zone soldée, puis protection, puis achat du soir
    j = next(j for j in jours if s[j] and ref[(j, 360)]); c = installer(d, lambda x: (30.0, 25.0) if x == j else (15.0, 18.0)); tz.journee(j)
    fin = [x[1].split("-")[0] + "-" + x[1].split("-")[-1] for x in c.journal if x[0].strftime("%H:%M") in ("15:49", "15:58", "15:59", "16:00")]
    assert fin == ["zone-fin0", "prot-achat", "soir-achat", "soir-vente"], fin; print("ok ordre de fin de séance :", " > ".join(fin))
    # les trois autres robots passent les mêmes ordres quand il n'y a pas d'alerte
    c1 = installer(d, lambda x: (15.0, 18.0)); [tz.journee(j) for j in jours]; o1 = [x[1] for x in c1.journal]
    lanceur.PROTECTION_ACTIVE = False; c2 = installer(d, lambda x: (15.0, 18.0)); [tz.journee(j) for j in jours]; lanceur.PROTECTION_ACTIVE = True
    assert o1 == [x[1] for x in c2.journal] and c1.v == 0; print(f"ok sans alerte : mêmes {len(o1)} ordres qu'avant")
    # lecture impossible ou trop vieille : rien ne change, et l'achat du soir n'est pas retardé
    for nom, vix, age in (("illisible", lambda x: None, 15), ("donnée de la veille", lambda x: (30.0, 25.0), 1000), ("valeur absurde", lambda x: (0.0, 25.0), 15)):
        for avant in (0, 400):
            c = installer(d, vix); c.age = age; c.v = avant; tz.journee(j); assert c.v == avant and c.q > 0 and [x for x in c.journal if "soir-achat" in x[1] or x[1].endswith("achat")][-1][0].strftime("%H:%M") == "15:59", (nom, avant)
    print("ok VIX illisible, vieux ou absurde : position inchangée, achat du soir à l'heure")
    # VIXY s'envole : ramené à 10 % ; petit écart : rien ; double passage : bloqué ; plus de pouvoir d'achat : rien
    def direct(qte, prix, vix=(30.0, 25.0), pouvoir=100000, fois=1, baisse=False):
        c = installer(d, lambda x: vix, lambda x: baisse); c.v, c.pv, c.pouvoir = qte, prix, pouvoir; f = c.fermeture(j)
        H.t = f - timedelta(minutes=3); bp.lire()
        for _ in range(fois): H.t = f - timedelta(seconds=90); bp.agir()
        return c
    assert direct(400, 50.0).v == 200 and direct(400, 29.0).v == 400 and direct(400, 15.0).v == 666; print("ok réajustement à 10 % au-delà de 2 points d'écart")
    c = installer(d, lambda x: (30.0, 25.0)); f = c.fermeture(j); H.t = f - timedelta(minutes=3); bp.lire(); vrai = bp.position; bp.position = lambda tc: 0
    for _ in range(2): H.t = f - timedelta(seconds=90); bp.agir()
    bp.position = vrai; assert c.v == 400; print("ok double passage bloqué")
    assert direct(0, 25.0, pouvoir=0).v == 0 and direct(0, 25.0, pouvoir=10000).v == 190 and direct(400, 25.0, vix=(20.0, 20.0)).v == 0; print("ok pouvoir d'achat limité, fin d'alerte à égalité")
    # alerte forte : 20 % ; elle faiblit : retour à 10 % ; S&P illisible : on garde entre 10 et 20 %
    assert direct(0, 25.0, baisse=True).v == 800 and direct(400, 25.0, baisse=True).v == 800 and direct(800, 25.0).v == 400 and direct(800, 26.0, baisse=True).v == 800
    assert direct(0, 25.0, vix=(15.0, 18.0), baisse=True).v == 0 and direct(800, 25.0, vix=(15.0, 18.0), baisse=True).v == 0; print("ok alerte forte à 20 %, retour à 10 %, et rien sans alerte VIX")
    assert [direct(q, 25.0, baisse=None).v for q in (0, 200, 400, 600, 800, 1200)] == [0, 200, 400, 600, 800, 800]; print("ok S&P 500 illisible : position inchangée, 20 % au plus")
    # filtre : S&P au-dessus de sa moyenne 50 jours, fausse alerte : pas d'achat, et une position en cours est vendue
    assert [direct(q, 25.0, baisse="haut").v for q in (0, 400, 800)] == [0, 0, 0]; e = jours[6]; c = installer(d, alerte, lambda x: False if x < e else "haut"); vu = {}
    for x in jours: tz.journee(x); vu[x] = c.v
    assert all(vu[x] == (400 if a <= x < min(b, e) else 0) for x in jours), vu; rng = np.random.default_rng(0)
    for _ in range(300):        # même décision que le backtest, écrit séparément
        q = pd.Series(100 * np.cumprod(1 + rng.normal(0, .01, 260))); x = q.iloc[-1]; assert bp.part_selon(q) == (0 if not x < q.rolling(50).mean().iloc[-1] else .2 if x < q.rolling(200).mean().iloc[-1] else .1)
    print("ok S&P 500 au-dessus de sa moyenne 50 jours : pas de protection")
    e = jours[6]; c = installer(d, alerte, lambda x: x >= e); vu = {}
    for x in jours: tz.journee(x); vu[x] = c.v
    assert all(vu[x] == (0 if not a <= x < b else 800 if x >= e else 400) for x in jours), vu; print("ok épisode complet : 10 %, puis 20 % quand le S&P passe sous sa moyenne, puis tout vendu")
    # le code de lecture du S&P suit la même règle que Dual Momentum
    for dernier in (90.0, 110.0):
        s200 = pd.DataFrame({**{k: [100.0] * 259 + [dernier] for k in ("SPY", "QQQ", "IEF", "SHY")}, "HYG": np.arange(260.0), "VWO": np.arange(260.0)}, index=pd.bdate_range("2026-01-02", periods=260)); bp.bot_base = types.SimpleNamespace(fetch_closes=lambda dc: s200)
        assert (bp.part_voulue() == 0.20) == ("SSO" not in bp.bs.trend_weights(s200, s200.index[-1]))
    print("ok même tendance de fond que Dual Momentum")
