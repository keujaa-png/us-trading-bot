#!/usr/bin/env bash
# Met les robots à jour, puis contrôle le compte. N'envoie aucun ordre.
set -uo pipefail
cd "$(dirname "$0")"
git pull -q && git log --oneline -1 | cut -c1-120
docker compose up -d --build robots 2>&1 | tail -2
sleep 5
echo "--- ce qui n'est pas OK, et les contrats canadiens"
docker compose exec -T robots python ibkr.py --verifier 2>&1 | grep -E "SXM|CGB|PROBL|ATTENT|Rien|point|ARR" | cut -c1-150
if [ "${1:-}" = essai ]; then echo "--- ordre de secours déposé puis retiré (1 contrat, rien d'exécuté)"; docker compose exec -T robots python ibkr.py --essai-sortie 2>&1 | tail -3 | cut -c1-300; fi
echo "--- taille voulue des futures"
docker compose exec -T -e IBKR_CLIENT=74 robots python bot_taux.py --verifier 2>&1 | grep -v "cours absent" | tail -12 | cut -c1-150
echo FINI
