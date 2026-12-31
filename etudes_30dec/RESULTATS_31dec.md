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

# Macro et autres stratégies (31 décembre 2026), référence avec la sortie au VWAP

```
réunions de la Fed 127 | dures (2 ans +0,05 pt ou plus) 18 | souples (-0,05 ou moins) 23
EN LIGNE +29.2% perte -14.0% S 1.50 | 2000-10 +14.2% -43%
A. 3e filtre : Dollar sous sa moyenne 200 j                              +27.8% (-1.3) perte -12.3% (+1.7) S 1.50 | -2.0 -0.5 | 2000-10 +1.3 p +11 | 2022 +6 2026 -1 
A. 3e filtre : Dollar : pas de hausse > 4 % en 3 mois (« moon »)         +28.8% (-0.3) perte -14.0% (-0.0) S 1.49 | -0.4 -0.3 | 2000-10 +0.7 p +6 | 2022 -0 2026 -0 
A. 3e filtre : Taux 2 ans sous sa moyenne 200 j                          +28.8% (-0.4) perte -14.0% (-0.0) S 1.54 | -0.2 -0.6 | 2000-10 +0.7 p +5 | 2022 +7 2026 -3 
A. 3e filtre : Taux 2 ans : pas de hausse > 0,5 pt en 3 mois             +29.7% (+0.5) perte -14.0% (-0.0) S 1.52 | -0.2 +1.4 | 2000-10 +0.5 p +0 | 2022 +4 2026 +3 
A. 3e filtre : Dernière Fed pas dure                                     +28.4% (-0.7) perte -14.0% (-0.0) S 1.48 | -0.6 -0.9 | 2000-10 +0.0 p +0 | 2022 +1 2026 -3 
A. 3e filtre : Bilan de la Fed pas en baisse sur 3 mois                  +28.5% (-0.6) perte -14.7% (-0.8) S 1.53 | -0.3 -1.0 | 2000-10 -1.3 p +0 | 2022 +1 2026 -0 
A. 3e filtre : Liquidité nette pas en baisse sur 3 mois                  +30.1% (+0.9) perte -14.0% (-0.0) S 1.59 | +1.0 +0.8 | 2000-10 -0.9 p +0 | 2022 +4 2026 +2 
A. 3e filtre : Taux réel 10 ans : pas de hausse > 0,4 pt en 3 mois       +29.3% (+0.1) perte -14.0% (+0.0) S 1.51 | +0.1 +0.2 | 2000-10 +0.3 p +0 | 2022 +0 2026 +3 
A. 3e filtre : Courbe des taux pas inversée                              +28.7% (-0.4) perte -12.9% (+1.1) S 1.51 | -0.0 -0.9 | 2000-10 +0.2 p +3 | 2022 +1 2026 -0 
A. 3e filtre : Chômage pas en hausse                                     +27.8% (-1.4) perte -14.0% (-0.0) S 1.48 | -0.4 -2.5 | 2000-10 -0.2 p +3 | 2022 -0 2026 +1 
A. Tous les filtres macro ensemble (majorité de 10)                      +29.2% (+0.1) perte -14.0% (-0.0) S 1.51 | -0.1 +0.3 | 2000-10 -0.1 p +0 | 2022 +1 2026 +3 
B. Levier x3 quand : Fed imprime (bilan > +2 % en 3 mois)                +30.6% (+1.4) perte -18.4% (-4.4) S 1.48 | +1.3 +1.6 | 2000-10 +0.9 p +0 | 2022 +0 2026 +1 
B. Levier x3 quand : Dernière Fed souple                                 +30.1% (+0.9) perte -14.0% (-0.0) S 1.49 | +0.5 +1.3 | 2000-10 +0.0 p +0 | 2022 +0 2026 -2 
B. Levier x3 quand : Dollar ET taux 2 ans sous leur moyenne 200 j        +29.9% (+0.7) perte -13.8% (+0.2) S 1.45 | -0.8 +2.5 | 2000-10 +1.4 p -0 | 2022 -0 2026 -3 
B. Levier x3 quand : Liquidité nette en hausse > 2 % en 3 mois           +31.6% (+2.5) perte -18.4% (-4.4) S 1.50 | +1.9 +3.1 | 2000-10 +0.6 p +0 | 2022 -0 2026 +6 
C. Réserve : obligations seulement si taux 2 ans sous sa moyenne         +28.9% (-0.2) perte -14.0% (+0.0) S 1.49 | -0.6 +0.2 | 2000-10 -0.4 p -0 | 2022 +2 2026 +1 
C. Réserve : or seulement si dollar sous sa moyenne                      +28.9% (-0.2) perte -13.8% (+0.2) S 1.50 | +0.3 -0.8 | 2000-10 -0.7 p -0 | 2022 +0 2026 +3 
C. Réserve : or seulement si taux réel ne bondit pas                     +29.0% (-0.1) perte -14.0% (+0.0) S 1.50 | -0.0 -0.3 | 2000-10 -0.2 p +0 | 2022 -0 2026 +0 
D. Pas de zone le jour de la Fed                                         +29.1% (-0.1) perte -15.1% (-1.1) S 1.50 | +0.2 -0.5 | 2000-10 +0.0 p +0 | 2022 -4 2026 -2 
D. Pas de zone le jour de l'emploi (1er vendredi)                        +27.0% (-2.1) perte -15.7% (-1.7) S 1.42 | -2.1 -2.2 | 2000-10 +0.5 p +0 | 2022 -1 2026 -1 
D. Pas d'achat du soir la veille de la Fed                               +28.3% (-0.8) perte -14.0% (-0.0) S 1.47 | -0.7 -0.9 | 2000-10 +0.0 p +0 | 2022 -2 2026 -2 
D. Pas d'achat du soir la veille de l'emploi                             +29.6% (+0.4) perte -14.0% (+0.0) S 1.52 | +0.6 +0.2 | 2000-10 -0.6 p +0 | 2022 +0 2026 -3 
D. Pas d'achat du soir après une Fed dure                                +28.3% (-0.8) perte -14.0% (-0.0) S 1.48 | -0.5 -1.2 | 2000-10 +0.0 p +0 | 2022 -1 2026 -7 
E. Dual Momentum classé 0 jours avant la fin du mois                     +29.2% (+0.0) perte -14.0% (+0.0) S 1.50 | +0.0 +0.0 | 2000-10 +0.0 p +0 | 2022 +0 2026 +0 
E. Dual Momentum classé 5 jours avant la fin du mois                     +29.5% (+0.4) perte -14.9% (-0.9) S 1.52 | +0.1 +0.7 | 2000-10 -0.2 p -2 | 2022 +0 2026 -4 
E. Dual Momentum classé 10 jours avant la fin du mois                    +28.7% (-0.5) perte -15.4% (-1.4) S 1.48 | +0.3 -1.4 | 2000-10 -0.5 p +2 | 2022 -1 2026 -5 
E. Dual Momentum classé 15 jours avant la fin du mois                    +28.4% (-0.7) perte -14.9% (-1.0) S 1.46 | -0.7 -0.8 | 2000-10 -1.4 p -0 | 2022 -2 2026 -6 
E. Dual Momentum en 4 quarts, un par semaine                             +29.0% (-0.2) perte -14.8% (-0.8) S 1.49 | -0.1 -0.3 | 2000-10 -0.4 p -0 | 2022 -1 2026 -4 
E. Secteurs pesés selon l'inverse de leur agitation                      +29.0% (-0.1) perte -13.8% (+0.2) S 1.50 | +0.3 -0.6 | 2000-10 -0.1 p +0 | 2022 -4 2026 +0 
E. Soir : 1,5x si QQQ finit dans les 10 % du bas                         +29.7% (+0.5) perte -16.9% (-2.9) S 1.46 | +0.0 +1.0 | 2000-10 +0.8 p -0 | 2022 -5 2026 +9 
E. Soir : 0,5x si le S&P est sous sa moyenne 200 j                       +28.8% (-0.4) perte -13.0% (+1.0) S 1.52 | +0.2 -1.1 | 2000-10 +0.5 p +6 | 2022 -1 2026 -6 
E. Soir : 1,5x si le S&P est sous sa moyenne 200 j                       +29.4% (+0.3) perte -17.0% (-3.0) S 1.45 | -0.4 +1.1 | 2000-10 -0.7 p -6 | 2022 +0 2026 +6 
E. VIXY : seulement si alerte 2 jours de suite                           +28.6% (-0.6) perte -17.9% (-3.9) S 1.47 | -0.7 -0.4 | 2000-10 +0.0 p +0 | 2022 -3 2026 +4 
E. VIXY : seulement 5 premiers jours de l'alerte                         +28.0% (-1.2) perte -16.9% (-3.0) S 1.44 | -0.8 -1.6 | 2000-10 +0.0 p +0 | 2022 +0 2026 +1 
E. VIXY : seulement si VIX monte sur 5 jours                             +30.0% (+0.8) perte -14.0% (+0.0) S 1.53 | -0.4 +2.2 | 2000-10 +0.0 p +0 | 2022 +0 2026 +3 
(contrôle : même calcul, sans changement)                                +29.2% (+0.0) perte -14.0% (+0.0) S 1.50 | +0.0 +0.0 | 2000-10 +0.0 p +0 | 2022 +0 2026 +0 
```

