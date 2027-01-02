"""Tests hors ligne de l'achat du soir et des trois robots ensemble. `python test_soir.py`"""
import logging
import os
import types
from datetime import datetime, timedelta, timezone

import numpy as np

import test_zone as tz
import bot_soir
import bot_zone as bz
import lanceur
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus

NY, H, FINI = bz.NY, tz.Horloge, tz.FINI


class Compte(tz.FauxTC):
    """Faux compte qui respecte les horaires : une vente déposée après la clôture part à l'ouverture suivante."""
    def __init__(self, dc):
        super().__init__(dc); self.file, self.bloque = [], False
        self.jours = sorted({t.astimezone(NY).date() for t in dc.d.index})

    def fermeture(self, j): return datetime(j.year, j.month, j.day, 13 if j == getattr(self, "demi", None) else 16, 0, tzinfo=NY)
    def ouvert(self):
        t = H.t.astimezone(NY); j = t.date(); return j in self.jours and datetime(j.year, j.month, j.day, 9, 30, tzinfo=NY) <= t < self.fermeture(j)
    def get_clock(self): return types.SimpleNamespace(is_open=self.ouvert())

    def avancer(self):
        """Exécute la file si le marché a rouvert."""
        if self.file and self.ouvert() and not self.bloque:
            t = H.t.astimezone(NY); j = t.date(); x = self.dc.d; ouv = tz.prix("TQQQ", x[x.index >= datetime(j.year, j.month, j.day, 9, 30, tzinfo=NY)].iloc[0].open)
            for o in self.file:
                self.bouger(o.symbol, -int(float(o.filled_qty))); o.status = OrderStatus.FILLED; o.filled_avg_price = str(ouv)
                o.filled_at = datetime(j.year, j.month, j.day, 9, 30, 1, tzinfo=NY).astimezone(timezone.utc)
            self.file = []

    def get_all_positions(self): self.avancer(); return super().get_all_positions()

    def submit_order(self, r):
        self.avancer()
        if self.ouvert():
            return super().submit_order(r)
        if r.client_order_id in self.ids:
            raise tz.APIError('{"message":"client_order_id must be unique"}')
        self.ids.add(r.client_order_id); assert r.side == OrderSide.SELL and r.symbol == "TQQQ" and r.qty <= self.pos["TQQQ"]
        o = types.SimpleNamespace(id=len(self.ordres), status=OrderStatus.ACCEPTED, filled_avg_price=None, filled_qty=str(r.qty), side=r.side,
                                  client_order_id=r.client_order_id, filled_at=None, submitted_at=H.t, symbol=r.symbol)
        self.ordres.append(o); self.file.append(o); return o

    def get_orders(self, r):
        self.avancer()
        return list(self.file) if r.status == QueryOrderStatus.OPEN else [o for o in reversed(self.ordres) if o.status == OrderStatus.FILLED]


def installer(d):
    dc = tz.FauxDC(d); tc = Compte(dc); bz.clients = lambda: (tc, dc); bz.datetime = tz.FauxDatetime
    def dormir(s): H.t += timedelta(seconds=s)
    bz.time = types.SimpleNamespace(time=lambda: H.t.timestamp(), sleep=dormir)
    lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: (tc.__dict__.setdefault("base", []).append((H.t, tc.q)), FINI)[1])
    return tc


def signaux(d, fin=390):
    """Signal calculé à part : prix de 15h59, extrêmes jusque-là."""
    out = {}
    for j, g in d.groupby(d.index.date):
        g = g.iloc[:fin - 1]; out[j] = (g.close.iloc[-1] - g.low.min()) / (g.high.max() - g.low.min()) < .2
    return out


