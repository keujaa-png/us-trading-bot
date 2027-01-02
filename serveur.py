"""Fait tourner les robots en continu sur un serveur, sans GitHub (version IBKR, voir ibkr-serveur/LISEZMOI.md).

SURVEILLANCE_URL (adresse gratuite de healthchecks.io) reçoit un signe de vie toutes les 5 minutes, seulement si IBKR répond.
Plus de signe de vie (serveur éteint, connexion hebdomadaire non validée) ou erreur d'un robot : ce service envoie un e-mail.
Rien n'est publié, sauf pour l'app iPhone si GIST_TOKEN est rempli, et seulement pour un compte paper (suivi_ibkr.py).
"""
import logging
import os
import sys
import threading
import time
from datetime import datetime

import requests

import bot_zone as bz
import ibkr
import lanceur
import suivi_ibkr

log = logging.getLogger("Serveur")
PAS = 300               # secondes entre deux signes de vie
APP = {"ouvert": 600, "ferme": 3600, "fait": float("-inf")}        # secondes entre deux envois à l'app, Bourse ouverte ou fermée


def prevenir(fin: str, texte: str = ""):
    """Sans attendre la réponse : une alerte ne doit jamais retarder un ordre."""
    url = os.getenv("SURVEILLANCE_URL", "").strip().rstrip("/")
    if not url:
        return
    def envoyer():
        try:
            requests.post(url + fin, data=texte[:2000].encode(), timeout=15)
        except Exception as e:
            logging.getLogger("Surveillance").warning(f"Service de surveillance injoignable : {type(e).__name__}")
    threading.Thread(target=envoyer, daemon=True).start()


class ParMail(logging.Handler):
    def emit(self, r):
        prevenir("/fail", f"{r.name} : {r.getMessage()}")


def signe_de_vie() -> bool:
    """IBKR répond-il vraiment ? Un compte non autorisé arrête tout."""
    try:
        capital = float(bz.clients()[0].get_account().equity)
    except ibkr.Refus:
        raise
    except Exception as e:
        log.warning(f"IBKR ne répond pas : {type(e).__name__} {e}")
        return False
    if capital <= 0:
        return False
    prevenir("")
    return True


def mettre_app_a_jour():
    """Jamais pendant une séance sans marge devant le prochain rendez-vous : dormir() ne l'appelle que s'il reste plus de 2 minutes."""
    if not os.getenv("GIST_TOKEN", "").strip():
        return
    ici = datetime.now(bz.NY)
    seance = ici.weekday() < 5 and 9 * 60 + 25 <= ici.hour * 60 + ici.minute <= 16 * 60 + 20
    if time.time() - APP["fait"] >= APP["ouvert" if seance else "ferme"] - 30:
        APP["fait"] = time.time()
        suivi_ibkr.publier(dict(lanceur.PROCHAIN) or None)


def dormir(secondes: float):
    """Attend un rendez-vous en donnant signe de vie, sauf dans les 2 dernières minutes pour ne rien retarder."""
    fin = time.time() + secondes
    while (reste := fin - time.time()) > 0:
        if reste > 120:
            if signe_de_vie():
                mettre_app_a_jour()
            reste = fin - time.time()
        time.sleep(max(0.0, min(reste, PAS if reste > PAS + 120 else reste - 110 if reste > 120 else reste)))


def boucle():
    reprise = ""
    while True:
        while not signe_de_vie():           # au démarrage, la passerelle met une à deux minutes ; ensuite, elle attend peut-être le téléphone
            time.sleep(30)
        try:
            lanceur.principal(60 * 24 * 14, dormir=dormir, reprise=reprise)
            reprise = datetime.now(bz.NY).isoformat(timespec="seconds")
        except ibkr.Refus:
            raise
        except Exception:
            log.exception("Le lanceur s'est arrêté, nouvel essai dans une minute.")
            time.sleep(60)


if __name__ == "__main__":
    if os.getenv("COURTIER", "").strip().lower() != "ibkr":
        sys.exit("serveur.py ne sert qu'à la version IBKR (COURTIER=ibkr).")
    os.environ.pop("GH_TOKEN", None)        # l'app publique ne doit jamais recevoir les données de ce compte
    logging.getLogger().addHandler(h := ParMail(logging.ERROR))
    logging.getLogger().addHandler(suivi_ibkr.Carnet(logging.ERROR))
    log.info("Robots démarrés sur IBKR.")
    try:
        boucle()
    except ibkr.Refus as e:
        log.critical(f"{e} Robots à l'arrêt : corrige le réglage puis relance-les.")
        threading.Event().wait()            # redémarrer en boucle n'y changerait rien
