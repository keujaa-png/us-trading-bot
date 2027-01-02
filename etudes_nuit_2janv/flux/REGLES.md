# Flux forcés et prévisibles — règles écrites AVANT tout résultat (2 janv. 2027)

Avant d'écrire ceci : seulement des contrôles de données (dates, prix faux, heures de clôture). Aucun gain de stratégie calculé.

## Conventions communes, une fois pour toutes
- Signal à la clôture t, gain à partir de t+1. R-k = k-ième séance avant la fin du mois (R-1 = la dernière), S-k = k-ième séance du mois.
- Taille : règle active plus d'un quart du temps, `poche` à 5 % ; règle active moins souvent, `poche` à 10 % pendant qu'elle est active (taille maximale x2 dans les deux cas).
- Plusieurs marchés, actif tous les mois : `panier` (5 %). Plusieurs marchés, une ou deux fois par an : moyenne de N poches à 10 % x racine(N).
- Frais : 1 pb (gros ETF, devises), 3 pb (ETF de matières premières, pays, secteurs moins liquides) + 1 %/an d'emprunt pour les écarts, 10 pb (fonds fermés).
- Devises : ETF FXE FXY FXB FXF FXC FXA (clôture New York). Les « =X » de Yahoo sont datés un jour trop tard par rapport aux ETF (contrôlé) : inutilisables pour un signal de prix.

