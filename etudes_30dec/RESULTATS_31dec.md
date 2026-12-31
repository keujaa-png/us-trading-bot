# Recherche du 31 décembre 2026 : rien de retenu

Règles et critères fixés avant les résultats (en tête de chaque script).

| Piste | Script | Résultat | Verdict |
|---|---|---|---|
| Zone de bruit DAX + FTSE + Nikkei (panier jugé en premier) | backtest_monde.py | +3,0 %/an brut, -1,6 % à 1 pb par ordre, -6,0 % à 2 pb | rejeté |
| Zone, 7 marchés étrangers | backtest_monde.py | -1,8 %/an à 1 pb ; seul le Hang Seng est positif (+1,6 %), négatif à 2 pb (-2,3 %) | rejeté |
| Achat du soir, 7 marchés étrangers | backtest_monde.py | -0,2 %/an à 1 pb | rejeté |
| Portage crypto | backtest_portage.py | depuis mi-2023 : 3,3 %/an contre 4,5 % pour BIL | rejeté |
| Fortes réactions à rythme trimestriel (substitut des résultats) | backtest_actions.py | +5,2 %/an, perte 68 % | rejeté |
| 10 plus fortes des 50 plus échangées | backtest_actions.py | +9,8 %/an, perte 54 % | rejeté |
| 20 plus proches du plus haut d'un an | backtest_actions.py | +3,6 %/an, perte 24 % | rejeté |
| 10 plus forts reculs de la semaine | backtest_actions.py | -9,2 %/an, perte 78 % | rejeté |
| Achats de dirigeants, dates de résultats officielles | backtest_dirigeants.py | la SEC et Harvard Dataverse refusent l'accès automatique (403) | non testé |

Témoins : S&P 500 +14,4 %/an, Nasdaq 100 +19,9 %/an sur 2017-2026.
Témoin de la zone sur le Nasdaq 100 (2011-2026, sans levier) : +11,3 %/an brut, +6,6 % à 1 pb par ordre, +2,1 % à 2 pb. Le gain brut est de 5,1 pb par aller-retour : l'avantage disparaît vers 2,5 pb par ordre.
