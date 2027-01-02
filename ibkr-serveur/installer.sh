#!/usr/bin/env bash
# Installe les robots IBKR en PAPER sur un serveur Ubuntu neuf. Les mots de passe se tapent ici et ne quittent pas ce serveur.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur : sudo bash installer.sh"; exit 1; }
command -v docker >/dev/null && docker compose version >/dev/null 2>&1 || { apt-get update -q; apt-get install -yq docker.io docker-compose-v2; }

demander() { local v=""; while [ -z "$v" ]; do read -rp "$1 : " v; done; printf '%s' "$v"; }
cacher()   { local v=""; while [ -z "$v" ]; do read -rsp "$1 (rien ne s'affiche) : " v; echo >&2; done; printf '%s' "$v"; }
umask 077
if [ ! -f .env ]; then
  id=$(demander "Identifiant IBKR paper"); mdp=$(cacher "Mot de passe IBKR paper")
  cle=$(demander "Clé Alpaca paper (pour les prix)"); secret=$(cacher "Clé secrète Alpaca paper")
  read -rp "Adresse healthchecks.io (Entrée pour passer) : " url
  printf '%s' "$mdp" > mot_de_passe.txt; chown 1000 mot_de_passe.txt
  printf "IBKR_IDENTIFIANT='%s'\nIBKR_MODE=paper\nIBKR_PORT=4004\nIBKR_COMPTE=\nIBKR_COMPTE_REEL=\nIBKR_LEVIER=1.25\nALPACA_API_KEY='%s'\nALPACA_SECRET_KEY='%s'\nSURVEILLANCE_URL='%s'\n" "$id" "$cle" "$secret" "$url" > .env
fi
mkdir -p etat
docker compose build -q robots
docker compose up -d passerelle
echo "Connexion à IBKR (1 à 3 minutes, valide-la sur ton téléphone si IBKR le demande)..."
for i in $(seq 1 20); do
  sleep 15; code=0; sortie=$(docker compose run --rm -T robots python ibkr.py --verifier 2>&1) || code=$?
  echo "$sortie" | grep -q "IBKR ne répond pas" || break
done
echo "$sortie"
[ "$code" = 0 ] || { echo; echo "Des points sont à régler avant de démarrer. Ensuite : sudo bash installer.sh"; exit 1; }
docker compose up -d robots
echo; echo "Les robots tournent en PAPER. Journal : sudo docker compose logs -f robots"