Liquidité nette (63 séances) : placebo battu, mais fenêtres de 42, 105 et 126 séances sans gain régulier : non retenue.

# Plus de gain à perte max égale (31 décembre 2026)

Constat : les jours où la zone trade, elle vise 1,83x en moyenne et n'obtient que 1,28x (bridée 82 % des jours par la marge d'Alpaca).

| Version | 2011-26 | Moitiés | Perte max | 5 pires | Rejoué (médiane / 1 fois sur 20) |
|---|---|---|---|---|---|
| En ligne | +29,2 % | | 14,0 % | 12,9 % | 16,3 % / 21,8 % |
| Levier en UPRO + TQQQ à 17 % (Alpaca, marge réelle d'UPRO : 100 %) | +30,6 % | +1,2 +1,7 | 13,8 % | 12,9 % | 16,4 % / 22,0 % |
| UPRO 17 % + QLD 25 % (Alpaca) | +29,6 % | +0,4 +0,6 | 14,1 % | 13,0 % | 16,4 % / 21,9 % |
| SSO 25 % + TQQQ 17 % (Alpaca) | +30,1 % | +0,9 +1,1 | 14,1 % | 12,9 % | 16,3 % / 21,9 % |
| Zone et soir en futures (IBKR) | +32,4 % | +2,8 +3,7 | 14,0 % | 13,1 % | 17,0 % / 22,9 % |

Rejetés : suivi de tendance multi-marchés (ETF ou futures), réserve à levier, taille selon agitation, selon perte en cours ou selon gain/risque, autres répartitions entre stratégies, liquidité nette sur 6 fenêtres.

Marge des futures : à 8 % du nominal, le compte n'est jamais dépassé (95 % au plus) ; à 15 %, il le serait 33 % des jours.

# Marchés en dents de scie (31 décembre 2026)

2016 en ligne, points : base +12,1 (comme le S&P 500), zone -4,8, VIXY -3,4, soir -2,6.
Critère : +2 pt/an au moins en moyenne sur 2011, 2015, 2016, rien de perdu les autres années, perte max pas pire. 15 règles : aucune ne passe telle quelle.

| Version | 2011-26 | 2011 / 2015 / 2016 | Perte max 2011-26 | 2007-10 |
|---|---|---|---|---|
| En ligne | +29,2 % | +25 / +7 / 0 % | 14,0 % | +29,0 %/an, perte 19 % |
| VIXY seulement si S&P sous sa moyenne 50 j | +29,7 % (+0,4 ; +0,7) | +28 / +7 / +1 % | 14,0 % | pareil |
| + 25 % de S&P 20 jours après la fin d'une alerte VIX | +31,0 % (+1,9 ; +1,7) | +26 / +9 / +2 % | 14,0 % | +26,4 %/an, perte 23 % |

# Réduire les grosses baisses (31 décembre 2026), référence avec le filtre VIXY à 50 j

Cause des 14 plus grosses baisses : la base à levier dans toutes, l'achat du soir dans presque toutes (-8,4 points en 2025, -6,1 en février 2020).

| Version | 2011-26 | Perte max | 5 pires | 2007-10 | Rejoué (médiane / 1 fois sur 20) |
|---|---|---|---|---|---|
| En ligne | +29,7 % | 14,0 % | 12,9 % | 18,9 % | 16,1 % / 21,7 % |
| A. moitié du levier vendue le jour où l'alerte VIX est confirmée | +30,0 % | 12,9 % | 12,5 % | 18,8 % | 16,3 % / 21,6 % |
| G. A + levier x0,85 + soir à 0,75x | +28,3 % | 11,6 % | 11,2 % | 17,3 % | 14,5 % / 19,5 % |
| H. A + levier x0,75 + soir à 0,75x | +27,9 % | 11,6 % | 11,0 % | 16,5 % | 14,0 % / 19,1 % |
| G en futures (IBKR) | +30,8 % | 14,0 % | 12,1 % | 16,4 % | 15,6 % / 21,8 % |
