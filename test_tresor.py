"""Tests hors ligne du Trésor de fin de mois et des cinq robots ensemble. `python test_tresor.py`"""
import logging
import types
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

import test_zone as tz
import test_soir as ts
import test_protection as tp
import test_alertes as ta
import bot_protection as bp
import bot_tresor as bt
import bot_zone as bz
import lanceur
import suivi
from alpaca.trading.enums import OrderSide, OrderStatus

NY, H = bz.NY, tz.Horloge


class Compte(ta.Compte):
    """Ajoute TMF, avec son propre prix, au faux compte des autres tests."""
    def __init__(self, dc):
        super().__init__(dc); self.t, self.pt, self.refuse = 0, 40.0, False

    def get_all_positions(self):
        return super().get_all_positions() + ([types.SimpleNamespace(symbol="TMF", qty=str(self.t), market_value=str(self.t * self.pt))] if self.t else [])

    def submit_order(self, r):
        if r.symbol != "TMF": return super().submit_order(r)
        if r.client_order_id in self.ids: raise tz.APIError('{"message":"client_order_id must be unique"}')
        if self.refuse: raise tz.APIError('{"message":"insufficient buying power"}')
        assert self.ouvert(); self.ids.add(r.client_order_id); self.t += int(r.qty) * (1 if r.side == OrderSide.BUY else -1); assert self.t >= 0, "vente à découvert"
        o = types.SimpleNamespace(id=len(self.ordres), status=OrderStatus.FILLED, filled_avg_price=str(self.pt), filled_qty=str(r.qty), side=r.side,
                                  client_order_id=r.client_order_id, filled_at=H.t, submitted_at=H.t, symbol="TMF")
        self.ordres.append(o); self.journal.append((H.t.astimezone(NY), r.client_order_id)); return o


def installer(d, vix=lambda j: (15.0, 18.0)):
    garde, tp.Compte = tp.Compte, Compte; c = tp.installer(d, vix); tp.Compte = garde; vrai = c.dc.get_stock_latest_trade
    c.dc.get_stock_latest_trade = lambda r: {"TMF": types.SimpleNamespace(price=c.pt)} if r is not None and r.symbol_or_symbols == "TMF" else vrai(r)
    return c


