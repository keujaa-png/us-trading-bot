#!/usr/bin/env bash
# Montre le compte PAPER IBKR dans l'app iPhone. Il faut une clé GitHub qui n'a que le droit « gist » :
# https://github.com/settings/tokens/new?scopes=gist&description=Robots%20IBKR
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur : sudo bash app.sh"; exit 1; }
[ -f .env ] || { echo "Lance d'abord installer.sh."; exit 1; }
grep -q "^IBKR_MODE=paper" .env || { echo "Compte réel : rien ne doit être publié."; exit 1; }
while true; do
  read -rsp "Clé GitHub, droit « gist » seulement (rien ne s'affiche, Entrée vide pour quitter) : " cle; echo
  cle=$(printf '%s' "$cle" | tr -d '[:space:]')
  [ -n "$cle" ] || { echo "Rien n'a changé."; exit 1; }
  [[ "$cle" == ghp-* ]] && cle="ghp_${cle#ghp-}"            # la console du serveur abîme parfois ce signe
  if ! entetes=$(printf 'header = "Authorization: Bearer %s"\n' "$cle" | curl -fsS -K - -o /dev/null -D - https://api.github.com/gists 2>/dev/null); then
    echo "GitHub refuse cette clé (${#cle} caractères reçus, une clé normale en a 40 et commence par ghp_). Réessaie."; continue
  fi
  droits=$(printf '%s' "$entetes" | tr -d '\r' | grep -i '^x-oauth-scopes:' | cut -d: -f2- | tr -d ' ' || true)
  [ "$droits" = gist ] && break
  echo "Cette clé n'a pas exactement le droit « gist » (droits : ${droits:-inconnus}). Refais-en une avec « gist » seulement."
done
umask 077
grep -v "^GIST_TOKEN=" .env > .env.neuf || true; printf "GIST_TOKEN='%s'\n" "$cle" >> .env.neuf; mv .env.neuf .env
echo "Clé acceptée. Mise à jour et redémarrage des robots..."
docker compose up -d --build --quiet-pull robots 2>&1 | tail -3
echo "C'est fait : le compte IBKR apparaît dans l'app d'ici quelques minutes."
