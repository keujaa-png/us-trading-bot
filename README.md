# us-trading-bot

Portefeuille multi-ETF (SPY, QQQ, IWM, DIA) en retour à la moyenne RSI(2) avec filtre SMA200,
cash inutilisé placé sur BIL. Backtest + robot d'exécution Alpaca (paper par défaut).

## Installation

```bash
python -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r requirements.txt
```

## Backtest

```bash
python backtest.py
```

Affiche les métriques (période complète, In-Sample, Out-of-Sample) face à SPY Buy & Hold
et enregistre `backtest_results.png`.

## Autres backtests

```bash
python backtest_momentum.py --sensitivity   # Dual Momentum sectoriel mensuel (9 secteurs + GLD, IEF, SHY)
python backtest_soxl.py                     # SOXL : achat des creux locaux / short des sommets locaux (écarté)
python backtest_soxl_voltrend.py            # SOXL piloté par la tendance de SOXX + ciblage de volatilité (écarté)
python backtest_leverage.py --sensitivity   # Tendance à levier SSO/QLD + Dual Momentum avec marge 1,5x
# Momentum sur actions du S&P 500 (écarté). Le CSV vient de github.com/fja05680/sp500 :
python backtest_stocks.py "S&P 500 Historical Components & Changes (Updated).csv" sp500_prices.pkl --sensitivity
# Trois stratégies actions sur le S&P 500 historique (toutes écartées), même CSV + cache OHLCV :
python backtest_stock_ideas.py "S&P 500 Historical Components & Changes (Updated).csv" sp500_ohlcv.pkl
python backtest_crash_buy.py --sensitivity  # Achat des crashs sur ETF 3x après bougie de volume (écarté)
```

Le dossier `quantconnect/` contient les algorithmes à coller dans un projet QuantConnect
(`qvm.py` : qualité + valorisation + momentum ; `episodic_pivot.py` : achat après un bond sur gros volume).

Le robot `bot.py` n'exécute que la stratégie RSI(2) d'origine ; il n'est branché sur aucune de ces autres stratégies.

## Robot : zone de bruit sur le Nasdaq (paper, actif depuis le 30 déc. 2026)

Il tourne par-dessus le robot de base. Pour le couper : `ZONE_ACTIVE = False` dans `lanceur.py`.

`bot_zone.py` applique la stratégie publiée par Zarattini, Aziz et Barbon (2024) : toutes les 30 minutes de 10h00 à 15h30,
pari sur la hausse si QQQ sort par le haut de son amplitude moyenne des 14 dernières séances, sur la baisse s'il en sort par le bas,
sortie si QQQ repasse son prix moyen du jour (VWAP), et toujours avant la clôture (choix de Jack le 31 déc. 2026 ; avant, un simple retour dans la zone
faisait déjà sortir : 2011-2026, robot complet +27,8 %/an contre +29,2 % au VWAP, même perte max de 14,0 %, presque tout le gain vient de 2019-2026). Le signal vient de QQQ, l'ordre part sur TQQQ (hausse) ou SQQQ (baisse) :
Alpaca bloque 75 % de marge pour une exposition de 3x, contre 50 % pour 1x avec QQQ. La taille est le maximum permis, soit environ
1x le capital avec SSO et QLD en portefeuille (bloqués à 100 %), 1,4x avec un seul, 1,9x sans, et jamais plus de 2x (`EXPO_MAX`).
Quand le Nasdaq s'agite, elle baisse pour viser 2,5 % de risque par jour (`RISQUE_JOUR` / écart type de QQQ sur 14 séances). Le dernier jour de la semaine ou du mois, il solde à 15h49
pour laisser la place au rééquilibrage de Dual Momentum.
Il refuse de tourner si `PAPER_TRADING=false`.

- `zone_strategy.py` : les calculs ; `test_zone.py` : les tests hors ligne ; `backtest_zone.py` : QQQ depuis 2016.
- Résultats à tout moment : Actions → « Robots paper » → Run workflow → `rapport`.

## Robot : achat du soir sur le Nasdaq (paper, actif depuis le 30 déc. 2026)

