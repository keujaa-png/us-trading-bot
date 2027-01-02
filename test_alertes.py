"""Tests hors ligne des alertes et de l'enchaînement jour et nuit. `python test_alertes.py`"""
import io
import logging
import os
import sys
import types
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta

import test_zone as tz
import test_protection as tp
import test_soir as ts
import bot_zone as bz
import lanceur

NY, H = bz.NY, tz.Horloge
SORTIE = "/tmp/sortie_alertes"


class Compte(tp.Compte):
    """Ajoute le socle Dual Momentum pour le contrôle de fin de séance."""
    socle = {"BIL": 50000, "XLE": 50000}

    def get_all_positions(self):
        r = super().get_all_positions(); px = self.dc.get_stock_latest_trade(None)
        for p in r:
            if p.symbol in bz.TITRES: p.market_value = str(float(p.qty) * px[p.symbol].price)
        return r + [types.SimpleNamespace(symbol=k, qty="1", market_value=str(v)) for k, v in self.socle.items()]


def installer(d, vix=lambda j: (15.0, 18.0), socle=None):
    tp.Compte, garde = Compte, tp.Compte
    c = tp.installer(d, vix); tp.Compte = garde
    if socle is not None: c.socle = socle
    return c


def lancer(maxi=300, reprise=""):
    """Une exécution GitHub. Renvoie (suite, alertes)."""
    def dormir(s): H.t += timedelta(seconds=s)
    open(SORTIE, "w").close(); os.environ["GITHUB_OUTPUT"] = SORTIE
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        lanceur.principal(maxi, maintenant=lambda: H.t, dormir=dormir, reprise=reprise)
    r = dict(x.split("=", 1) for x in open(SORTIE).read().split()); lancer.reprise = r["reprise"]
    return r["suite"], list(lanceur.ALERTES.lignes)


if __name__ == "__main__":
    lanceur.TRESOR_ACTIF = False      # testé à part : test_tresor.py
    for h in logging.getLogger().handlers: h.setLevel(100)          # rien à l'écran, mais les alertes sont bien captées
    d = tz.barres_simulees(40, seed=8); s = ts.signaux(d); jours = sorted({k[0] for k in tz.reference(d)})
    # deux semaines d'enchaînement, week-ends compris : aucune séance ratée, aucune exécution courte, aucune alerte
    c = installer(d); j0 = jours[2]; H.t = datetime(j0.year, j0.month, j0.day, 16, 5, tzinfo=NY); fin = H.t + timedelta(days=12); n, durees, rep = 0, [], ""
    while H.t < fin:
        a = H.t; suite, al = lancer(reprise=rep); rep = lancer.reprise; n += 1; durees.append((H.t - a).total_seconds() / 60); assert suite in ("oui", "demain") and not al, (H.t, suite, al); H.t += timedelta(seconds=40)
    vus = [t.astimezone(NY).date() for t, _ in c.base]; attendus = [j for j in jours if j0 < j < fin.date()]
    assert [v for v in vus if v < fin.date()] == attendus and min(durees) > 60 and max(durees) < 340, (vus, attendus, min(durees))
    print(f"ok {n} exécutions enchaînées sur 12 jours : {len(attendus)} séances faites, durée {min(durees):.0f} à {max(durees):.0f} min, aucune alerte")
    # toutes les heures de départ possibles : la fin de séance (15h30 -> 16h01) n'est jamais coupée par un relais
    for decal in range(0, 300, 7):
        c = installer(d); jj = jours[6]; H.t = datetime(jj.year, jj.month, jj.day, 4, 0, tzinfo=NY) + timedelta(minutes=decal); rep = ""; k = 0
        while True:
            suite, al = lancer(reprise=rep); rep = lancer.reprise; k += 1; assert not al, (decal, al); H.t += timedelta(minutes=9)          # GitHub lent
            if suite == "demain": break
            assert H.t.time() < datetime(2026, 1, 1, 15, 30).time(), (decal, H.t)
        assert k <= 4 and (c.q > 0) == s[jj] and len(c.base) == 1, (decal, k)
    print("ok 43 heures de départ, relais 9 min en retard : aucun rendez-vous manqué, fin de séance d'une traite")
    j = next(j for j in jours[3:] if s[j]); ouvre = lambda h, m, x=j: datetime(x.year, x.month, x.day, h, m, tzinfo=NY)
    c = installer(d); H.t = ouvre(11, 20); _, al = lancer(); assert len(al) == 1 and "manqués" in al[0] and "10:00 zone" in al[0]; print("ok démarrage tardif :", al[0])
    c = installer(d); H.t = ouvre(8, 0); suite, al = lancer(); r = lancer.reprise; assert suite == "oui" and not al; H.t += timedelta(minutes=70); _, al = lancer(reprise=r); assert len(al) == 1 and "manqués" in al[0] and "10:00" not in al[0], al; print("ok relais en retard :", al[0])
    c = installer(d, socle={"BIL": 100000, "XLE": 100000}); H.t = ouvre(9, 20); _, al = lancer(420); assert any("200%" in x for x in al); print("ok compte trop investi :", al[-1])
    c = installer(d, socle={"BIL": 100000, "TSLA": 3000}); H.t = ouvre(9, 20); _, al = lancer(420); assert any("TSLA" in x for x in al); print("ok position inconnue :", al[-1])
    c = installer(d, vix=lambda x: None); H.t = ouvre(9, 20); _, al = lancer(420); assert any("VIX illisible" in x for x in al); print("ok VIX illisible :", al[-1])
    c = installer(d); lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(stdout="", stderr="x | WARNING | Ordre XLE non exécuté (statut new)\n", returncode=0))
    H.t = ouvre(9, 20); _, al = lancer(420); assert any("XLE non exécuté" in x for x in al); print("ok ordre de Dual Momentum :", al[-1])
    c = installer(d); lanceur.subprocess = types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(stdout="", stderr="", returncode=1))
    H.t = ouvre(9, 20); _, al = lancer(420); assert any("code 1" in x for x in al); print("ok plantage de Dual Momentum :", al[-1])
    c = installer(d); vrai = lanceur.bot_soir.ordre; lanceur.bot_soir.ordre = lambda tc, q, jour, a, attendre=True: None if a == "vente" else vrai(tc, q, jour, a, attendre)
    H.t = ouvre(9, 20); _, al = lancer(420); lanceur.bot_soir.ordre = vrai; assert any("sans revente" in x for x in al); print("ok revente du soir absente :", al[-1])
    for pos, mot in (({"SQQQ": 10}, "SQQQ anormale"), ({"TQQQ": 4000}, "TQQQ anormale")):      # après la clôture : seul un tiers de TQQQ est normal
        c = installer(d); H.t = ouvre(16, 1); c.pos = pos; lanceur.ALERTES.lignes.clear(); logging.getLogger().addHandler(lanceur.ALERTES); lanceur.controle_final(); assert any(mot in x for x in lanceur.ALERTES.lignes), lanceur.ALERTES.lignes
    print("ok position anormale après la clôture signalée")
    c = installer(d); H.t = ouvre(9, 20); suite, al = lancer(420); assert suite == "demain" and not al, al; print("ok séance normale : aucune alerte")
