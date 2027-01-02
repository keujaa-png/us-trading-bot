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

# Suite du 2 janvier : futures, devises, matières premières, calendrier du Trésor

Scripts `futures.py` à `futures7.py`. Règles et critères écrits avant les résultats (environ 23 règles, puis les voisins). Référence 2011-26 : +29,7 %/an, perte max 14,0 %, 2007-10 18,9 %.

## Retenu : Trésor américain en fin de mois
Acheter le Trésor long (20 ans et plus) à la clôture 6 séances avant la fin du mois et vendre à la dernière clôture (5 séances détenues). Variante : vendre aussi à découvert les 5 premières séances.
- Seul, achat et vente (TLT 50 %), Sharpe : 2003-10 +0,79, 2011-18 +0,93, 2019-26 +0,66 ; t = 3,9. Tous les voisins (3 à 7 séances) positifs. Dates décalées : pic à 0/+2 jours, négatif ailleurs.
- Obligation reconstituée depuis les taux (FRED) : positif depuis 1990, NÉGATIF de 1962 à 1989. Documenté par Hartley et Schwarz (2019), cause supposée : rééquilibrage des indices obligataires.
- Alpaca, TMF seul à 16,7 % du portefeuille : +31,8 %, perte 13,4 %, 2007-10 19,0 %, histoires rejouées 18,0 / 25,5 (référence 18,9 / 26,6). Un jour de décalage : +0,9 à +1,0. Frais 0,20 % : +1,3. 2026 : -3,5 points.
- Alpaca, TMF puis TMV : +32,9 %, perte 13,1 %, mais 22,1 % en 2007-10.
- IBKR (Nasdaq en futures + Trésor 2 ans + fin de mois achat et vente 30 %) : +39,3 %, perte 13,1 %, 2007-10 18,0 %, rejouées 18,2 / 25,3. À 50 % : +41,5 %, perte 14,1 %, 2007-10 19,2 %.

## En réserve : adjudications du Trésor (10 et 30 ans)
Vendre 5 séances avant, acheter 5 après. Positif sur les trois périodes, mais n'ajoute que 0,9 point une fois la fin de mois en place, et la perte max monte à 14,5 %.

## Rejetés
Gaz et pétrole (vendre le contrat proche, acheter le lointain) : beau sur les ETF depuis 2011, mais Sharpe 0,17 et -0,25 sur les vrais contrats 1994-2009, et jusqu'à 10 % de perte en une semaine. Saison des matières premières, or selon or et Trésor, or en tendance, devises (tendance et portage), réaction à la Fed, obligations après un mois positif, VIXM sur RSI, expiration du pétrole, Nasdaq contre petites valeurs, émergents et monde contre US, sortie du levier après une clôture très haute (-4 points).

# Recherche académique pour la version IBKR (2 janvier, suite)

Scripts `science.py` à `science4.py`, `marge_tmf.py`. Référence IBKR codée (Nasdaq en futures + Trésor 2 ans 3x + fin de mois 30 %) : +39,3 %, perte 13,1 %, 2007-10 18,0 %.
Correction Alpaca : TMF est bloqué à 100 %, pas 75 %. Robot Alpaca avec le Trésor fin de mois : +31,3 % (2011-26), +31,5 % (2012-26), perte 13,3 %.

## Retenus
- Rééquilibrage des fonds 60/40 (Harvey, Mazzoleni, Melone, NBER 33554, 1997-mars 2023) : S&P contre Trésor 10 ans, moyenne du signal seuil et du signal calendrier. Sharpe 1,09 (2002-10), 1,32 (2011-18), 1,13 (2019-mars 2023), mais 0,15 d'avril 2023 à fin 2026, hors échantillon et après publication. Tout le gain disparaît avec un jour de retard.
- Fin de mois au Canada (10 ans, CGB) et en Australie (10 ans, XT) : taux officiels, t = 3,8 (2001-26) et 3,2 (2013-26). Canada corrélé à 0,77 avec la règle US.
## Écartés
Allemagne (ETF longs : Sharpe 0,69, mais taux officiels à 10 ans : t = 0,0), Japon (0,5), Royaume-Uni (1,8). Veille et jour de Fed, veille de jour férié, retour à la moyenne entre indices US.
## Combinaison
Rééquilibrage 0,5 + Canada 60 % + Australie 60 % : +50,0 %/an, perte 13,1 %, Sharpe 2,02, 2007-10 18,7 %, rejouées 17,8 / 24,4, frais x3 +47,0 %. Gains des poches en futures divisés par deux : +40,8 %, perte 15,9 %.

# Viser 100 %/an (2 janvier, suite)
`backtest_autres.py` (14 marchés, 2016-26) : zone de bruit et dernière demi-heure (Baltussen et al. 2021). À 2 pb, aucun marché ne passe (Sharpe > 0,4 sur les deux périodes) hors QQQ, déjà utilisé ; SMH le plus proche (0,11 puis 0,57). Dernière demi-heure négative après frais presque partout.
`soirs.py` : achat du soir sur 44 ETF, 88 essais, 7 passent (DBB, GDX, SOYB, VIXM, WEAT x2, QQQ), aucun groupe cohérent, marchés peu liquides : compatible avec le hasard, non retenu.
`cent.py` : version IBKR + 2 nouvelles, multipliée par k. x1 : +50 %, perte 13 % ; x1,5 : +79 %, 20 % ; x2 : +111 %, 26 % (2007-10 : 35 % ; rejouées 34 / 45 %). Gains futures divisés par deux, x2 : +86 %, 34 % (38 / 50 %).

## x2 à certains moments seulement (`moments.py`)

