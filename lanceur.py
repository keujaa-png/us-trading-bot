"""Chef d'orchestre des robots pendant la séance de New York.

Depuis le 30 déc. 2026, la zone de bruit (bot_zone.py) tourne par-dessus Dual Momentum + tendance (bot_base.py).
L'achat du soir (bot_soir.py) prend le relais entre la clôture et l'ouverture suivante.
La protection krach (bot_protection.py) achète VIXY quand le VIX dépasse le VIX3M.
ZONE_ACTIVE, SOIR_ACTIF ou PROTECTION_ACTIVE = False coupe l'un d'eux sans toucher au reste.

GitHub déclenche ses tâches planifiées avec plusieurs heures de retard. Ce script est donc lancé en avance
(n'importe quand après 4h00 à New York), puis il attend lui-même les bonnes heures :
    9h33                    : vérifie que l'achat de la veille au soir est revendu
    10h00, 10h30 ... 15h30 : contrôle de la zone de bruit (QQQ)
    10 min avant la clôture : Dual Momentum (bot_base.py)
    15h57                   : lecture du VIX pour la protection krach
    15h58                   : la zone de bruit solde sa position (dès 15h49 le dernier jour de la semaine ou du mois,
                              pour laisser tout le pouvoir d'achat au rééquilibrage de Dual Momentum)
    15h58 et 30 s           : protection krach, si l'alerte a changé
    15h59                   : achat du soir si QQQ finit près de son plus bas
Il s'arrête au bout de --max minutes et écrit suite=oui si la séance n'est pas finie.
Les jours de clôture anticipée, la zone de bruit ne trade pas ; les autres suivent l'heure de clôture.
"""
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta

from alpaca.trading.requests import GetCalendarRequest

import bot_protection
import bot_soir
import bot_zone as bz

log = logging.getLogger("Lanceur")
ZONE_ACTIVE = True                     # False pour couper la zone de bruit (QQQ)
SOIR_ACTIF = True                      # False pour couper l'achat du soir (QQQ)
PROTECTION_ACTIVE = True               # False pour couper la protection krach (VIXY)
TOLERANCE = timedelta(minutes=8)       # au-delà, un rendez-vous manqué est abandonné


def fin_de_periode(jour, seances: list) -> bool:
    """Dernière séance de la semaine ou du mois : Dual Momentum + tendance peut rééquilibrer ce jour-là."""
    suivantes = [s for s in seances if s > jour]
    return not suivantes or suivantes[0].isocalendar()[:2] != jour.isocalendar()[:2] or suivantes[0].month != jour.month


def programme(ouverture: datetime, fermeture: datetime, reequilibrage: bool = False) -> list:
    """[(heure, nom, fonction)] de la séance."""
    p = [(fermeture - timedelta(minutes=10), "base", lambda t: subprocess.run([sys.executable, "bot_base.py"], check=False))]
    if ZONE_ACTIVE and (fermeture - ouverture) >= timedelta(hours=6, minutes=30):
        for m in bz.zs.CONTROLES:
            p.append((ouverture + timedelta(minutes=m), "zone", bz.controle))
        for avant in ([11, 2] if reequilibrage else [2]):      # le second passage ne fait rien si tout est déjà soldé
            p.append((fermeture - timedelta(minutes=avant), "zone-fin", lambda t: bz.cloture()))
    if PROTECTION_ACTIVE:
        p.append((fermeture - timedelta(minutes=3), "protection-lecture", bot_protection.lire))
        p.append((fermeture - timedelta(seconds=90), "protection", bot_protection.agir))
    if SOIR_ACTIF:
        p.append((ouverture + timedelta(minutes=3), "soir-vente", bot_soir.matin))
        p.append((fermeture - timedelta(minutes=1), "soir-achat", lambda t: bot_soir.achat(fermeture)))
    return sorted(p, key=lambda x: x[0])


def suite(valeur: str):
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"suite={valeur}\n")


def principal(max_minutes: int, maintenant=lambda: datetime.now(bz.NY), dormir=time.sleep):
    tc, _ = bz.clients()
    debut = maintenant()
    calendrier = tc.get_calendar(GetCalendarRequest(start=debut.date(), end=debut.date() + timedelta(days=10)))
    jour = [c for c in calendrier if c.date == debut.date()]
    if not jour:
        log.info("Pas de séance aujourd'hui.")
        return suite("non")
    ouv, ferm = (t if t.tzinfo else t.replace(tzinfo=bz.NY) for t in (jour[0].open, jour[0].close))
    if debut < debut.replace(hour=4, minute=0, second=0, microsecond=0) or debut >= ferm:
        log.info(f"Hors séance ({debut:%H:%M} à New York).")
        return suite("non")
    limite = debut + timedelta(minutes=max_minutes)
    log.info(f"Séance du {debut:%Y-%m-%d}, clôture à {ferm:%H:%M}.")
    echec = False
    for heure, nom, action in programme(ouv, ferm, fin_de_periode(debut.date(), [c.date for c in calendrier])):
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
            echec = echec and nom != "zone-fin"
        except SystemExit:            # position QQQ non soldée : Dual Momentum doit quand même passer
            echec = True
        except Exception:
            log.exception(f"{heure:%H:%M} {nom} : erreur, on continue.")
    log.info("Séance terminée.")
    resume = "\n".join([bz.rapport()] * ZONE_ACTIVE + [bot_soir.rapport()] * SOIR_ACTIF + [bot_protection.rapport()] * PROTECTION_ACTIVE)
    log.info(resume)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("### Robots (paper)\n" + resume.replace("\n", "  \n") + "\n")
    suite("non")
    if echec:
        sys.exit("La position QQQ est restée ouverte après la clôture.")      # exécution en rouge sur GitHub


if __name__ == "__main__":
    principal(int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 330)
