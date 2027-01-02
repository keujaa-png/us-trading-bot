"""Chef d'orchestre des robots pendant la séance de New York.

Depuis le 30 déc. 2026, la zone de bruit (bot_zone.py) tourne par-dessus Dual Momentum + tendance (bot_base.py).
L'achat du soir (bot_soir.py) prend le relais entre la clôture et l'ouverture suivante.
La protection krach (bot_protection.py) achète VIXY quand le VIX dépasse le VIX3M et que le S&P 500 est sous sa moyenne 50 jours (davantage s'il est en baisse de fond).
Le Trésor de fin de mois (bot_tresor.py) détient TMF pendant les 5 dernières séances de chaque mois.
ZONE_ACTIVE, SOIR_ACTIF, PROTECTION_ACTIVE ou TRESOR_ACTIF = False coupe l'un d'eux sans toucher au reste.

GitHub déclenche ses tâches planifiées avec plusieurs heures de retard, parfois pas du tout. Ce script ne compte donc pas dessus :
il attend lui-même la prochaine séance, et chaque exécution lance la suivante, jour et nuit. La planification ne sert qu'à relancer
la chaîne si elle casse. Rendez-vous d'une séance (heure de New York) :
    9h33                    : vérifie que l'achat de la veille au soir est revendu
    10h00, 10h30 ... 15h30 : contrôle de la zone de bruit (signal QQQ, ordres TQQQ ou SQQQ)
    10 min avant la clôture : Dual Momentum (bot_base.py)
    15h57                   : lecture du VIX pour la protection krach
    15h58                   : la zone de bruit solde sa position (dès 15h49 le dernier jour de la semaine ou du mois,
                              pour laisser tout le pouvoir d'achat au rééquilibrage de Dual Momentum)
    15h58 et 30 s           : protection krach, si l'alerte a changé
    15h58 et 45 s           : Trésor de fin de mois, achat ou vente selon le calendrier
    15h59                   : achat du soir (TQQQ) si QQQ finit près de son plus bas
Il s'arrête au bout de --max minutes et écrit suite=oui (séance à continuer ou à attendre) ou suite=demain (séance finie).
Toute erreur, tout rendez-vous manqué et toute position anormale en fin de séance va dans alertes.md, que robots.yml publie en « issue ».
Les jours de clôture anticipée, la zone de bruit ne trade pas ; les autres suivent l'heure de clôture.
"""
import logging
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta

from alpaca.trading.enums import QueryOrderStatus
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest

import base_strategy as bs
import bot_protection
import bot_soir
import bot_taux
import bot_tresor
import bot_zone as bz
import notif
import sante
import suivi

log = logging.getLogger("Lanceur")
ZONE_ACTIVE = True                     # False pour couper la zone de bruit (TQQQ/SQQQ)
SOIR_ACTIF = True                      # False pour couper l'achat du soir (TQQQ)
PROTECTION_ACTIVE = True               # False pour couper la protection krach (VIXY)
TRESOR_ACTIF = not bz.FUTURES          # False pour couper le Trésor de fin de mois (TMF) ; remplacé par les futures chez IBKR
TAUX_ACTIF = bz.FUTURES                # stratégies en futures, chez IBKR seulement (bot_taux.py)
TOLERANCE = timedelta(minutes=8)       # au-delà, un rendez-vous manqué est abandonné
MARGE = timedelta(minutes=22)          # pas de relais si un rendez-vous approche : GitHub met parfois plusieurs minutes à démarrer


class Alertes(logging.Handler):
    """Garde toutes les erreurs signalées par les robots."""
    def __init__(self):
        super().__init__(logging.ERROR)
        self.lignes = []

    def emit(self, r):
        self.lignes.append(f"{datetime.now(bz.NY):%d/%m %H:%M} NY, {r.name} : {r.getMessage()}")


ALERTES = Alertes()


PROCHAIN = {}
NOMS = {"base": "Dual Momentum", "zone": "zone de bruit", "soir": "achat du soir", "protection": "protection krach", "tresor": "Trésor fin de mois", "deux_ans": "Trésor 2 ans", "mois": "fin de mois", "fonds": "fonds de pension"}
_etat = {"publie": 0.0, "rates": 0, "ordres": None}


