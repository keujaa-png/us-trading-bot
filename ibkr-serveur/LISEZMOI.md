# Les robots sur Interactive Brokers

Les robots, avec les mêmes règles que sur Alpaca, plus les contrats à terme (Nasdaq, obligations, S&P 500). Les prix et les signaux viennent d'Alpaca (gratuit), le compte et les ordres d'IBKR.

## Ce qu'il faut

1. **Un compte IBKR réservé aux robots**, sur marge, vide au départ. Portail client → icône utilisateur → Settings → Open an Additional Account.
   Les robots se règlent sur la valeur totale du compte et ferment toutes les positions sur le Nasdaq (QQQ, TQQQ, SQQQ, MNQ) et sur les contrats ZT, UB, MWN, ZN, CGB, XT, MES et SXM qu'ils y trouvent : ne le partage pas.
2. **Un second identifiant, créé sur ce compte** (Settings → Users & Access Rights), avec le droit de trader mais pas celui de retirer de l'argent.
   IBKR n'accepte qu'une session par identifiant : avec le tien, ouvrir l'application IBKR couperait les robots.
3. **Les autorisations** de trading (Settings → Trading Permissions) : actions US, et « Complex or Leveraged Exchange Traded Products » pour SSO, QLD et VIXY, et « Futures » pour les États-Unis
   (MNQ et MES au CME ; ZT, UB, MWN et ZN au CBOT), le Canada (CGB et SXM à Montréal) et l'Australie (XT à Sydney). Le compte paper reprend les autorisations du compte réel. Sans les futures, écris `IBKR_FUTURES=non` dans `.env`. Sans le Canada ou l'Australie, `IBKR_SANS=CGB,SXM,XT`.
   Avec moins de 500 000 $ environ, les contrats sur obligations sont trop gros pour suivre les tailles prévues.
4. **Des dollars** sur le compte. Si tu verses des HKD, convertis-les, sinon IBKR te prête des dollars avec intérêts.
5. **Un serveur** Ubuntu 24.04 avec 4 Go de mémoire, allumé en permanence.
6. **healthchecks.io** (gratuit, conseillé) : un « check » avec une période de 5 minutes et une tolérance de 45 minutes. Il t'écrit si les robots s'arrêtent ou signalent une erreur.

## Installer, en paper

```bash
git clone -b ibkr https://github.com/keujaa-png/us-trading-bot robots
sudo bash robots/ibkr-serveur/installer.sh
```

Le script demande les identifiants paper (ils restent sur le serveur), vérifie le compte et chaque titre, puis démarre les robots.

Mot de passe IBKR refusé : `sudo bash robots/ibkr-serveur/identifiants.sh`. Clés Alpaca refusées : `sudo bash robots/ibkr-serveur/cles.sh`. Colle-le plutôt que de le taper : la console du serveur déforme certains caractères.

## Voir ce compte dans l'app iPhone

1. Crée une clé GitHub avec le seul droit « gist » : https://github.com/settings/tokens/new?scopes=gist&description=Robots%20IBKR
2. `sudo bash robots/ibkr-serveur/app.sh`, puis colle la clé.

Le compte paper est alors public, comme celui d'Alpaca, sans son numéro. L'app le montre sous « IBKR ».

## Autres pays

Dual Momentum ne regarde que les secteurs US et l'or tant que le S&P 500 bat le reste du monde (moyenne d'EFA et d'EEM) sur 3 ans. Sinon, en fin de mois, il choisit aussi parmi 19 ETF de pays
cotés à New York (Japon, Allemagne, Inde, Brésil...). Choix de Jack, 2 janv. 2027. Étude : branche `etude-20`, `etudes_30dec/RESULTATS_2janv.md`. Sur 2011-2026 : aucun coût, presque toujours fermée. Sur 2003-2007 : environ +5 points par an.

## Levier

Aucun au départ (`IBKR_LEVIER=1` dans `.env`, choix du 2 janv. 2027). Avec `IBKR_LEVIER=1.25`, chaque taille est calculée sur la valeur du compte multipliée par 1,25.
Simulation 2011-2026 : +64 %/an et perte max 16,5 %, contre +50 % et 13,1 % sans levier, si la marge suffit toujours. Quand elle manque, IBKR refuse ou réduit l'ordre : le gain réel sera plus bas.
Après un changement : `sudo docker compose up -d robots`.

## Passer en argent réel

```bash
sudo bash robots/ibkr-serveur/reel.sh
```

Il demande le numéro du compte, l'identifiant réel, affiche la vérification, puis attend que tu écrives OUI. Sans cela, le code refuse tout compte réel.

## À vérifier avant l'argent réel : la taxe américaine sur VIXY

VIXY est un « publicly traded partnership ». Pour un non-Américain, 10 % du montant de chaque VENTE est retenu, sauf si ProShares a publié une dispense
(« Qualified Notice 1.1446(f) ») de moins de 92 jours : https://www.proshares.com/resources/tax-and-filing-documents/fund-documents
Sans dispense en cours, coupe la protection VIXY (`PROTECTION_ACTIVE = False` dans `lanceur.py`).

## Chaque semaine

Le lundi vers 8h à Hong Kong (7h l'été), IBKR demande une validation sur ton téléphone. Sans elle, les robots ne tradent pas de la semaine.

## Au quotidien

| Besoin | Commande, dans `robots/ibkr-serveur` |
| --- | --- |
| Voir ce qu'ils font | `sudo docker compose logs -f robots` |
| Les arrêter (positions gardées) | `sudo docker compose stop robots` |
| Les relancer | `sudo docker compose start robots` |
| Installer une nouvelle version | `cd ~/robots && git pull && cd ibkr-serveur && sudo docker compose build robots && sudo docker compose up -d robots` |
| Vérifier le compte, sans ordre | `sudo docker compose run --rm robots python ibkr.py --verifier` |

Tout vendre : dans l'application IBKR, après avoir arrêté les robots.

## Sécurité du serveur

`sudo bash robots/ibkr-serveur/securite.sh` contrôle tout sans rien changer. Avec `--appliquer` : plus aucune entrée depuis Internet (SSH compris), correctifs automatiques,
redémarrage le samedi si un correctif le demande, mots de passe lisibles par l'administrateur seul, robots isolés. Le serveur ne s'ouvre plus alors que par la console du site Vultr :
protège ce compte, celui de GitHub et celui d'IBKR par une double authentification.

## Garde-fous

- Compte réel refusé sans son numéro exact ; compte qui contient déjà des titres refusé au premier démarrage.
- Jamais d'action vendue à découvert, jamais deux fois le même ordre, aucun achat d'actions au-delà de 105 % du capital (2,1 fois pour MNQ, 3,4 fois pour ZT, un plafond propre à chaque autre contrat), simulation de marge chez IBKR avant chaque achat.
- Si IBKR ne répond pas à un ordre en 10 secondes, il est annulé.
- Le code du serveur ne se met pas à jour tout seul : une modification du dépôt ne touche jamais l'argent réel sans une nouvelle installation.
- Rien n'est publié, sauf le compte paper si tu lances `app.sh` (voir plus bas). Un compte réel n'est jamais publié.

IBKR a aussi ses propres limites de taille sur les ordres automatiques. Si un ordre est refusé pour cette raison (« precautionary settings »), tu peux les lever avec
`IBKR_SANS_PRECAUTIONS=yes` dans `.env`. Les garde-fous ci-dessus restent, ceux d'IBKR disparaissent.