if __name__ == "__main__":
    lanceur.TRESOR_ACTIF = False      # testé à part : test_tresor.py
    logging.disable(logging.CRITICAL)
    assert lanceur.SOIR_ACTIF and bot_soir.EXPO == 1.0
    lanceur.PROTECTION_ACTIVE = False      # tests à part : test_protection.py
    d = tz.barres_simulees(70, seed=8); ref = tz.reference(d); s = signaux(d); jours = sorted({k[0] for k in ref})
    tc = installer(d)
    for j in jours:
        tz.journee(j)
        assert (tc.q > 0) == s[j] and len(tc.file) == int(s[j]), (j, tc.q, s[j])        # le soir : en position si signal, revente déposée
    nuits = [o for o in tc.ordres if o.client_order_id.startswith("soir-") and o.client_order_id.endswith("achat")]
    ventes = [o for o in tc.ordres if o.client_order_id.startswith("soir-") and o.client_order_id.endswith("vente") and o.status == OrderStatus.FILLED]
    assert len(nuits) == sum(s[j] for j in jours) > 5 and not any("matin" in o.client_order_id or "reliquat" in o.client_order_id for o in tc.ordres)
    assert all(o.filled_at.astimezone(NY).strftime("%H:%M") == "15:59" for o in nuits) and all(o.filled_at.astimezone(NY).strftime("%H:%M") == "09:30" for o in ventes)
    px = float(nuits[0].filled_avg_price); assert int(float(nuits[0].filled_qty)) == int(100000 / 3 // px) and {o.symbol for o in nuits + ventes} == {"TQQQ"}
    fins = {j for j in jours if any(q for t, q in tc.base if t.astimezone(NY).date() == j)}
    print(f"ok {len(jours)} séances, {len(nuits)} achats du soir, tous revendus à l'ouverture ; zone et base inchangées"); print("  ", bot_soir.rapport()); print("  ", bz.rapport().replace("\n", " | "))
    # le programme de la zone n'est pas modifié par l'achat du soir
    zone = [(o.client_order_id, o.filled_qty) for o in tc.ordres if o.client_order_id.startswith("zone-")]
    lanceur.SOIR_ACTIF = False; tc = installer(d); [tz.journee(j) for j in jours]; lanceur.SOIR_ACTIF = True
    assert zone == [(o.client_order_id, o.filled_qty) for o in tc.ordres]; print(f"ok mêmes {len(zone)} ordres de la zone de bruit avec ou sans l'achat du soir")
    j = next(j for j, k in zip(jours, jours[1:]) if s[j]); suivant = jours[jours.index(j) + 1]
    # revente jamais partie : vente à 9h33 si aucun ordre en attente, aucun doublon s'il y en a un
    tc = installer(d); tz.journee(j); tc.file = []; tz.journee(suivant); assert any("matin" in o.client_order_id for o in tc.ordres); print("ok revente perdue : soldé à 9h33")
    tc = installer(d); tz.journee(j); q = tc.q; tc.bloque = True; H.t = datetime(suivant.year, suivant.month, suivant.day, 9, 33, tzinfo=NY); bot_soir.matin(); assert tc.q == q and len(tc.file) == 1; print("ok revente en attente : pas de doublon")
    # le lendemain sans lanceur : la revente part quand même
    tc = installer(d); tz.journee(j); H.t = datetime(suivant.year, suivant.month, suivant.day, 11, 0, tzinfo=NY); assert not bz.positions(tc); print("ok revente à l'ouverture même sans GitHub")
    # zone non soldée, pouvoir d'achat nul, double passage, données trouées
    tc = installer(d); tc.q = 10; f = tc.fermeture(j); H.t = f - timedelta(minutes=1); bot_soir.achat(f); assert tc.q == 10 and not tc.ordres; print("ok zone non soldée : pas d'achat")
    tc = installer(d); tc.pouvoir = 0; H.t = f - timedelta(minutes=1); bot_soir.achat(f); assert not tc.ordres; print("ok compte déjà trop investi : pas d'achat")
    tc = installer(d); H.t = f - timedelta(minutes=1); bot_soir.achat(f); q = tc.q; vrai = tc.get_all_positions; tc.get_all_positions = lambda: []; tc.bloque = True; H.t = f - timedelta(minutes=1); bot_soir.achat(f); tc.get_all_positions = vrai
    assert tc.q == q > 0 and len(tc.ordres) == 2; print("ok double passage bloqué")
    tr = d[~((d.index.date == j) & (d.index.hour.isin([11, 12])))]; tc = installer(tr); H.t = f - timedelta(minutes=1); bot_soir.achat(f); assert not tc.ordres; print("ok données trouées : pas d'achat")
    for vrai_, attendu in ((30000, 1), (0, 0)):          # pouvoir d'achat réel plus bas qu'annoncé : la moitié, sinon rien
        tc = installer(d); tc.vrai_pouvoir = vrai_; H.t = f - timedelta(minutes=1); bot_soir.achat(f)
        assert len(tc.file) == attendu and tc.refus == 2 - attendu and tc.q == (tc.q and int(float(tc.ordres[0].filled_qty))) and bool(tc.q) == bool(attendu)
    print("ok ordre du soir refusé : moitié, puis abandon")
    # demi-séance : le soir à 12h59
    sd = signaux(d, 210); jd = next(j for j in jours if sd[j]); tc = installer(d); tc.demi = jd; tz.journee(jd); a = [o for o in tc.ordres if "achat" in o.client_order_id]
    assert len(a) == 1 and a[0].client_order_id.startswith("soir") and a[0].filled_at.astimezone(NY).strftime("%H:%M") == "12:59"; print("ok demi-séance : achat à 12h59")
    # départ à toute heure, avec relais
    os.environ["GITHUB_OUTPUT"] = "/tmp/sortie_soir"
    for h in ((4, 1), (9, 20), (9, 50), (10, 29), (10, 31), (15, 40)):
        tc = installer(d); n = 0; H.t = datetime(j.year, j.month, j.day, *h, tzinfo=NY)
        while n < 10:
            open("/tmp/sortie_soir", "w").close(); n += 1; tz.journee(j, (H.t.hour, H.t.minute), 330)
            if "suite=oui" not in open("/tmp/sortie_soir").read(): break
            H.t += timedelta(seconds=40)
        assert n <= 3 and len(tc.base) == 1 and tc.q > 0 and len(tc.file) == 1, (h, n, tc.q)
    print("ok départ à toute heure : achat du soir et revente toujours faits")