`bot_soir.py` : si QQQ finit dans les 20 % du bas de sa journée, achat de TQQQ à 15h59 et revente à l'ouverture suivante (~45 nuits par an).
La revente est déposée chez Alpaca dès la clôture, elle part donc même si GitHub ne démarre pas le lendemain.
Il vise 1x le capital sur le Nasdaq (`EXPO`), soit un tiers du compte en TQQQ, emprunté pour la nuit (payant). Pour le couper : `SOIR_ACTIF = False` dans `lanceur.py`.
Tests hors ligne : `test_soir.py`. Il refuse aussi de tourner si `PAPER_TRADING=false`.

## Robot : protection krach (paper, actif depuis le 30 déc. 2026)

`bot_protection.py` : quand le VIX dépasse le VIX3M en fin de séance et que le S&P 500 est sous sa moyenne 50 jours (`FILTRE`), 10 % du compte sur VIXY (`PART`),
et 20 % s'il est aussi sous sa moyenne 200 jours (`PART_FORTE`) ; tout est vendu quand l'une des deux conditions s'arrête.
Le filtre 50 jours évite une partie des fausses alertes (choix de Jack, 31 déc. 2026 : robot complet 2011-2026 de +29,2 à +29,7 %/an, même perte max de 14,0 %).
C'est une assurance : elle amortit les krachs rapides (2020, 2025), pas les baisses lentes (2022), et coûte un peu le reste du temps.
Si le VIX ou le S&P 500 est illisible ce jour-là, la position ne change pas. Pour la couper : `PROTECTION_ACTIVE = False` dans `lanceur.py`.
Tests hors ligne : `test_protection.py`. Elle refuse aussi de tourner si `PAPER_TRADING=false`.

## Version Interactive Brokers

