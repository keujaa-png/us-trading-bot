#!/usr/bin/env bash
# Montre le compte PAPER IBKR dans l'app iPhone. Il faut une clé GitHub qui n'a que le droit « gist » :
# https://github.com/settings/tokens/new?scopes=gist&description=Robots%20IBKR
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur : sudo bash app.sh"; exit 1; }
[ -f .env ] || { echo "Lance d'abord installer.sh."; exit 1; }
grep -q "^IBKR_MODE=paper" .env || { echo "Compte réel : rien ne doit être publié."; exit 1; }
read -rsp "Clé GitHub, droit « gist » seulement (rien ne s'affiche) : " cle; echo
droits=$(curl -fsS -o /dev/null -D - -H "Authorization: Bearer $cle" https://api.github.com/gists | tr -d '\r' | grep -i '^x-oauth-scopes:' | cut -d: -f2- | tr -d ' ') || { echo "GitHub refuse cette clé."; exit 1; }
[ "$droits" = gist ] || { echo "Cette clé a d'autres droits (${droits:-inconnus}). Refais-en une avec « gist » seulement."; exit 1; }
umask 077
grep -v "^GIST_TOKEN=" .env > .env.neuf || true; printf "GIST_TOKEN='%s'\n" "$cle" >> .env.neuf; mv .env.neuf .env
docker compose up -d robots
echo "C'est fait : le compte IBKR apparaît dans l'app d'ici quelques minutes."