if __name__ == "__main__":
    for h in logging.getLogger().handlers: h.setLevel(100)
    logging.getLogger().addHandler(lanceur.ALERTES)
    assert lanceur.TRESOR_ACTIF and (bt.SEANCES, bt.EXPO) == (5, 0.5)
    # calendrier : même décision que l'étude, écrite séparément, sur les vrais jours de Bourse de 2027 (fériés compris)
    fer = {date(2027, *x) for x in ((1, 1), (1, 18), (2, 15), (3, 26), (5, 31), (6, 18), (7, 5), (9, 6), (11, 25), (12, 24))}
    cal = [x.date() for x in pd.bdate_range("2027-01-01", "2028-02-29") if x.date() not in fer]; serie = pd.Series(1, pd.DatetimeIndex(cal)); mois = serie.index.to_period("M")
    reste = serie[::-1].groupby(mois[::-1]).cumsum()[::-1]; detenu = (reste <= 5)                 # jours où TMF est détenu pendant la séance
    for k, j in enumerate(cal[:-45]):
        s = [x for x in cal[k:] if x <= j + timedelta(days=62)]; assert bt.voulu(j, s) == bool(detenu.iloc[k + 1]), j
        a, v = bt.dates(j, s); m = [x for x in cal if (x.year, x.month) == (j.year, j.month)]; assert v == m[-1] and a == (m[-6] if j <= m[-6] else None), (j, a, v)
    print("ok calendrier 2027 :", ", ".join(f"{m[-6]:%d/%m}-{m[-1]:%d/%m}" for m in ([x for x in cal if (x.year, x.month) == (2027, n)] for n in range(1, 13))))
    assert bt.dates(date(2027, 1, 2), [x for x in cal if date(2027, 1, 2) <= x <= date(2027, 3, 5)]) == (date(2027, 1, 22), date(2027, 1, 29)); print("ok premier achat le 22/01/2027, vente le 29/01")
    # deux mois de séances avec les cinq robots : achat et vente aux bonnes clôtures, à 15:58:45, aucune alerte, mêmes ordres pour les autres
    d = tz.barres_simulees(40, seed=8); ref = tz.reference(d); jours = sorted({k[0] for k in ref}); sig = ts.signaux(d); c = installer(d); etat = {}
    lanceur.ALERTES.lignes.clear(); alertes = []
    for j in jours: tz.journee(j); etat[j] = c.t; alertes += lanceur.ALERTES.lignes
    w = [x.date() for x in pd.bdate_range("2026-03-01", "2026-05-31")]; fin = lambda j: sum(1 for x in w if x > j and x.month == j.month)
    assert all((etat[j] > 0) == (1 <= fin(j) <= 5) for j in jours) and not alertes, (etat, alertes)
    v = [x for x in c.journal if x[1].startswith("tres-")]; assert all(x[0].strftime("%H:%M:%S") == "15:58:45" for x in v) and [x[1].split("-")[2] for x in v][:2] == ["achat", "vente"], v
    assert max(etat.values()) == int(100000 * .5 / 3 // 40); print("ok cinq robots ensemble :", ", ".join(x[1] for x in v), "| aucune alerte"); print("  ", bt.rapport())
    autres = [x[1] for x in c.journal if not x[1].startswith("tres-")]; lanceur.TRESOR_ACTIF = False; c2 = installer(d); [tz.journee(j) for j in jours]; lanceur.TRESOR_ACTIF = True
    assert autres == [x[1] for x in c2.journal] and c2.t == 0; print(f"ok les autres robots passent les mêmes {len(autres)} ordres")
    # ordre de fin de séance un jour d'alerte VIX et d'achat du soir
    j = next(j for j in jours if sig[j] and ref[(j, 360)]); c = installer(d, lambda x: (30.0, 25.0) if x == j else (15.0, 18.0)); vrai = bt.voulu; bt.voulu = lambda *a: True; tz.journee(j); bt.voulu = vrai
    o = [x[1].split("-")[0] + "-" + x[1].split("-")[-1] for x in c.journal if x[0].strftime("%H:%M") in ("15:49", "15:58", "15:59", "16:00")]; assert o == ["zone-fin0", "prot-achat", "tres-achat", "soir-achat", "soir-vente"], o; print("ok ordre de fin de séance :", " > ".join(o))
    # rattrapage, double passage, refus, calendrier en panne
    def direct(j, avant=0, fois=1, pouvoir=100000, refuse=False, cal=True, demi=False):
        c = installer(d); c.t, c.pouvoir, c.refuse = avant, pouvoir, refuse; lanceur.ALERTES.lignes.clear()
        if demi: c.demi = j
        if not cal: c.get_calendar = lambda r: []
        H.t = c.fermeture(j) - timedelta(seconds=75); pos = bt.position
        if fois > 1: bt.position = lambda tc: avant
        for _ in range(fois): bt.agir()
        bt.position = pos; return c.t, len(lanceur.ALERTES.lignes)
    J = {n: next(x for x in jours if x.month == 3 and fin(x) == n) for n in range(0, 7)}
    assert [direct(J[n])[0] > 0 for n in range(7)] == [False, True, True, True, True, True, False] and [direct(J[n], 416)[0] for n in range(7)] == [0, 416, 416, 416, 416, 416, 0]; print("ok achat rattrapé s'il a été manqué, vente aussi, aucune position hors période")
    assert direct(J[5], fois=3) == (416, 0) and direct(J[0], 416, fois=3) == (0, 0); print("ok double passage bloqué")
    assert direct(J[5], pouvoir=0) == (0, 1) and direct(J[5], refuse=True) == (0, 1) and direct(J[0], 416, cal=False) == (416, 1) and 0 < direct(J[5], pouvoir=20000)[0] < 416 and direct(J[5], demi=True)[0] == 416; print("ok pouvoir d'achat, refus et calendrier en panne signalés ; demi-séance faite")
    tc = installer(d); assert bt.anomalie(tc, J[3], 0.0) and bt.anomalie(tc, J[0], .1667) and bt.anomalie(tc, J[6], .1667) and bt.anomalie(tc, J[3], .4) and not bt.anomalie(tc, J[3], .1667) and not bt.anomalie(tc, J[0], 0.0); print("ok position absente, en trop ou trop grosse signalée le soir")
    # app : trades rangés à part
    X = lambda sens, q, p, cid, h: types.SimpleNamespace(symbol="TMF", side=OrderSide.BUY if sens > 0 else OrderSide.SELL, filled_qty=str(q), filled_avg_price=str(p), filled_at=datetime(2027, 1, h, 21, tzinfo=NY), submitted_at=datetime(2027, 1, h, 21, tzinfo=NY), client_order_id=cid, status=OrderStatus.FILLED)
    r = suivi.resultats([X(1, 100, 40, "tres-20270122-achat", 22), X(-1, 100, 42, "tres-20270129-vente", 29)], []); assert [x["gain"] for x in r["tresor"]["trades"]] == [200] and suivi.strategie(X(1, 1, 1, "tres-x", 22)) == "tresor"; print("ok gains rangés dans l'app")
