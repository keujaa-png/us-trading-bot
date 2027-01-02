#!/usr/bin/env bash
# Sécurité du serveur. Sans option : contrôle en lecture seule, n'affiche aucune clé.
#   bash securite.sh --appliquer    ferme tous les accès venant d'Internet (SSH compris), met à jour, protège les fichiers, redémarre les robots
# Après cela, le serveur ne s'ouvre plus que par la console du site Vultr. Pour rouvrir SSH : systemctl enable --now ssh ; ufw allow 22/tcp
set -uo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur."; exit 1; }
n=0; bon() { echo "OK      $*"; }; mal() { echo "A FAIRE $*"; n=$((n+1)); }; info() { echo "INFO    $*"; }

controler() {
  n=0; local x
  x=$(ss -H -tuln | awk '{print $1" "$5}' | grep -vE ' (127\.|\[::1\]|\[::ffff:127\.)' | grep -vE '^udp .*:(68|546)$' | sed 's/^\(...\) .*:/\1 /' | sort -u | paste -sd, -)
  [ -z "$x" ] && bon "aucun programme n'écoute Internet" || mal "programmes à l'écoute : $x"
  if ufw status 2>/dev/null | grep -q "^Status: active"; then
    x=$(ufw status | grep -E "ALLOW|LIMIT" | awk '{print $1}' | sort -u | paste -sd, -); [ -z "$x" ] && bon "pare-feu actif, aucune entrée ouverte" || mal "pare-feu actif mais ouvert sur : $x"
  else mal "pare-feu éteint"; fi
  x=$(docker ps --format '{{.Names}} {{.Ports}}' 2>/dev/null | grep -E '(0\.0\.0\.0|\[::\]|:::)[^ ]*->' || true); [ -z "$x" ] && bon "IBKR et les robots ne sont joignables de nulle part" || mal "ports Docker ouverts : $x"
  if systemctl is-active -q ssh || systemctl is-active -q ssh.socket; then
    mal "SSH ouvert (root : $(sshd -T 2>/dev/null | awk '/^permitrootlogin/{print $2}'), mot de passe : $(sshd -T 2>/dev/null | awk '/^passwordauthentication/{print $2}'))"
  else bon "SSH fermé"; fi
  info "mots de passe SSH essayés par des inconnus depuis l'installation : $(journalctl -u ssh --no-pager -q 2>/dev/null | grep -cE 'Failed password|Invalid user')"
  x=$(journalctl -u ssh --no-pager -q 2>/dev/null | grep -oE 'Accepted [a-z]+ for [a-z]+ from [0-9a-f.:]+' | sort | uniq -c | paste -sd, -); [ -z "$x" ] && bon "personne n'est jamais entré par SSH" || mal "connexions SSH réussies, à reconnaître : $x"
  x=$(cat /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys 2>/dev/null | grep -cvE '^\s*(#|$)'); [ "$x" = 0 ] && bon "aucune clé SSH installée" || mal "$x clé(s) SSH installée(s)"
  x=$(awk -F: '$3==0 && $1!="root"{print $1}' /etc/passwd | paste -sd, -); [ -z "$x" ] && bon "un seul administrateur" || mal "autres administrateurs : $x"
  x=""; for f in .env mot_de_passe.txt; do [ -f "$f" ] && [ "$(stat -c %a "$f")" != 600 ] && x="$x $f"; done; [ -z "$x" ] && bon "fichiers de mots de passe lisibles par toi seul" || mal "fichiers trop ouverts :$x"
  grep -q "^IBKR_MODE=paper" .env 2>/dev/null && grep -qE "^IBKR_COMPTE_REEL=('')?$" .env && bon "argent fictif seulement, compte réel verrouillé" || mal "le mode n'est pas « paper verrouillé »"
  x=$(git -C .. status --porcelain 2>/dev/null | head -3); [ -z "$x" ] && bon "code identique au dépôt ($(git -C .. log -1 --format=%h))" || mal "code modifié sur le serveur : $x"
  [ "$(apt-config dump APT::Periodic::Unattended-Upgrade 2>/dev/null | grep -c '"1"')" = 1 ] && bon "correctifs de sécurité automatiques" || mal "correctifs automatiques éteints"
  [ -f /etc/cron.d/robots-redemarrage ] && bon "redémarrage le samedi si un correctif le demande" || mal "aucun redémarrage prévu après un correctif"
  [ -f /var/run/reboot-required ] && mal "un redémarrage est en attente" || bon "pas de redémarrage en attente"
  x=$(df --output=pcent / | tail -1 | tr -dc 0-9); [ "$x" -lt 80 ] && bon "disque rempli à $x %" || mal "disque rempli à $x %"
  x=$(docker compose ps --status running --services 2>/dev/null | sort | paste -sd, -); [ "$x" = "passerelle,robots" ] && bon "IBKR et robots en marche" || mal "en marche : ${x:-rien}"
  echo; [ "$n" = 0 ] && echo "Tout est bon." || echo "$n point(s) à régler."
}

appliquer() {
  grep -q "^IBKR_MODE=paper" .env || { echo "Compte réel : à faire à la main, Bourse fermée."; exit 1; }
  echo "1/5 Pare-feu : plus aucune entrée"
  command -v ufw >/dev/null || apt-get install -yq ufw >/dev/null
  ufw --force reset >/dev/null && ufw default deny incoming >/dev/null && ufw default allow outgoing >/dev/null && ufw --force enable >/dev/null || { echo "Pare-feu : échec."; exit 1; }
  echo "2/5 SSH fermé"; systemctl disable --now ssh.socket ssh.service >/dev/null 2>&1
  echo "3/5 Fichiers de mots de passe"; chmod 600 .env mot_de_passe.txt; chmod 700 etat
  echo "4/5 Correctifs de sécurité (1 à 5 minutes)"
  export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
  apt-get update -q >/dev/null; apt-get install -yq unattended-upgrades >/dev/null
  printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades
  unattended-upgrade >/dev/null 2>&1 || echo "        certains correctifs attendent le prochain passage"
  # Samedi 3h UTC : Bourse et marchés à terme fermés. IBKR et les robots repartent tout seuls.
  printf 'SHELL=/bin/sh\n0 3 * * 6 root [ -f /var/run/reboot-required ] && /sbin/shutdown -r now\n' > /etc/cron.d/robots-redemarrage; chmod 644 /etc/cron.d/robots-redemarrage
  echo "5/5 Robots isolés et redémarrés"; docker compose up -d --build 2>&1 | tail -4
  sleep 20; echo; controler
}
case "${1:-}" in "") controler;; --appliquer) appliquer;; *) echo "Options : aucune, ou --appliquer"; exit 1;; esac