`ibkr.py` remplace le compte Alpaca par un compte IBKR (`COURTIER=ibkr`), `serveur.py` fait tourner les robots sans GitHub, `ibkr-serveur/` contient
l'installation et le mode d'emploi. Paper par défaut ; l'argent réel est refusé tant que le titulaire n'a pas écrit le numéro du compte sur son serveur.
Avec IBKR, la zone et l'achat du soir passent par des contrats à terme sur le Nasdaq (MNQ) au lieu de TQQQ et SQQQ : même signal, même taille, environ 8 % de marge au lieu de 75 %.
`bot_taux.py` ajoute le Trésor en futures : tendance du 2 ans (ZT, 3 fois le capital, moins si les taux s'agitent : plafond de 8 % de variation annuelle) et fin de mois (UB, 30 % du capital, achat les 5 dernières séances, vente les 5 premières),
à la place de TMF. Même règle de fin de mois sur le 10 ans canadien (CGB, 65 % du capital) et australien (XT, 43 %, ordre à 10h05 à New York).
Il devance aussi le rééquilibrage des fonds 60/40 (Harvey, Mazzoleni et Melone, NBER 33554) : S&P 500 (MES) contre Trésor 10 ans (ZN), à demi-taille, recalculé chaque soir avant la clôture.
Même calcul au Canada depuis le 2 janv. 2027 (choix de Jack) : S&P/TSX 60 (SXM) contre le même Trésor 10 ans. Signal tiré de New York (EWC, FXC, IEF), sans abonnement aux prix de Toronto.
Simulation 2011-2026 : +54 %/an, perte max 12,3 % (+50 % et 13,1 % sans le Canada, +39 % sans les fonds de pension ni l'étranger). Le signal des fonds rapporte peu depuis 2023 : compter plutôt 30 à 40 %/an. `IBKR_FUTURES=non` revient aux ETF. Jamais essayé sur un vrai compte IBKR : paper d'abord.
Sortie de secours : à chaque entrée de la zone, un ordre de fermeture à 16h05 est laissé chez IBKR (`filet-...`) ; il part même si le serveur est éteint et s'annule dès la vente normale. `test_pannes.py` coupe le serveur au hasard pour le vérifier.
Mise à jour du serveur : `bash maj.sh` dans `ibkr-serveur`.
Tests hors ligne : `test_ibkr.py` (ETF), `test_futures.py` (contrats à terme).
## Les stratégies marchent-elles encore ?

`sante.py` donne un voyant par stratégie, affiché dans l'app (onglet Alertes) et résumé dans la notification du mois. Orange : un résultat qui n'arrive qu'une fois sur 20 quand tout va bien.
Rouge : recul qu'une stratégie deux fois moins bonne que prévu ne dépasse qu'une fois sur 20 en 3 ans, ou perte sur 3 ans. Robot entier : orange à 17 % de recul, arrêt conseillé à 25 %. Rien ne s'arrête tout seul.
Il rejoue aussi la zone de bruit et l'achat du soir sur les 21 dernières séances (depuis le 4 janv. 2027) et compare avec les vrais ordres. Tests hors ligne : `test_sante.py`.

## Robot : Trésor fin de mois (paper, actif depuis le 2 janv. 2027)

`bot_tresor.py` : achat de TMF (obligations du Trésor à 20 ans et plus, x3) à la clôture quand il reste 5 séances dans le mois, vente à la dernière clôture.
Un sixième du compte (`EXPO` = 0,5x d'exposition). Aucun signal de marché, seul le calendrier compte. Un achat ou une vente manqués sont rattrapés à la clôture suivante.
Simulation 2011-2026, robot complet : de +29,7 à +31,8 %/an, perte max de 14,0 à 13,4 %. Il aurait coûté 3,5 points en 2026, et l'effet n'existait pas avant 1990
(détails : branche `etude-20`, `etudes_30dec/RESULTATS_2janv.md`). Pour le couper : `TRESOR_ACTIF = False` dans `lanceur.py`.
Tests hors ligne : `test_tresor.py`. Il refuse aussi de tourner si `PAPER_TRADING=false`.

## App de suivi pour iPhone

`docs/` contient une app web (compte, courbe, régime, stratégies, ordres, alertes). Lecture seule : aucune clé dedans, elle ne peut passer aucun ordre.
`suivi.py` prépare les données (`regime.py` pour le régime), `lanceur.py` les publie sur la branche `donnees` toutes les 5 minutes en séance, toutes les
heures sinon. Elles sont publiques, comme le dépôt : à revoir avant tout passage en argent réel.
`notif.py` envoie les notifications (problèmes, perf du mois, ordres). La clé d'envoi est dérivée de la clé Alpaca : si celle-ci change, il faut les réactiver
dans l'app. Tests hors ligne : `test_app.py`.

## Automatisation

`lanceur.py` (workflow « Robots paper ») attend la bonne heure de New York et lance chaque robot. GitHub oubliant souvent ses
déclenchements planifiés, chaque exécution lance la suivante, jour et nuit ; la planification ne sert qu'à relancer la chaîne si elle casse.
Il ne démarre que si le dépôt est public (les minutes y sont gratuites). Les clés restent dans les secrets.
Pour tout arrêter : Actions → « Robots paper » → menu « … » → Disable workflow.

**Alertes.** Ordre refusé, rendez-vous manqué, VIX illisible, plantage, position anormale après la clôture : une issue
« Alerte robots <date> » s'ouvre toute seule. Essai : Run workflow → `test-alerte`. Tests hors ligne : `test_alertes.py`.

## Robot : stratégie « base » (paper trading par défaut)

`bot_base.py` exécute 40 % Dual Momentum sectoriel (sans marge) + 40 % tendance à levier SSO/QLD + 10 % or + 10 % obligations d'État.
Depuis le 30 déc. 2026, deux filtres lus en fin de semaine réduisent SSO et QLD, chacun de moitié : HYG sous sa moyenne 200 jours
(crédit risqué en baisse), VWO en baisse sur 126 séances (pays émergents). Réglages : `RESERVE`, `CREDIT`, `EMERGENTS` dans
`base_strategy.py`. Tests hors ligne : `test_base.py`.
Il ne traite qu'en fin de mois, ou en fin de semaine si la tendance change ; les autres jours il ne fait rien.

1. Copie `.env.example` en `.env` et mets-y tes clés **Paper** Alpaca.
2. Vérifie sans rien envoyer : `python bot_base.py --dry-run --force` (pendant l'ouverture de Wall Street).
3. Premier lancement, entrée en position : `python bot_base.py --force`.
4. Ensuite, une exécution par jour de bourse : `python bot_base.py` (ou le workflow GitHub Actions).

La marge est désactivée (`DM_LEVERAGE = 1.0` dans `base_strategy.py`) : l'exposition totale ne dépasse jamais 100 %.
Pour la réactiver, mets `DM_LEVERAGE = 1.5` (Alpaca exige alors au moins 2 000 $ de capital).
L'ancien `bot.py` (stratégie RSI(2), écartée) n'est plus utilisé.

## Règles de l'ancienne stratégie RSI(2)

- Entrée : clôture > SMA200 et RSI(2) < 10
- Sortie : clôture > SMA5 ou clôture < SMA200
- 4 slots de 25 %, 2 % de cash tampon, le reste en BIL