def noter_ordres(e: dict):
    """Prévient l'app des ordres exécutés depuis la dernière publication (genre « ordres », désactivé par défaut dans l'app)."""
    faits = {(o["t"], o["s"]): o for o in e["ordres"] if o["etat"] == "filled"}
    if _etat["ordres"] is not None:
        neufs = [o for k, o in faits.items() if k not in _etat["ordres"]]
        if neufs:
            notif.envoyer("ordres", "Ordre passé" if len(neufs) == 1 else f"{len(neufs)} ordres passés",
                          "\n".join(f"{'Achat' if o['sens'] > 0 else 'Vente'} {o['s']}, " + f"{o['q'] * o['prix']:,.0f} $".replace(",", " ") for o in reversed(neufs)), "./#ordres")
    _etat["ordres"] = set(faits)


def publier():
    """Met à jour l'app. Une panne passagère n'est pas une alerte ; dix de suite, si."""
    if not os.getenv("GH_TOKEN"):
        return
    try:
        noter_ordres(suivi.publier(dict(PROCHAIN) or None))
        _etat["rates"] = 0
    except Exception as e:
        _etat["rates"] += 1
        log.warning(f"App non mise à jour : {type(e).__name__} {e}")
        if _etat["rates"] == 10:
            log.error("L'app de suivi n'est plus mise à jour (10 essais ratés).")
    _etat["publie"] = time.time()


def patienter(secondes: float):
    """Attend en tenant l'app à jour : toutes les 5 min en séance, toutes les heures sinon. S'arrête 2 min avant l'heure pour ne rien retarder."""
    fin = time.time() + secondes
    while (reste := fin - time.time()) > 0:
        if reste > 120 and os.getenv("GH_TOKEN"):
            ny = datetime.now(bz.NY)
            seance = ny.weekday() < 5 and 9 <= ny.hour < 17
            if time.time() - _etat["publie"] >= (290 if seance else 3500):
                publier()
            try:
                notif.demandes()
            except Exception as e:
                log.warning(f"Abonnements non lus : {type(e).__name__}")
        time.sleep(max(0, min(fin - time.time(), 120 if fin - time.time() > 240 else fin - time.time())))


def perf_du_mois(jour, seances: list):
    """Au soir de la dernière séance du mois, envoie la perf à l'app."""
    suivantes = [s for s in seances if s > jour]
    if not os.getenv("GH_TOKEN") or not suivantes or suivantes[0].month == jour.month:
        return
    e = suivi.publier(dict(PROCHAIN) or None)
    m = e["mois"][-1]
    pc = lambda v: f"{v * 100:+.2f} %".replace(".", ",").replace("-", "−")
    total = e["compte"]["capital"] / e["jours"][0][1] - 1
    notif.envoyer("mois", f"Perf du mois : {pc(m['p'])}", (f"S&P 500 : {pc(m['spy'])}\n" if m["spy"] is not None else "") + f"Depuis le début : {pc(total)}\n" + sante.resume(e.get("sante"), e.get("controle"), NOMS), "./#compte")


def base(prevu=None):
    """Dual Momentum + tendance, dans son propre processus ; ses erreurs sont remontées ici."""
    p = subprocess.run([sys.executable, "bot_base.py"], check=False, capture_output=True, text=True)
    texte = p.stdout + p.stderr
    print(texte, flush=True)
    pb = [x.split("|")[-1].strip() for x in texte.splitlines() if re.search(r"\| (ERROR|CRITICAL) \||non exécuté|insuffisant", x)]
    if p.returncode or pb:
        log.error("Dual Momentum : " + (" / ".join(pb) or f"arrêt avec le code {p.returncode}"))