21 règles écrites avant les résultats, connues la veille au soir, sur la version IBKR complète (x1 : +50,0 %/an, perte max 13,1 %, 2011-2026).
À perte max égale, aucune ne bat un levier constant. La meilleure (x2 quand le robot est calme) : +76,9 %, perte 19,4 %, contre +77,6 % à levier constant x1,48. VIX sous 15 : +60,9 %, perte 32,3 %. VIX au-dessus de 25 : +61,1 %, perte 24,2 %. Rien de retenu.

## Classes d'actifs jamais regardées (`classes.py`, `classes2.py`)

35 règles écrites avant les résultats, ajoutées à la version IBKR complète (+50,0 %/an, perte 13,1 %), à 5 % d'agitation chacune. Un bug de taille (entrée bloquée sur les actifs très agités) a été corrigé entre les deux passages.
- Bitcoin, tendance 63 séances : +5,7 pts/an, perte 13,2 %. Toutes les durées de 10 à 252 séances gagnent, hasard 2 %. Mais Sharpe 1,99 (2014-17), 0,60, 1,48, puis 0,29 (2022-23) et 0,17 (2024-26) : depuis 2022, +1,1 pt/an. Garder le bitcoin à même agitation fait pareil (+5,8). Non ajouté, à décider par Jack.
- Yen et franc quand VIX > VIX 3 mois : +1,8 pt sur les taux de change, mais -0,3 pt avec les vrais ETF (FXY, FXF) : rejeté.
- Plus de gain mais plus de perte : vente de puts S&P (+3,2 pts, perte 18,2 %), convertibles (+3,0, 16,1 %). Moins bien qu'un levier x1,25 (+14 pts, 16,5 %).
- Rejetés : crédit risqué, dette émergente, prêts bancaires, privilégiées, anges déchus, municipales, hypothécaires, TIPS, immobilier, fusions-acquisitions, argent, platine, palladium, agriculture, uranium, carbone, fonds de tendance, BTAL, couvertures de change de fin de mois, dette chinoise, ether.

## Quand couper une stratégie (`edge.py`, `seuils.py`)

Couper une stratégie dès que son gain sur 1 an est négatif, puis la remettre : +38,9 %/an et perte 17,8 %, contre +50,0 % et 13,1 % sans rien couper. Sur 2 ans : +43,3 %, 15,9 %. Sur 3 ans : +48,3 %, 13,1 %.
Seuils de `sante.py` (main) : orange au 5e centile des histoires rejouées, rouge au même centile sur 3 ans avec un gain divisé par deux.

# Matières premières en fin de cycle et stagflation (2 janv. 2027, questions de Jack)
Scripts `commos.py`, `commos2.py`, `commos3.py`, `stag.py`, `stag2.py`. Données : ETF, AQR (contrats réels depuis 1877), Ken French, Fed de Saint-Louis.
- 87 règles (DBC, pétrole, métaux, énergie contre S&P, 12 matières une par une) avec signaux de fin de cycle : aucune retenue. Sur contrats réels 1955-2025, « le marché attend des hausses » ne change rien (+4,6 pts/an allumé, +4,8 éteint) ; l'indice au comptant laissait croire le contraire.
- Seule la tendance marche (+6,9 pts/an quand le panier monte sur 12 mois, +0,3 sinon), mais ajoutée au robot : +0,5 pt/an et perte max de 13,1 à 16,0 %. Dual Momentum prend déjà énergie, matériaux et or.
- Stagflation, partie rejouable (Dual Momentum, tendance x2, or, Trésor, Trésor 2 ans ; environ un tiers du gain actuel) : 1966-82 +16,1 %/an, perte 35 % (actions +7,5 %, 48 % ; inflation 6,8 %). 1973-74 +12,1 %/an (sans or : -0,2 %). 1977-81 +7,8 %/an pour 10,0 % d'inflation. Fin de mois : -0,8 pt/an.
- Point faible : Trésor 2 ans à taille fixe 3x en 1981 (agitation x5). Plafond à 8 % d'agitation : perte 1977-81 de 35 à 26 %, coût 0,2 pt/an sur 2011-26. Proposé à Jack, pas encore en place.

# Autres pays si les États-Unis ne montent plus (2 janv. 2027, question de Jack)
Scripts `monde.py`, `monde2.py`, `monde3.py`. 19 ETF de pays cotés à New York, puis pays de Ken French (1975-2025, mensuel).
- Le robot ne dépend pas d'une hausse US : 2011-26, +54 %/an les jours où S&P et Nasdaq sont sous leur moyenne 200 j (13 % du temps), +38 %/an quand les deux montent.
- 12 règles (relais vers 1 ou 3 pays dès que les US passent sous leur moyenne, pays ajoutés à Dual Momentum en permanence, poche de pays, fort contre faible, tendance) : aucune retenue. Relais : +0,9 à +1,8 pt/an mais perte max de 13 à 15-20 %. Pays en permanence : -3,3 pt/an sur 2011-26.
- Bascule « secteurs + pays dans Dual Momentum seulement si le monde (EFA et EEM) bat le S&P sur 3 ans » : 0,0 pt/an sur 2011-26 (éteinte 97 % du temps), +1,7 pt/an sur 2000-10 et +5,1 sur 2003-07 (partie rejouable). Hors échantillon, Dual Momentum seul : 1978-89 +22,9 %/an contre +13,7 % (perte 37 % contre 27 %), 1990-2002 +9,2 % contre +11,7 %, 1978-2025 +13,9 % contre +12,0 %. Ne passe pas le critère de +1 pt/an sur 2011-26 : c'est une assurance. Proposée à Jack, pas en place. Éteinte au 28 déc. 2026.
