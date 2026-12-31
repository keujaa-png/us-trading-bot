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

# Zone de bruit : optimisation (31 décembre 2026)

- Coût réel d'un ordre (1 299 ordres de 2018 à 2026, prix acheteur/vendeur 8 s après le contrôle) : 0,98 pb d'exposition (erreur 0,13), soit l'hypothèse de 1 pb ; 0,21 pb en 2026. Backtest à l'équilibre vers 2,5 pb.
- Horaire : contrôler à 10h00, 10h30... est l'horaire le plus favorable. Sur 2016-2026, à 1 pb et exposition 1x : +7,8 %/an, contre +4,8 et +4,1 si on décale de 10 ou 20 min (moyenne +5,6).
- « Contrôle toutes les 60 min » (+9,5 % contre +7,7 %) : en partie un hasard d'horaire (+9,3, +4,2, +7,3, +4,4 selon le décalage ; en 2011-2015 la moyenne est plus faible que toutes les 30 min).
- « Sortie au VWAP seul » (A) : mieux aux trois décalages sur 2016-2026 (+7,0 contre +5,6), pareil en 2011-2015 (+4,0 contre +4,3), mieux sur le S&P 500 depuis 2016 (+1,9 contre +0,5).
- Robot complet 2011-2026 : actuel +27,8 %/an, perte 14,0 % ; A +29,2 %, 14,0 % (2011-18 +0,1, 2019-26 +2,8) ; frais doublés : +23,2 % / 17,4 % contre +20,9 % / 16,8 %. B +28,0 %, C +28,2 %. Sans zone : +17,9 %, 19,6 %.
- Avril-juin 2026 : elan.py, elan2.py. Aucune poche d'élan retenue.
