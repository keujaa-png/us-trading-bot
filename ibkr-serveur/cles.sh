#!/usr/bin/env bash
# Change les clés Alpaca paper (elles ne servent qu'à lire les prix), les essaie, puis reprend l'installation.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur : sudo bash cles.sh"; exit 1; }
[ -f .env ] || { echo "Lance d'abord installer.sh."; exit 1; }
nettoyer() { tr -cd 'A-Za-z0-9/+=_-'; }        # un espace ou un retour à la ligne collé avec la clé la rendrait fausse
read -rp "Clé Alpaca paper (commence par PK) : " cle; cle=$(printf '%s' "$cle" | nettoyer)
read -rsp "Clé secrète Alpaca paper (rien ne s'affiche) : " secret; echo; secret=$(printf '%s' "$secret" | nettoyer)
echo "Lu : clé de ${#cle} caractères, clé secrète de ${#secret} caractères."
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 -H @- "https://data.alpaca.markets/v2/stocks/SPY/trades/latest?feed=iex" <<< "APCA-API-KEY-ID: $cle
APCA-API-SECRET-KEY: $secret") || code=000
case "$code" in
  200) echo "Alpaca accepte ces clés." ;;
  401|403) echo "Alpaca refuse ces clés. Copie-les toutes les deux depuis le même compte paper, puis relance : bash cles.sh"; exit 1 ;;
  *) echo "Alpaca ne répond pas (code $code). Réessaie dans une minute : bash cles.sh"; exit 1 ;;
esac
umask 077
grep -v "^ALPACA_" .env > .env.neuf || true; printf "ALPACA_API_KEY='%s'\nALPACA_SECRET_KEY='%s'\n" "$cle" "$secret" >> .env.neuf; mv .env.neuf .env
exec bash installer.sh
