# Famille « apprentissage » : règles écrites AVANT tout résultat (2 janv. 2027)

## Règles communes
- Réentraînement : premier jour de chaque année Y, fenêtre croissante (sauf mention), lignes d'entraînement t telles que t + h + 5 jours < 1er janvier Y (purge). Prévisions sur toute l'année Y.
- Standardisation (moyenne, écart-type) apprise sur la fenêtre d'entraînement seulement, bornée à ±3 ; caractéristique manquante = 0 après standardisation (= moyenne).
- Cible : gain au-dessus du cash sur h jours / (agitation 63 j × racine h), connue à t, bornée à ±4.
- Signal de « timing pur » : s = clip((prévision − moyenne) / écart-type, −2, +2), moyenne et écart-type = ceux des prévisions sur la fenêtre d'entraînement. Donc PAS de position longue permanente : on juge le savoir-faire, pas la prime des actions. Lissage : moyenne des h derniers signaux.
- Position : poche(y, s, f, cible .05, coût 1 pb, pret 0,2 %/an) par actif, puis panier() (5 % d'agitation).
- Retards : FRED quotidien = 2 séances ; mensuel (CPI, chômage, BAA mensuel) = 50 jours après le 1er du mois de référence ; Shiller = 95 jours. NFCI écarté : toute la série est réestimée chaque semaine (fuite du futur).
- Chaînes longues pour l'entraînement : S&P (^GSPC 1950+), Nasdaq (^IXIC 1971+), Trésor 10 ans synthétique (DGS10 1962+), or (GC=F 2000-04 puis GLD), dollar (DX-Y.NYB 1971+). Jugement sur SPY, QQQ, IEF, GLD, UUP.
- Hyperparamètres choisis UNE fois avant 2011 (indices, Sharpe hors échantillon 1975-2010) ou sur les 49 secteurs French (hors échantillon 1946-2006). Petites grilles ci-dessous. Puis un seul passage 2011-2026.

## Caractéristiques A (séries temporelles, ~28)
Propres à l'actif : rendements 5, 21, 63, 126, 252 j / (vol63·√n) ; écart à la moyenne 200 j / vol ; log vol21/vol252 ; log vol63 ; recul depuis le plus haut 252 j / vol.
Communes : pente 10 ans − 3 mois ; variations du 10 ans sur 21, 63, 252 j ; variation du 3 mois sur 126 j ; BAA − 10 ans (niveau, variation 63 j) ; inflation sur 12 mois et sa variation sur 6 mois ; variation 12 mois du chômage ; 1/CAPE ; log VIX (1990+) ; VIX − vol21 ; rendements S&P 21 et 252 j ; rendement du 10 ans 21 j ; dollar 63 j ; pétrole 63 j ; corrélation actions-obligations 126 j.

## A. Prévision temporelle (5 actifs)
Raison commune : primes de risque variables (les vendeurs pressés en crise paient), sous-réaction lente aux nouvelles (tendance), inertie des banques centrales.
1. RIDGE h=21. lambda/n dans {0.01, 0.1, 1, 10}, choisi une fois sur la moyenne des trois horizons avant 2011, le même pour 1, 2, 3.
2. RIDGE h=5.
3. RIDGE h=1.
4. ELASTIC NET h=21, l1_ratio 0,5, alpha dans {0.003, 0.01, 0.03} choisi avant 2011.
5. ARBRES BOOSTÉS h=21, un modèle pour les 5 actifs empilés, lignes tous les 5 jours ; configuration choisie avant 2011 parmi (prof. 1, 300 arbres, pas .03), (prof. 2, 150, .03), (prof. 3, 100, .03) ; feuilles ≥ 200 lignes.
6. COMBINAISON Rapach-Strauss-Zhou : S&P, h=21, une régression à une variable par caractéristique, prévisions moyennées à poids égaux. Aucun réglage.
7. COMPLEXITÉ Kelly-Malamud-Zhou : S&P mensuel, 15 variables (communes mensuelles + rendement retardé) standardisées par leur écart-type passé, caractéristiques aléatoires sin/cos gamma=2, P=6000, fenêtre 12 mois, ridge z=1000, 20 tirages moyennés. Réglages de l'article.
8. K VOISINS (« régimes », Man Group 2025) : 7 variables (S&P, pente, pétrole, cuivre→or+pétrole si absent, 3 mois, volatilité, corrélation actions-obligations), variation 12 mois / écart-type 10 ans passé, bornée ±3 ; distance euclidienne ; 15 % des mois passés les plus proches, en excluant les 36 derniers ; prévision = gain moyen du mois suivant ces mois-là moins moyenne de tous les mois. 5 actifs. Aucun réglage.
9. MOYENNE DES MODÈLES 1, 2, 3, 4, 5, 8 (signaux à poids égaux). Aucun réglage.

## B. Classement croisé (fin de mois sauf mention)
Raison : lenteur des fonds à changer de secteur, attention limitée, excès à court terme payé par les vendeurs pressés.
Caractéristiques en rangs croisés [−.5 ; .5], manquant = 0 : momentum 252-21, 126-21, 21 j, 5 j, retournement 756-252, vol63, vol252, bêta 252, plus gros jour du mois, écart au plus haut 252 j, même mois des 5 années passées, asymétrie 252 j, écart à la moyenne 200 j. Cible : rang croisé du gain du mois suivant. k ≈ un cinquième.
10. SECTEURS RIDGE : entraîné sur les 49 secteurs French depuis 1926 (retard de 2 mois), appliqué aux 32 ETF de secteurs américains, 6 contre 6. lambda/n dans {0.001, 0.01, 0.1, 1} et fenêtre {croissante, 20 ans} choisis sur French 1946-2006.
11. SECTEURS ARBRES : pareil, HistGB, (prof. 2, 100 arbres, .05), (prof. 3, 100, .05), (prof. 4, 200, .03) ; même fenêtre que 10.
12. PAYS RIDGE : 32 ETF pays, entraîné sur eux-mêmes (1996+), même lambda que 10, 6 contre 6, coût 3 pb.
13. CLASSES D'ACTIFS RIDGE : 25 ETF, chacun ramené à 10 % d'agitation, entraîné sur les chaînes longues, même lambda que 10, 6 contre 6.
14. AVANCE-RETARD entre secteurs, LASSO puis moindres carrés (Rapach-Strauss-Tu-Zhou 2019) : le gain du mois de chaque secteur prédit par ceux du mois passé de tous les secteurs ; 24 couples French↔ETF ; entraîné sur French 1960+ ; 5 contre 5. Critère AICc, aucun réglage.
15. SECTEURS RIDGE HEBDO : mêmes caractéristiques plus gain du dernier jour, h=5 j, revu chaque fin de semaine ; lambda de 10, fenêtre 20 ans (les retards de cotation d'avant 1980 n'existent plus).

## C. Régimes et volatilité
Raison : l'agitation est prévisible (grappes), le rendement moyen ne monte pas autant que le risque.
16. MARKOV CACHÉ 2 états gaussiens, S&P quotidien 1950+, EM réestimé chaque année, probabilité FILTRÉE. Quand P(agité) > 0,5 : S&P vendu et 10 ans acheté (= écart avec rester investi) ; sinon rien.
17. MODÈLE À SAUTS (Shu-Yu-Mulvey 2024) : 2 états, pénalité 50, écart-type baissier (demi-vie 10 j) et Sortino (20, 60 j), 3000 jours glissants ; même position que 16.
18. HAR : taille de 6 positions longues (SPY QQQ EFA TLT IEF GLD, 10 % d'agitation visée chacune) selon la volatilité prévue à 5 j par log-HAR (étendue haut-bas 1, 5, 21, 63 j, rendement 5 j, log VIX) au lieu des 63 derniers jours. Gain = différence des deux versions, tailles moyennes égalisées sur le passé.
19. GJR-GARCH(1,1) : pareil, volatilité prévue par GARCH réestimé chaque année.
20. TAILLE DU ROBOT ENTIER selon la volatilité prévue à 21 j (HAR sur le robot + VIX) : m = clip(vol moyenne passée / vol prévue, .5, 1.5), ramené à 1 en moyenne sur le passé. Gain = (m − 1) × robot − 5 pb par unité de m échangée.

## D. Méta-modèle sur les 7 stratégies du robot
Raison : chaque stratégie a des milieux favorables (tendance, agitation, hausse des taux). m entre 0,5 et 1,5 ; gain = (m − 1) × stratégie − 2 pb × |changement de m| × f.
21. RIDGE par stratégie, h=21 : m = 1 + 0,5·clip(z, −1, 1), z lissé 21 j. Caractéristiques : gains 21, 63, 252 j de la stratégie, son agitation, et les variables communes. lambda de 1.
22. ARBRES BOOSTÉS, 7 stratégies empilées avec leur numéro ; configuration de 5.
23. VOLATILITÉ PRÉVUE par stratégie (log-vol 21 j par ridge sur ses vol 5/21/63/252 et log VIX) : m = clip(vol moyenne / vol prévue, .5, 1.5) ramené à 1 en moyenne passée.

## E. Réseau sur tendance
24. DMN (Lim-Zohren-Roberts 2019) : rendements normalisés 1, 21, 63, 126, 252 j et 3 MACD (8/24, 16/48, 32/96) → position tanh, perte = −Sharpe, coût 2 pb ; numpy, 5 graines moyennées, réentraîné tous les ans ; architecture {linéaire, 5 neurones, 20 neurones} choisie sur French 1946-2006 ; appliqué à 25 ETF (classes d'actifs, chaînes longues). Position = la tanh MOINS sa moyenne d'entraînement ? NON : gardée telle quelle comme dans l'article, mais le rapport donne aussi le gain sans le bêta au S&P et aux obligations.

## Contrôles prévus (hors journal, comptés à part)
- Dates des caractéristiques mélangées (1, 5, 10, 11, 21, 24) : doit tomber à zéro.
- Un jour de retard de plus sur toutes les idées.
- Retenue ou presque : réglages voisins, sans les 5 meilleurs jours, année par année, bêta retiré.

# Deuxième vague (écrite après les résultats de la première, avant tout calcul de ces idées)
Constats de la première vague : prévoir le rendement des 5 actifs échoue ; le classement croisé gagne un peu (Sharpe ~0,3) mais creuse la perte ; réduire la taille quand la volatilité prévue monte COÛTE (idées 20 et 23), avant 2011 aussi.
25. MÉTA « MARKOWITZ CONDITIONNEL » : par stratégie, régression croissante du gain à 21 j sur la volatilité prévue (idée 23) : E = a + b·v. Taille ∝ E⁺/v², bornée [.5 ; 1.5], ramenée à 1 en moyenne passée. Le signe est appris, pas imposé. Raison : les stratégies de flux sont payées davantage quand ça bouge. 2 pb par unité de m.
26. ZONE selon la volatilité du Nasdaq prévue pour le LENDEMAIN (HAR h=1 sur QQQ + VIX) : m = clip(v prévue / moyenne passée, .5, 1.5) ramené à 1. Raison publiée (Gao et coll. 2018 ; Zarattini 2024) : l'élan intraday est plus fort les jours agités (couverture des vendeurs d'options).
27. FLUX : zone, soir, pensions, m ∝ volatilité du S&P prévue à 5 j (HAR), bornes et coût comme 26. ATTENTION : c'est le miroir de l'idée 23, donc en partie inspirée par son résultat ; à pénaliser dans l'avis.
28. MOYENNE DES SIX CLASSEMENTS CROISÉS (10 à 15), poids égaux, sans en retirer un seul, ramenée à 5 %.
29. SECTEURS RIDGE SANS BÊTA : comme 10 mais rendements résiduels (moins bêta 252 j × moyenne des secteurs) pour momentum, retournement, plus haut et cible ; positions à volatilité égale ; bêta restant couvert par SPY. lambda et fenêtre de 10. Raison : momentum résiduel (Blitz-Huij-Martens), moins de paris de marché cachés.
30. EXPERTS PONDÉRÉS (Hedge, Freund-Schapire) sur les 7 stratégies : poids ∝ exp(η × somme des gains / agitation 252 j), η = √(8·ln 7 / 2520), oubli de 2520 j ; m = 7 × poids borné [.5 ; 1.5].
31. RÉGRESSION À SIGNES IMPOSÉS, 5 actifs, h=21 : moindres carrés non négatifs après avoir orienté chaque variable selon la théorie (tendance +, pente +, ep +, crédit +, vix +, vrp +, inflation −, d21/d63/d252 du taux − , chômage + ; pour l'obligation : tendance +, pente +, vrp −, infl −, d252 + ; dollar : d63 + ; or : d252 −, infl + ). Variables sans signe théorique retirées.
32. PRIME DU VIX PRÉVUE (Cheng 2019) sur VIXY : prévision du VIX à 21 j par log-HAR (VIX 1, 5, 21, 63 j ; vol réalisée 5, 21) ; prime = VIX 3 mois interpolé à 1 mois − prévision ; position = −clip(prime / écart-type passé, −2, 2), coût 3 pb, emprunt 4 %/an.
Huit idées, pas de troisième vague.