def controle_final(jour=None):
    """Après la clôture : le compte ressemble-t-il à ce que les stratégies prévoient ?"""
    tc, _ = bz.clients()
    capital = float(tc.get_account().equity)
    part = {p.symbol: float(p.market_value) / capital for p in tc.get_all_positions()}
    socle = sum(v for k, v in part.items() if k in bs.HOLDABLE)
    if not 0.80 <= socle <= 1.20:
        log.error(f"Dual Momentum + tendance pèse {socle:.0%} du compte au lieu d'environ 100 %.")
    for t in bz.TITRES:                # seul l'achat du soir garde du TQQQ, pour un tiers du compte environ
        q = part.get(t, 0.0)
        if q and (t != bz.HAUSSE or not 0 < q <= 1.35 / bz.LEVIER):
            log.error(f"Position {t} anormale après la clôture : {q:.0%} du compte.")
        elif q and not tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=[t])):
            log.error(f"{t} gardé cette nuit ({q:.0%} du compte) sans revente déposée pour l'ouverture.")
    if bz.FUTURES and tc.filets() and not any(part.get(t) for t in bz.TITRES):
        log.error("Sortie de secours encore en attente alors que rien n'est détenu sur le Nasdaq.")
    if part.get(bot_protection.SYMBOLE, 0.0) > 0.30:
        log.error(f"{bot_protection.SYMBOLE} pèse {part[bot_protection.SYMBOLE]:.0%} du compte au lieu de {bot_protection.PART:.0%} ou {bot_protection.PART_FORTE:.0%}.")
    if TRESOR_ACTIF and (pb := bot_tresor.anomalie(tc, jour or datetime.now(bz.NY).date(), part.get(bot_tresor.SYMBOLE, 0.0))):
        log.error(pb)
    if TAUX_ACTIF:
        for pb in bot_taux.anomalies(tc, jour or datetime.now(bz.NY).date(), part):
            log.error(pb)
    inconnus = sorted(set(part) - set(bs.HOLDABLE) - {*bz.TITRES, bot_protection.SYMBOLE, bot_tresor.SYMBOLE} - (set(bot_taux.TITRES) if TAUX_ACTIF else set()))
    if inconnus:
        log.error(f"Positions qui n'appartiennent à aucune stratégie : {', '.join(inconnus)}.")
    log.info("Compte après la clôture : " + (", ".join(f"{k} {v:.0%}" for k, v in sorted(part.items())) or "vide"))


def fin_de_periode(jour, seances: list) -> bool:
    """Dernière séance de la semaine ou du mois : Dual Momentum + tendance peut rééquilibrer ce jour-là."""
    suivantes = [s for s in seances if s > jour]
    return not suivantes or suivantes[0].isocalendar()[:2] != jour.isocalendar()[:2] or suivantes[0].month != jour.month


def programme(ouverture: datetime, fermeture: datetime, reequilibrage: bool = False) -> list:
    """[(heure, nom, fonction)] de la séance."""
    p = [(fermeture - timedelta(minutes=10), "base", base)]
    if ZONE_ACTIVE and (fermeture - ouverture) >= timedelta(hours=6, minutes=30):
        for m in bz.zs.CONTROLES:
            p.append((ouverture + timedelta(minutes=m), "zone", bz.controle))
        for avant in ([11, 2] if reequilibrage else [2]):      # le second passage ne fait rien si tout est déjà soldé
            p.append((fermeture - timedelta(minutes=avant), "zone-fin", lambda t: bz.cloture()))
    if PROTECTION_ACTIVE:
        p.append((fermeture - timedelta(minutes=3), "protection-lecture", bot_protection.lire))
        p.append((fermeture - timedelta(seconds=90), "protection", bot_protection.agir))
    if TAUX_ACTIF:
        p.append((fermeture - timedelta(seconds=270), "taux", bot_taux.agir))
        p.append((ouverture + timedelta(minutes=35), "australie", bot_taux.australie))
    if TRESOR_ACTIF:
        p.append((fermeture - timedelta(seconds=75), "tresor", bot_tresor.agir))
    if SOIR_ACTIF:
        p.append((ouverture + timedelta(minutes=3), "soir-vente", bot_soir.matin))
        p.append((fermeture - timedelta(minutes=1), "soir-achat", lambda t: bot_soir.achat(fermeture)))
    return sorted(p, key=lambda x: x[0])


def suite(valeur: str, quand: datetime | None = None):
    """Transmis à l'exécution suivante ; `reprise` lui dit ce qui est déjà fait."""
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write((f"reprise={quand.isoformat(timespec='seconds')}\n" if quand else "") + f"suite={valeur}\n")


