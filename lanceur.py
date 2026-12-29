"""Chef d'orchestre des robots pendant la séance de New York.

Depuis le 29 déc. 2026, seul Dual Momentum + tendance (bot_base.py) tourne : la zone de bruit est coupée (ZONE_ACTIVE).

GitHub déclenche ses tâches planifiées avec plusieurs heures de retard. Ce script est donc lancé en avance
(n'importe quand après 4h00 à New York), puis il attend lui-même les bonnes heures :
    10h00, 10h30 ... 15h30 : contrôle de la zone de bruit (QQQ)
    10 min avant la clôture : Dual Momentum (bot_base.py)
    15h58                   : la zone de bruit solde sa position
Il s'arrête au bout de --max minutes et écrit suite=oui si la séance n'est pas finie.
Les jours de clôture anticipée, la zone de bruit ne trade pas.
"""
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta

from alpaca.trading.requests import GetCalendarRequest

import bot_zone as bz

log = logging.getLogger("Lanceur")
ZONE_ACTIVE = False                    # True pour remettre en route la zone de bruit (QQQ)
TOLERANCE = timedelta(minutes=8)       # au-delà, un rendez-vous manqué est abandonné


def programme(ouverture: datetime, fermeture: datetime) -> list:
    """[(heure, nom, fonction)] de la séance."""
    p = [(fermeture - timedelta(minutes=10), "base", lambda t: subprocess.run([sys.executable, "bot_base.py"], check=False))]
    if ZONE_ACTIVE and (fermeture - ouverture) >= timedelta(hours=6, minutes=30):
        for m in bz.zs.CONTROLES:
            p.append((ouverture + timedelta(minutes=m), "zone", bz.controle))
        p.append((fermeture - timedelta(minutes=2), "zone-fin", lambda t: bz.cloture()))
    return sorted(p, key=lambda x: x[0])


def suite(valeur: str):
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"suite={valeur}\n")


def principal(max_minutes: int, maintenant=lambda: datetime.now(bz.NY), dormir=time.sleep):
    tc, _ = bz.clients()
    debut = maintenant()
    jour = tc.get_calendar(GetCalendarRequest(start=debut.date(), end=debut.date()))
    jour = [c for c in jour if c.date == debut.date()]
    if not jour:
        log.info("Pas de séance aujourd'hui.")
        return suite("non")
    ouv, ferm = (t if t.tzinfo else t.replace(tzinfo=bz.NY) for t in (jour[0].open, jour[0].close))
    if debut < debut.replace(hour=4, minute=0, second=0, microsecond=0) or debut >= ferm:
        log.info(f"Hors séance ({debut:%H:%M} à New York).")
        return suite("non")
    limite = debut + timedelta(minutes=max_minutes)
    log.info(f"Séance du {debut:%Y-%m-%d}, clôture à {ferm:%H:%M}.")
    for heure, nom, action in programme(ouv, ferm):
        if maintenant() > heure + TOLERANCE:
            log.info(f"{heure:%H:%M} {nom} : dépassé, ignoré.")
            continue
        if heure > limite:
            # Attendre avant de passer le relais, sinon les exécutions s'enchaînent sans fin en quelques secondes.
            attente = (min(limite, heure - timedelta(minutes=10)) - maintenant()).total_seconds()
            if attente > 0:
                log.info(f"Rien avant {heure:%H:%M} : attente de {attente / 60:.0f} min avant le relais.")
                dormir(attente)
            log.info(f"Relais passé à l'exécution suivante avant {heure:%H:%M}.")
            return suite("oui")
        attente = (heure - maintenant()).total_seconds()
        if attente > 0:
            log.info(f"Prochain rendez-vous : {heure:%H:%M} ({nom}).")
            dormir(attente)
        try:
            action(heure)
        except Exception:
            log.exception(f"{heure:%H:%M} {nom} : erreur, on continue.")
    log.info("Séance terminée.")
    if not ZONE_ACTIVE:
        return suite("non")
    resume = bz.rapport()
    log.info(resume)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("### Zone de bruit (paper)\n" + resume.replace("\n", "  \n") + "\n")
    suite("non")


if __name__ == "__main__":
    principal(int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 330)
