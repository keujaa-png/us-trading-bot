# Stratégies trouvées en ligne (2 janvier 2027)

Référence : version en ligne (zone au VWAP, VIXY filtré à 50 j), +29,7 %/an, perte max 14,0 %, 2011-2026. Règles fixées avant les résultats.

| Piste | Source | Résultat dans le robot | Verdict |
|---|---|---|---|
| **Momentum du Trésor 2 ans (9 et 12 mois), futures ZT, 3x** | Quantpedia, mars 2026 | **+32,8 %/an, perte 13,1 %** | **retenue, IBKR seulement** |
| Tendance de 31 secteurs | Zarattini et Antonacci | +24,6 %, perte 17,1 % | rejetée |
| Actions au plus haut historique, stop 10 ATR | Zarattini, Pagani, Wilcox, 2025 | seule : +7,4 %/an, perte 53 %, alpha -2,3 % | rejetée |
| Alpha rapide (attendre une pause avant l'ordre) | Concretum, 2026, règles reconstruites | -0,2 pt/an sur la zone QQQ, -0,5 sur SPY | rejetée |
| Volatility Edge (SVXY 20 %) | Concretum, 2025 | +28,8 %, perte 19,7 % | rejetée |
| Émergents contre US | Quantpedia, 2026 | +19,3 % (prend la marge de la zone) | rejetée |
| Momentum multi-actifs et vente du plus faible | QuantConnect, 2026 | +21,6 % | rejetée |
| Secteurs la nuit | Risks, 2026 | +17,9 % | rejetée |

Trésor 2 ans, mise à l'épreuve : toutes les durées de 9 à 24 mois gagnent (1 à 6 mois : non) ; 2000-2010 Sharpe 0,96 ; vrai contrat ZT +2,8 pts ; frais x5 +2,7 ; hasard 3 % ; rejoué 15,6 % contre 16,2 %.
Gain concentré : 2022 (+22 points) et 2020 (+13) ; sans 2022, +1,9 pt/an. Avec IEF chez Alpaca : perdant (marge et crédit).
IBKR complet (zone et soir en futures + Trésor 2 ans) : +36,1 %/an, perte 13,6 %.
Attendre 5 minutes avant chaque ordre de la zone coûte 2,5 points/an : la vitesse d'exécution compte.