def principal(max_minutes: int, maintenant=lambda: datetime.now(bz.NY), dormir=patienter, reprise: str = ""):
    ALERTES.lignes.clear()
    if ALERTES not in logging.getLogger().handlers:
        logging.getLogger().addHandler(ALERTES)
    tc, _ = bz.clients()
    debut = maintenant()
    limite = debut + timedelta(minutes=max_minutes)
    seances = [(c.date, *(t if t.tzinfo else t.replace(tzinfo=bz.NY) for t in (c.open, c.close)))
               for c in tc.get_calendar(GetCalendarRequest(start=debut.date(), end=debut.date() + timedelta(days=14)))]
    jour, ouv, ferm = next(s for s in seances if s[2] > debut)      # séance en cours, sinon la prochaine
    log.info(f"Séance du {jour:%d/%m/%Y}, de {ouv:%H:%M} à {ferm:%H:%M} (New York).")
    fait = datetime.fromisoformat(reprise) if reprise else ouv - timedelta(days=1)      # avant cette heure, l'exécution précédente s'en est chargée
    echec, manques = False, []
    for heure, nom, action in programme(ouv, ferm, fin_de_periode(jour, [s[0] for s in seances])):
        if heure <= fait:
            continue
        if maintenant() > heure + TOLERANCE:
            manques.append(f"{heure:%H:%M} {nom}")
            continue
        if manques:
            log.error("Rendez-vous manqués (robot démarré trop tard ?) : " + ", ".join(manques))
            manques = []
        PROCHAIN.update(t=heure.isoformat(), nom=nom)
        if heure > limite and heure - maintenant() >= MARGE:      # sinon on continue : la fin de séance se fait d'une traite
            # Attendre avant de passer le relais, sinon les exécutions s'enchaînent sans fin en quelques secondes.
            attente = (min(limite, heure - MARGE) - maintenant()).total_seconds()
            if attente > 0:
                log.info(f"Rien avant {heure:%d/%m %H:%M} : attente de {attente / 60:.0f} min avant le relais.")
                dormir(attente)
            log.info(f"Relais passé à l'exécution suivante avant {heure:%d/%m %H:%M}.")
            return suite("oui", maintenant())
        attente = (heure - maintenant()).total_seconds()
        if attente > 0:
            log.info(f"Prochain rendez-vous : {heure:%d/%m %H:%M} ({nom}).")
            dormir(attente)
        try:
            action(heure)
            echec = echec and nom != "zone-fin"
        except SystemExit:            # position non soldée : Dual Momentum doit quand même passer
            echec = True
        except Exception:
            log.exception(f"{heure:%H:%M} {nom} : erreur, on continue.")
    if manques:
        log.error("Rendez-vous manqués (robot démarré trop tard ?) : " + ", ".join(manques))
    if echec:
        log.error("La position de la zone de bruit est restée ouverte après la clôture.")
    attente = (ferm + timedelta(seconds=60) - maintenant()).total_seconds()
    if attente > 0:
        dormir(attente)
    log.info("Séance terminée.")
    for verification in (lambda: controle_final(jour), lambda: resumer(), publier, lambda: perf_du_mois(jour, [s[0] for s in seances])):
        try:
            verification()
        except Exception:
            log.exception("Contrôle de fin de séance impossible.")
    suite("demain", maintenant())


def resumer():
    resume = "\n".join([bz.rapport()] * ZONE_ACTIVE + [bot_soir.rapport()] * SOIR_ACTIF + [bot_protection.rapport()] * PROTECTION_ACTIVE + [bot_tresor.rapport()] * TRESOR_ACTIF + [bot_taux.rapport()] * TAUX_ACTIF)
    log.info(resume)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("### Robots (paper)\n" + resume.replace("\n", "  \n") + "\n")


if __name__ == "__main__":
    try:
        principal(int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 300, reprise=os.getenv("REPRISE", ""))
    except Exception:
        log.exception("Le lanceur s'est arrêté.")
        sys.exit(1)
    finally:
        if ALERTES.lignes:
            notif.envoyer("bugs", "Problème sur les robots", "\n".join(x.split(" NY, ", 1)[-1] for x in ALERTES.lignes), "./#alertes")
            with open("alertes.md", "w") as f:
                f.write("".join(f"- {x}\n" for x in ALERTES.lignes))
