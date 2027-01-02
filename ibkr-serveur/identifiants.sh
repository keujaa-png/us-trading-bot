#!/usr/bin/env bash
# Change l'identifiant et le mot de passe IBKR PAPER, puis reprend l'installation là où elle en était.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur : sudo bash identifiants.sh"; exit 1; }
grep -q "^IBKR_MODE=paper" .env || { echo "Ce script ne sert qu'au compte paper."; exit 1; }
read -rp "Identifiant IBKR paper : " id
read -rsp "Mot de passe IBKR paper (rien ne s'affiche) : " mdp; echo
[ -n "$id" ] && [ -n "$mdp" ] || { echo "Identifiant ou mot de passe vide."; exit 1; }
echo "Mot de passe lu : ${#mdp} caractères. Si ce n'est pas le bon nombre, relance ce script."
umask 077
grep -v "^IBKR_IDENTIFIANT=" .env > .env.neuf || true; printf "IBKR_IDENTIFIANT='%s'\n" "$id" >> .env.neuf
grep -q "^IBKR_LEVIER=" .env.neuf || echo "IBKR_LEVIER=1.25" >> .env.neuf
mv .env.neuf .env
printf '%s' "$mdp" > mot_de_passe.txt; chown 1000 mot_de_passe.txt
docker compose rm -sf passerelle >/dev/null 2>&1 || true
exec bash installer.sh