## Première vague (25)
1. **Change fin de mois, actions US** (Melvin-Prins). Les fonds étrangers couverts contre le dollar doivent vendre du dollar après un mois de hausse US, acheter après une baisse ; ils acceptent de payer parce que leur mandat fixe le taux de couverture au fixing de fin de mois. Règle : à R-4, signe du gain de SPY depuis la fin du mois précédent ; + = long des 6 devises contre dollar, - = vente, pendant les 3 dernières séances.
2. **Change fin de mois, actions relatives** (règle d'origine de l'article). Devise du pays dont la bourse (monnaie locale) a battu le S&P dans le mois : vendue ; l'inverse : achetée. Mêmes 3 séances. Indices : ^STOXX50E ^N225 ^FTSE ^SSMI ^GSPTSE ^AXJO contre ^GSPC, séance t-1 pour les indices étrangers et US.
3. **Retour du change après la fin de mois**. La pression s'efface ensuite. Règle : l'inverse de la position de la règle 2 pendant S-1 à S-3.
4. **Change fin de mois, gros mouvements seulement** : règle 1 quand le gain de SPY dans le mois dépasse 3 % en valeur absolue.
5. **Yen de fin de trimestre, caisses de retraite japonaises** (GPIF et imitateurs, poids fixes) : si SPY (en yens) a monté depuis le début du trimestre, elles vendent de l'étranger et rachètent du yen. A R-6 de mars, juin, septembre, décembre : long FXY si SPY/FXY a monté, vente sinon ; 5 dernières séances.
6. **Exercice japonais** : rapatriement avant les comptes du 31 mars et du 30 septembre, sorties d'argent neuf en avril et octobre. Long FXY les 10 dernières séances de mars et septembre, vente les 15 premières d'avril et octobre.
7. **Saison des dividendes en devises** : les actionnaires étrangers convertissent les dividendes reçus. Vente FXF du 10 mars au 30 avril, FXE du 1er au 31 mai, FXY du 15 juin au 5 juillet et du 25 novembre au 10 décembre.
8. **Banque de Norvège, sens du flux** : elle annonce le dernier jour ouvré du mois (10 h) combien de couronnes elle achètera ou vendra chaque jour du mois suivant, quel que soit le prix. Règle : pendant tout le mois, long NOK/SEK si elle achète des couronnes, vente si elle en vend, rien à 0. Prix : Fed (midi New York) DEXSDUS/DEXNOUS.
9. **Banque de Norvège, changement du flux** : long NOK/SEK le mois où le montant annoncé est plus favorable à la couronne que le mois précédent, vente s'il l'est moins, rien si inchangé. (Révisions en cours de mois ignorées ; le tableau donne le montant du début de mois ou l'ajusté : voir limite.)
10. **Rééquilibrage 60/40 hors Amérique** : Australie (STW/IAF), Royaume-Uni (ISF/IGLT), zone euro (EXW1/EXX6), Suisse (CSSMI/CSBGC0). A R-6, actions moins obligations depuis la fin du mois précédent : si positif, vente actions et achat obligations pendant les 5 dernières séances ; sinon l'inverse. Deux jambes à risque égal.
11. **Rééquilibrage entre régions** : les fonds mondiaux à poids fixes vendent la région qui a gagné. A R-6, SPY moins EFA (et SPY moins EEM) dans le mois : position contre le gagnant, 5 dernières séances.
12. **Fonds indiciels japonais** : avant la date de détachement de fin mars et fin septembre ils achètent des contrats pour réinvestir les dividendes ; les 8 et 10 juillet les ETF vendent pour payer leurs distributions. Long EWJ-EFA de R-7 à R-3 en mars et septembre, vente EWJ-EFA du 1er au 10 juillet.
13. **Changement d'échéance des indices de matières premières** (Mou) : les indices vendent l'échéance proche et achètent la suivante du 5e au 9e jour ouvré. Long échéances lointaines, vente proche : USL-USO, UNL-UNG, USCI-GSG, de S-1 à S-9.
14. **Repondération annuelle BCOM/GSCI** : en janvier, du 5e au 9e jour ouvré, vente de ce qui a monté l'an passé. GLD SLV USO UNG CORN WEAT SOYB CPER CANE DBB : S-1 à S-9 de janvier, long sous la médiane du gain de l'année passée, vente au-dessus.
15. **Fonds à volatilité cible, gros jour qui sort de la fenêtre** : leur calcul sur 21 séances baisse mécaniquement quand une grosse séance en sort ; ils rachètent à date connue. Si vol(16 dernières séances)/vol(21 dernières) < 0,85 à la clôture t : long SPY la séance suivante.
16. **Obligations municipales, saison** : remboursements et coupons de juin, juillet, janvier réinvestis ; ventes pour payer l'impôt en mars-avril. MUB contre 0,6 IEF : long du 1er juin au 31 juillet et du 15 décembre au 31 janvier, vente du 1er mars au 15 avril.
17. **CTA, suite du flux** : leurs niveaux sont publics et ils étalent l'ordre sur quelques jours. Note = moyenne des signes (prix - moyenne 50, 100, 200 séances) ; position = signe du changement de la note sur 3 séances. SPY EFA EEM TLT IEF GLD SLV USO DBA FXE FXY HYG.
18. **ETF à levier, trop-plein de fin de séance** : ils achètent après la hausse et vendent après la baisse à la clôture ; on prend l'inverse le lendemain. |gain| > 2 fois l'agitation des 63 séances d'avant : position inverse pendant 1 séance. SMH GDX UNG XBI XLF IWM QQQ USO, depuis 2009.
19. **Dividendes versés, réinvestis** (Hartzmark-Solomon, AER 2025) : les jours où les entreprises versent le plus, l'argent revient en actions ; dates connues des semaines avant. Calendrier de 90 gros payeurs (vraies dates 2021-26 ; avant, même jour du mois, estimé). Long SPY les séances dont le versement est dans le 1/5 le plus haut des 250 dernières.
20. **Fonds fermés municipaux, vente fiscale** (Starks-Yong-Zheng) : les particuliers vendent leurs perdants en décembre, rebond en janvier. NVG NEA NAD NZF MYI VKQ NXP IQI MQY VMO moins MUB, des 8 dernières séances de décembre à fin janvier.
21. **Ventes fiscales des fonds communs** (exercice clos le 31 octobre) : les 5 secteurs les plus faibles de l'année au 31 octobre parmi 20 ETF, moins la moyenne des 20, en novembre.
22. **Fin d'exercice australien** : EWA-EFA, vente les 10 dernières séances de juin, achat les 15 premières de juillet.
23. **Reconstitution du Russell 2000** : l'indice achète ce qui a déjà monté et garde jusqu'au bout ce qui tombe. Long IJR, vente IWM, du 1er juin au 31 juillet.
24. **Rachats d'actions** : les entreprises s'arrêtent avant leurs résultats. Long SPY du 25 du premier mois au 14 du dernier mois du trimestre, vente le reste du temps.
25. **Anges déchus** : les fonds « investment grade » doivent vendre une obligation dégradée. Long ANGL, vente HYG, en continu.

## Deuxième vague (9, écrite après les résultats de la première et avant tout résultat de celle-ci)
Première vague : aucune retenue. Rien n'est retouché ; idées nouvelles seulement.

G1. **Réserves de change à poids fixes** : les banques centrales (12 000 Md$) ramènent leurs devises à leur poids en fin de mois, donc vendent celle qui a monté. A R-6, pour FXE FXY FXB FXF FXC FXA : position contre le gain du mois, 5 dernières séances. `panier`.
G2. **Fonds multi-actifs à poids fixes** : vente de ce qui a le plus monté, achat de ce qui a le moins monté parmi GLD DBC VNQ EFA EEM IWM HYG (sans SPY ni Trésor, déjà dans le robot). Note = gain du mois / agitation 63 séances ; à R-6, vente au-dessus de la médiane, achat au-dessous, 5 dernières séances. `panier`, 2 pb.
G3. **Indices équipondérés et plafonnés** : remis à poids le 3e vendredi de mars, juin, septembre, décembre ; ils vendent les gagnants du trimestre. Parmi les 20 ETF de la règle 21 : achat des 5 plus faibles, vente des 5 plus forts depuis la remise à poids précédente (lu 5 séances avant), pendant les 5 séances qui finissent ce vendredi. `poche` 10 %, 3 pb + 1 %.
G4. **Ventes fiscales des particuliers sur leurs actifs favoris** : PCEF PFF AMLP BIZD IWC GDXJ, chacun couvert en SPY (bêta 126 séances, connu la veille), des 8 dernières séances de décembre à fin janvier. Moyenne des poches, 5 pb + 1 %.
G5. **Fonds fermés municipaux vendus dans la panique** : particuliers vendeurs, décote qui se referme (Pontiff). Panier de la règle 20 moins bêta (252 séances) x MUB ; somme sur 63 séances divisée par son écart-type de 252 : achat sous -1, sortie au-dessus de 0. Pas de vente. `poche` 5 %, 10 pb + 1 %.
G6. **Vagues d'émissions d'entreprises** : janvier, mai et après la fête du Travail (septembre), les acheteurs exigent un rabais. Vente LQD couverte en IEF (bêta 126) pendant S-1 à S-10 de janvier et de mai, et les 10 séances après la fête du Travail. `poche` 10 %, 2 pb + 1 %.
G7. **Fins d'année fiscale étrangères** : Corée (seuil d'impôt sur les gros porteurs fin décembre) EWY-EEM, Inde (31 mars) EPI-EEM, Royaume-Uni (5 avril) EWU-EFA, Afrique du Sud (fin février) EZA-EEM. Vente les 10 séances avant, achat les 15 séances après (Corée : vente de R-10 à R-4 de décembre, achat de R-2 à S-10 de janvier). Moyenne des poches, 3 pb + 1 %.
G8. **Couverture de convexité des prêts immobiliers** : quand les taux bougent fort, les détenteurs de MBS doivent vendre (ou racheter) de la durée dans le même sens. Gain de IEF sur 5 séances > 1,5 fois son agitation normale : même sens pendant 5 séances. `poche` 5 %.
G9. **Fin de mois Italie et France** : allongement des indices obligataires, comme aux US, au Canada, en Australie ; contrats FBTP et FOAT négociables. Long pendant les 5 dernières séances du mois. ETF européens sur Yahoo (Italie, France). `panier`, 2 pb.

Précision G9, avant tout résultat : aucun ETF France sur Yahoo ; remplacé par MTD.PA (obligations d'Etat zone euro 7-10 ans, 2009+, surtout France, Italie, Allemagne, Espagne). Italie = IITB.MI (2012+).
