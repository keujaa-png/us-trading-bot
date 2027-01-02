# Dossier bourses : flux forcés à heure connue sur les indices hors États-Unis
Règles écrites le 2 janv. 2027 AVANT tout calcul de gain. Seuls contrôles faits avant : heure des fichiers, couverture horaire, niveau contre l'indice officiel.

## Données (contrôles faits)
- Minute histdata, recalée en UTC (heure de New York jusqu'à fin 2018, puis Londres - 5 h). Vérifié chaque année : sauts à 9h00 Tokyo, 9h15 et 9h30 Hong Kong, 8h00 et 9h00 Francfort, y compris dans les semaines où l'heure d'été diffère.
- PIÈGE TROUVÉ : le fichier GRXEUR (« DAX ») contient l'Euro Stoxx 50 du 15 juin 2020 au 1er déc. 2023 (niveau 3 000-4 400 au lieu de 12 000-16 000). Série « continent » = DAX, puis Euro Stoxx, puis DAX ; aucun trade à cheval sur les deux changements. L'heure d'expiration suit l'indice réellement dans le fichier.
- ETXEUR s'arrête en fév. 2019 côté site (pas de fichier ensuite) : pas utilisé seul.
- Hong Kong et Japon : le fichier suit le contrat à terme (écart à l'indice dû aux dividendes, sauts aux changements d'échéance et aux détachements). Donc toute position gardée la NUIT est annulée si l'écart au comptant saute de plus de 40 pb entre les deux clôtures qui l'encadrent.
- Jours ouvrés locaux : dates de l'indice officiel. 24 et 31 décembre écartés partout (séances courtes), sauf au Japon.

## Conventions
- P(T) = dernière clôture minute avant T ; signal sur P(T), ordre à P(T + 1 min). Prix vieux de plus de 30 minutes : pas de trade.
- CLÔTURE locale : Tokyo 15h00, puis 15h30 depuis le 5 nov. 2024 ; Hong Kong 16h00 ; Sydney 16h00 (fixing 16h10) ; Paris/Francfort 17h30 (fixing 17h35) ; Londres 16h30 (16h35).
- « 1 é-t » = écart-type du même mouvement sur les 63 séances d'avant.
- Frais aller-retour : Nikkei max(2 pb ; 6 yens / prix), car l'écart minimal est de 5 yens ; HSI 2,5 pb ; SPI max(2 pb ; 1,2 point) ; DAX, CAC, FTSE 1,5 pb ; Euro Stoxx max(1,5 pb ; 1,1 point). x2 pour le test.
- Taille par marché : min(2 ; 5 % / (agitation annuelle de la fenêtre du trade sur 63 séances, connue la veille, x racine(p))), p fixé ci-dessous.
- Plusieurs marchés : blocs Japon, Hong Kong, Australie, Europe (Europe = moyenne de continent, CAC, FTSE) ; somme des n blocs / racine(n). Une règle = un essai, tous marchés ensemble.
- Gain daté de la date locale de sortie, reporté à la séance américaine suivante si besoin. Contrats à terme : gain en plus du cash. Change : seul le gain est en devise locale, l'effet est de l'ordre de gain x variation du change, ignoré.

## Première vague (18)
| n° | Idée | Qui est forcé, et pourquoi cela dure | Règle exacte | p |
|---|---|---|---|---|
| B01 | ETF à levier japonais, suivre | 1570 (x2) et 1357 (-x2) doivent acheter après une hausse, vendre après une baisse, avant la clôture | Depuis le 12 avril 2012 : si Nikkei depuis la clôture de la veille jusqu'à 30 min avant la clôture > 1,5 % en valeur absolue, suivre de là jusqu'à 10 min après la clôture (les contrats ferment 15 min après) | .15 |
| B02 | Idem, contrecoup | Le flux s'arrête, le prix revient | Si le mouvement clôture à clôture > 1,5 % : jouer contre, de clôture + 10 min à 9h15 la séance suivante | .15 |
| B03 | Achats d'ETF de la Banque du Japon | Elle achetait l'après-midi quand le marché baissait le matin. ACTEUR DISPARU en mars 2024 : test de mémoire, pas une candidate | Nikkei clôture veille -> 11h30 <= -0,5 % (<= -2 % d'avril 2021 au 18 mars 2024, rien ensuite) : acheter 12h31 -> clôture. Depuis le 15 déc. 2010 | .25 |
| B04 | Avant le règlement mensuel des options | Couverture des teneurs de marché, biais haussier avant règlement (Baltussen-Terstegge-Whelan sur le S&P, +18 pb) | Acheter de la clôture de la veille jusqu'au règlement : Nikkei 2e vendredi 9h01 ; SPI 3e jeudi 10h05 ; 3e vendredi : Euro Stoxx 11h55, DAX 13h00, CAC 15h50, FTSE 10h14 | .048 |
| B05 | Après le règlement | La pression s'arrête | Jouer contre le mouvement de B04, du règlement (Nikkei 9h16) à la clôture du jour. Hong Kong : règlement = moyenne de l'avant-dernier jour ouvré du mois, jouer contre ce jour-là pendant la séance suivante (9h31-16h) | .048 |
| B06 | Enchère de clôture européenne | Fonds indiciels obligés de traiter au fixing de 17h35 | Si 17h00 -> 17h35 Paris > 1 é-t : jouer contre 17h36 -> 19h00. Bloc Europe | .3 |
| B07 | Dernier jour du mois | Caisses de retraite et fonds à poids fixes : ils vendent les actions montées, achètent les baissées, au fixing du dernier jour | Dernier jour ouvré : sens contraire du gain du mois (jusqu'à 3 h avant la clôture), pendant les 3 dernières heures, fixing compris. 4 blocs | .048 |
| B08 | Lendemain de fin de mois | Le flux s'arrête | Position inverse de B07, de la clôture à la clôture suivante (Hong Kong : séance suivante 9h31-16h, à cause des échéances) | .048 |
| B09 | Dividendes japonais | Fonds indiciels qui rachètent des contrats pour réinvestir (1 000 Md¥ et plus) le dernier jour avec droit ; ETF qui vendent pour payer leurs distributions les 8 et 10 juillet (1 200 Md¥) | Dernier jour avec droit de mars et de septembre : acheter 12h31 -> clôture + 10 min. 8 et 10 juillet (ou jour ouvré d'avant) : vendre, mêmes heures | .016 |
| B10 | Pause de midi à Tokyo | Gros ordres de l'après-midi reçus à midi, couverts d'abord en contrats, exécutés tout l'après-midi | Si 11h30 -> 12h30 > 1 é-t : suivre 12h31 -> clôture (avant le 21 nov. 2011, pause dès 11h00) | .3 |
| B11 | Créations d'ETF américains sur pays étrangers | Les flux suivent le S&P ; le teneur de marché doit acheter ou vendre le panier local à la clôture locale suivante | Si S&P 9h30 -> 16h > 1 é-t : suivre pendant la dernière heure de la séance locale suivante, fixing compris. 4 blocs | .3 |
| B12 | Certificats à barrière de Hong Kong (CBBC) | Un trou de nuit désactive d'un coup, à 9h30, tous les contrats dont la barrière est dans le trou ; l'émetteur doit solder sa couverture | Si clôture veille -> 9h30 > 1 % : suivre 9h31 -> 10h00 | .3 |
| B13 | Idem, contrecoup | Le débouclage est fini | Même jour : jouer contre 10h01 -> 12h00 | .3 |
| B14 | Appels de marge japonais | Les courtiers liquident d'office les particuliers à la 2e ouverture après la chute | Si clôture à clôture <= -3 % le jour t : acheter t+2 9h31 -> clôture | .03 |
| B15 | Retour de fête locale | Les investisseurs locaux n'ont pas pu traiter alors que le monde bougeait ; leurs ordres passent en un jour | Première séance après au moins un jour de semaine fermé localement et ouvert à New York : sens du mouvement clôture d'avant -> 30 min après l'ouverture, suivre jusqu'à la clôture. 4 blocs | .04 |
| B16 | Dividendes européens | Fonds à dividendes réinvestis, qui rachètent au fixing pendant la saison | Acheter 16h30 -> 17h35 Paris du 15 avril au 5 juin. Continent et CAC | .14 |
| B17 | Dernière demi-heure américaine, contrecoup au Nikkei | Le rééquilibrage des ETF à levier US pousse le S&P, le Nikkei suit la nuit, puis se corrige | Si S&P 15h30 -> 16h > 1 é-t : jouer contre sur le Nikkei (contrat CME en yens) de 16h05 New York à 9h15 Tokyo | .25 |
| B18 | Cotisations retraite australiennes | Versement légal trimestriel le 28 janv., avril, juil., oct. (30 Md A$), investi dans les jours suivants. Fini en juillet 2026 (versement à chaque paie) | Acheter le SPI à la clôture du 28 (ou jour ouvré suivant), vendre 5 séances plus tard | .08 |

## Écartées d'avance (aucun acteur forcé dont le sens soit connu d'avance)
Décisions de la BCE ; ouverture de Hong Kong « après New York » en général (écart d'ouverture déjà rejeté, seul le cas des barrières est testé) ; achats des baisses par les caisses de retraite japonaises et coréennes (pas d'heure, pas de date) ; révisions MSCI et Nikkei (sens différent par titre, rien de net sur l'indice) ; actions contre Bund en fin de mois version quotidienne (déjà fait par « flux » n° 10) ; gotobi sur le Nikkei (c'est le yen, déjà au robot).

## Contrôles fixés d'avance pour toute règle retenue ou presque
(a) un jour de retard et 5 minutes de retard ; (b) heures d'entrée et de sortie voisines, seuils voisins (deux de chaque côté) ; (c) contrat réel (Yahoo 60 minutes : NIY=F, ETF locaux) ; (d) corrélations ; (e) par année et par opération sur 2011-18, 2019-22, 2023-26 ; (f) sans les 5 meilleurs jours ; placebo : mêmes heures les autres jours.

# Correction technique (après la vague 1, sans toucher aux règles)
B07 et B08 : à Hong Kong, « 3 heures avant la clôture » tombe à 13h00, fin de la pause, donc le prix manquait et le marché était absent par erreur. Le signal se lit à 12h00 (dernier prix), l'ordre part à 13h01. Rejugé une fois.

# DEUXIÈME VAGUE (7 idées, écrite après les résultats de la première et avant tout calcul de celles-ci)
Constat vague 1 : le juge retient B09 (4 trades par an) et B15 ; dans B15, tout vient du Japon (+15, +11, +18 pb sur les trois périodes, rien les jours ordinaires), ce que je n'avais pas prévu. La deuxième vague sert d'abord à confirmer ou à tuer ces deux mécanismes sur des données jamais regardées.

| n° | Idée | Acteur | Règle exacte | p |
|---|---|---|---|---|
| C01 | Retour de fête au Japon seul | Investisseurs japonais (particuliers, fonds, 60 % des échanges hors étrangers) absents un jour de semaine alors que le monde a bougé | Jugement 2011-26 : B15 limité au Japon (déjà calculé comme contrôle, donc choisi après coup). VRAI TEST hors échantillon, critère fixé : Nikkei quotidien 1985-2010, signe du S&P 500 cumulé de la dernière séance US avant la fermeture jusqu'à la veille de la réouverture, jeu ouverture -> clôture de Tokyo ; le gain des retours de fête moins celui des jours ordinaires (même signe S&P de la veille) doit être positif avec t > 1,65. Même calcul sur l'ETF 1321 (enchères d'ouverture et de clôture réelles) 2001-2026 | .05 |
| C02 | Retour de fête à New York | Même mécanisme, autre marché : Américains absents un jour de semaine | S&P : première séance après au moins un jour de semaine fermé ; sens 16h00 d'avant -> 10h00 ; suivre 10h01 -> 15h59. Frais 0,6 pb | .035 |
| C03 | Retour des Chinois du continent à Hong Kong | Acheteurs par Stock Connect absents pendant la fête du continent, Hong Kong ouvert | Depuis le 17 nov. 2014 : première séance commune après au moins une séance de Hong Kong sans le continent ; sens du Hang Seng depuis la dernière clôture commune -> 10h00 ; suivre 10h01 -> 16h00 | .016 |
| C04 | Veille de fermeture japonaise | Particuliers en levier qui ne veulent ni payer ni porter un jour où ils ne peuvent pas vendre | Dernière séance avant au moins un jour de semaine fermé : vendre le Nikkei 12h31 -> clôture | .05 |
| C05 | Petites dates de dividendes japonais | Mêmes acteurs que B09, montants 5 fois plus petits. Attendu : même signe, effet plus faible (test de dose) | Acheter 12h31 -> clôture + 10 min le dernier jour avec droit de juin et de décembre ; vendre le 16 janvier, 16 juillet (ETF MAXIS), 9 février, 9 août (ETF iShares), ou séance d'avant | .024 |
| C06 | Dividendes versés, réinvestis | Fonds et caisses qui reçoivent l'argent et doivent rester investis (Hartzmark-Solomon) | Japon : acheter 9h01 -> clôture les 5 dernières séances de juin et les 5 premières de décembre ; Australie : 10h01 -> fixing les 5 dernières séances de mars et de septembre. 2 blocs | .04 |
| C07 | Début d'exercice japonais | Banques et assureurs qui réalisent leurs gains dès les premiers jours de l'exercice | Vendre le Nikkei 9h01 -> clôture les 3 premières séances d'avril et d'octobre | .024 |
