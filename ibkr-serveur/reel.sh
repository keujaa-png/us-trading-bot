#!/usr/bin/env bash
# Passe les robots en ARGENT RÉEL. À lancer par le titulaire du compte, et par personne d'autre.
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "À lancer en administrateur : sudo bash reel.sh"; exit 1; }
[ -t 0 ] || { echo "Ce script a besoin de quelqu'un devant l'écran."; exit 1; }
[ -f .env ] || { echo "Lance d'abord installer.sh (paper)."; exit 1; }
echo "ARGENT RÉEL. Dans les tests de 2011 à 2026, la pire perte a été de 14 %, et de 43 % sur 2000-2010. Le futur peut être pire."
read -rp "Numéro du compte IBKR réservé aux robots (commence par U) : " compte
[[ "$compte" =~ ^[Uu][0-9]+$ ]] || { echo "Ce n'est pas un numéro de compte réel."; exit 1; }
read -rp "Identifiant IBKR réel, réservé aux robots : " id
read -rp "Levier (Entrée : aucun ; 1.25 : gains et pertes multipliés par 1,25 environ) : " levier
levier=${levier:-1}; [[ "$levier" =~ ^1([.,][0-5][0-9]?)?$ ]] || { echo "Levier entre 1 et 1.5."; exit 1; }
read -rsp "Mot de passe (rien ne s'affiche) : " mdp; echo
[ -n "$id" ] && [ -n "$mdp" ] || { echo "Identifiant ou mot de passe vide."; exit 1; }
umask 077
docker compose stop robots
cp .env .env.paper; cp mot_de_passe.txt mot_de_passe.paper.txt
valeur() { grep -m1 "^$1=" .env.paper | cut -d= -f2- | sed "s/^'//; s/'\$//"; }
{ printf "IBKR_IDENTIFIANT='%s'\nIBKR_MODE=live\nIBKR_PORT=4003\nIBKR_COMPTE=%s\nIBKR_COMPTE_REEL=%s\nIBKR_LEVIER=%s\n" "$id" "${compte^^}" "${compte^^}" "$levier"
  for v in ALPACA_API_KEY ALPACA_SECRET_KEY SURVEILLANCE_URL; do printf "%s='%s'\n" "$v" "$(valeur $v)"; done; } > .env
printf '%s' "$mdp" > mot_de_passe.txt; chown 1000 mot_de_passe.txt
retour() { mv .env.paper .env; mv mot_de_passe.paper.txt mot_de_passe.txt; chown 1000 mot_de_passe.txt; docker compose up -d --force-recreate passerelle robots; echo "Rien n'a changé : les robots sont revenus en paper."; exit 1; }
trap retour INT
docker compose up -d --force-recreate passerelle
echo "Valide la connexion sur ton téléphone (application IBKR Mobile)..."
for i in $(seq 1 20); do
  sleep 15; code=0; sortie=$(docker compose run --rm -T robots python ibkr.py --verifier 2>&1) || code=$?
  echo "$sortie" | grep -q "IBKR ne répond pas" || break
done
echo "$sortie"
[ "$code" = 0 ] || { echo "Des points sont à régler."; retour; }
read -rp "Pour démarrer les robots avec ton argent, écris OUI : " ok
[ "$ok" = OUI ] || retour
trap - INT
rm -f mot_de_passe.paper.txt .env.paper
docker compose up -d --force-recreate robots
echo "Les robots tournent en ARGENT RÉEL sur ${compte^^}. Pour les arrêter : sudo docker compose stop robots (les positions restent ouvertes)."
