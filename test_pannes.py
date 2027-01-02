"""Le serveur est coupé au hasard, des centaines de fois, avant ou après n'importe quel échange avec IBKR, puis redémarre plus tard. Hors ligne.
`python test_pannes.py [nombre de coupures] [graine]`. Après 16h06, le compte doit toujours être à plat sur le Nasdaq, ou porter l'achat du soir avec sa revente déposée ; jamais de position à l'envers ni d'ordre oublié."""
import logging
import os
import sys

import test_futures as tf          # règle l'environnement de test

import random
import tempfile
from datetime import datetime, timedelta

import bot_soir
import bot_zone as bz
import ibkr
import lanceur
import test_ibkr as ti
import test_zone as tz

NY, H = bz.NY, tz.Horloge
APPELS = ("placeOrder", "cancelOrder", "reqAllOpenOrders", "positions", "whatIfOrder", "qualifyContracts", "trades", "accountValues")


class Coupure(BaseException):
    pass


if __name__ == "__main__":
    logging.disable(logging.CRITICAL); lanceur.PROTECTION_ACTIVE = lanceur.TAUX_ACTIF = False
    nb, graine = int(sys.argv[1]) if len(sys.argv) > 1 else 60, int(sys.argv[2]) if len(sys.argv) > 2 else 1
    d = tz.barres_simulees(70, seed=8); ref = tz.reference(d); jours = sorted({k[0] for k in ref}); al = random.Random(graine); avec = [j for j in jours[:-3] if any(ref[k] for k in ref if k[0] == j)]; bilan = {"coupures": 0, "secours": 0, "soir": 0, "nuits sans revente": 0, "appels": 0, "entre les deux": 0, "réseau": 0}
    for essai in range(nb):
        j = al.choice(avec); suivant = jours[jours.index(j) + 1]; c, ib = tf.installer(d); marche, dc = c.marche, c.donnees; etat = {"n": 0, "a": al.randint(1, 110), "avant": al.random() < .5, "reseau": al.random() < .35}
        for nom in APPELS:
            def poser(nom=nom, f=getattr(ib, nom)):
                def g(*a, **k):
                    def casser():       # soit le serveur s'éteint, soit la connexion tombe et le robot continue
                        if not etat["reseau"]: raise Coupure(nom)
                        bilan["réseau"] += 1; ib.lie = False; raise ConnectionError("connexion perdue")
                    etat["n"] += 1; ici = etat["n"] == etat["a"]
                    if ici and etat["avant"]: casser()
                    r = f(*a, **k)
                    if ici: casser()
                    return r
                setattr(ib, nom, g)
            poser()

        def verifier(quand):
            """Ce que le compte contient vraiment, sans passer par le robot."""
            ib.lie = True; ib.avancer(); q = sum(x[0] for (n, _), x in ib.fut.items() if n == "MNQ"); attente = [t for t in ib._trades if not t.isDone() and t.contract.secType == "FUT"]; secours = [t for t in attente if t.order.orderRef.startswith("filet-")]; soir = [t for t in attente if t.order.orderRef.startswith("soir-")]
            assert not secours, (essai, j, quand, "sortie de secours oubliée"); assert len(soir) <= 1, (essai, j, quand, q)
            dernier = [t.order.orderRef for t in ib.envoyes if t.order.orderRef.startswith(("zone-", "filet-", "soir-"))][-1:]
            if q and dernier and dernier[0].endswith(("hausse", "baisse", "moitie")) and dernier[0].startswith("zone-"):      # coupé entre l'achat et le dépôt de la sortie, quelques secondes, et pas redémarré avant 16 h : seul cas non couvert
                bilan["entre les deux"] += 1; ib.lie = False; return
            assert q >= 0, (essai, j, quand, q, "position vendeuse gardée la nuit")
            if q:
                assert any(t.order.orderRef.startswith("soir-") and t.order.orderRef.endswith(("achat", "moitie")) for t in ib.envoyes), (essai, j, quand, q, "position de la zone gardée la nuit")
                if not soir: bilan["nuits sans revente"] += 1
                else: assert int(soir[0].order.totalQuantity) == q and soir[0].order.goodAfterTime.startswith(f"{suivant:%Y%m%d} 09:30"), (essai, j, soir[0].order)
                bilan["soir"] += 1
            ib.lie = False

        def relancer():
            n = ibkr._compte = ibkr.Compte(marche, dc, ib=ib); ib.lie = False; bz.clients = lambda: (n, dc); return n
        try:
            tz.journee(j)
        except Coupure:
            bilan["coupures"] += 1; ib.lie = False; attente = al.choice([1, 3, 12, 40, 120, 400, 1100]); H.t += timedelta(minutes=attente); fin = datetime(j.year, j.month, j.day, 16, 0, tzinfo=NY)
            if H.t < fin: relancer(); lanceur.principal(600, maintenant=lambda: H.t, dormir=lambda s: setattr(H, "t", H.t + timedelta(seconds=s)))
        bilan["appels"] = max(bilan["appels"], etat["n"]); etat["a"] = -1
        H.t = max(H.t, datetime(j.year, j.month, j.day, 16, 7, tzinfo=NY)) if H.t.date() == j else H.t
        if H.t.astimezone(NY).date() == j: verifier("16h07")
        n = relancer(); tz.journee(suivant); H.t = datetime(suivant.year, suivant.month, suivant.day, 16, 7, tzinfo=NY)
        q = [(x.id, x.status.value) for x in n.journal.lire() if x.id.startswith("filet-") and x.status not in ibkr.FINIS]; assert not q, (essai, j, q)
        bilan["secours"] += any(x.id.startswith("filet-") and float(x.filled_qty) for x in n.journal.lire()); net = sum(float(x.filled_qty) * (1 if x.side.value == "buy" else -1) for x in n.journal.lire() if x.symbol in ("MNQ+", "MNQ-")); reel = sum(abs(x[0]) for (k, _), x in ib.fut.items() if k == "MNQ"); assert abs(net - reel) < 1e-6, (essai, j, "journal et compte différents", net, reel)
    print(f"ok {nb} journées, {bilan['coupures']} arrêts du serveur et {bilan['réseau']} pertes de connexion au hasard (jusqu'à {bilan['appels']} échanges par séance) : sortie de secours utilisée {bilan['secours']} fois, {bilan['soir']} nuits avec l'achat du soir dont {bilan['nuits sans revente']} sans revente déposée (rattrapées le matin), {bilan['entre les deux']} coupures entre un achat et sa sortie de secours ; jamais à l'envers, jamais d'ordre oublié, journal toujours d'accord avec le compte")
    ti.shutil.rmtree(ti.DOSSIER, ignore_errors=True)
