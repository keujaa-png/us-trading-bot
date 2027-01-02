# Règles COT (écrites le 2 janv. 2027, AVANT tout calcul de gain)

## Conventions communes
- Source : API publique CFTC, contrats seuls. ancien format (1986+) : NC = non-commerciaux, CM = commerciaux, NR = petits porteurs. Format financier (2006-06+) : DL = dealers, AM = gérants, LF = fonds à levier. Format détaillé (2006-06+) : MM = managed money.
- Toutes les positions sont en net / intérêt ouvert (donc insensibles à la taille du contrat). Indices : mini + gros contrat convertis en équivalents mini ; Russell : ICE + CME convertis en dollars par point.
- Un seul relevé par semaine (le premier, quand la CFTC passe à deux par semaine le 16 déc. 2026).
- Publication = relevé du mardi + 3 jours (vendredi 15h30), sauf retards officiels : 2013 (relevés du 1er au 22 oct. supposés connus le 8 nov.), 2018-19 (calendrier de rattrapage 1er fév. - 8 mars), 2023 (ION), 2025 (calendrier du 9 déc. 2025).
- MARGE : le signal est daté de la clôture de la séance SUIVANT la publication (lundi), le gain commence mardi. Cela couvre aussi les publications du lundi les semaines fériées.
- P3(x) = rang de la dernière valeur dans les 156 derniers relevés (3 ans, minimum 104), de 0 à 100. 3 ans = valeur classique (Briese, Wang).
- M52(x) = moyenne des 52 derniers relevés.
- Mise à l'échelle : `poche` / `panier` du juge (5 % d'agitation). Classements : poids 1/k x 10 % / agitation 63 j de chaque titre (plafond 4), puis `panier`.
- Prix : vrais ETF, dividendes compris, moins le cash.
  ACT = SPY QQQ IWM ; OBL = SHY IEI IEF TLT ; DEV = FXE FXY FXB FXF FXC FXA ; MP = GLD SLV PPLT PALL CPER USO UNG UGA CORN WEAT SOYB CANE ; TOUT = les 25.
- Frais : ACT, OBL 1 pb ; DEV 2 pb + 0,5 %/an ; MP 3 pb + 1 %/an.

## Première vague (25 règles, un essai chacune)

### Matières premières
- M1 Pression de couverture, fort contre faible (Basu-Miffre 2013). Les producteurs paient pour se couvrir ; ils continueront car c'est leur métier. Score = rang de M52(longs NC/(longs+courts)) moins rang de M52(longs CM/(longs+courts)). 3 meilleurs contre 3 pires, chaque fin de mois.
- M2 Prime de liquidité (Kang-Rouwenhorst-Tang 2020). Les spéculateurs pressés paient la contrepartie. Q = variation d'une semaine du net NC / intérêt ouvert précédent. Achat des 3 plus vendus, vente des 3 plus achetés, refait à chaque relevé.
- M3 Encombrement (Kang-Rouwenhorst-Tang 2021). Score = - (NC - moyenne 156) / écart-type 156. 3 contre 3, chaque fin de mois.
- M4 Intérêt ouvert (Hong-Yogo 2012), matières premières. Croissance sur 52 semaines de l'intérêt ouvert (log, moyenne de 4 semaines contre les mêmes un an avant), moyenne des 12 marchés MP. DBC : long si > 0, court si < 0.
- M5 Intérêt ouvert (Hong-Yogo), obligations. Même signal, sur IEF, sens inverse (activité forte = inflation = obligations en baisse).
- M6 Extrêmes des fonds (managed money) pris à contre-pied. P3(MM) > 90 : court ; < 10 : long ; sinon rien. 12 marchés.
- M7 Concentration des gros vendeurs. Score = M52(part nette des 4 plus gros vendeurs - des 4 plus gros acheteurs) : quelques gros couvreurs paient plus cher. 3 contre 3, chaque fin de mois.
- M8 Débouclage forcé. Si la variation hebdo de l'intérêt ouvert est dans les 10 % les plus basses des 52 dernières : position = - signe(variation du prix pendant la semaine du relevé), gardée 2 relevés. 12 marchés.

### Actions
- A1 VIX : peur ou insouciance des spéculateurs. P3(NC sur VIX) > 80 : long SPY ; < 20 : court SPY.
- A2 Suivre les dealers sur indices (Hazelkorn-Moskowitz-Vasudevan : la demande de levier des clients annonce de faibles gains). P3(DL) > 80 : long ; < 20 : court. ACT.
- A3 Réduction brutale des gérants : variation hebdo du net AM / intérêt ouvert dans les 10 % les plus basses des 52 dernières : long 2 relevés. ACT.
- A4 Désaccord gérants - fonds à levier : P3(AM - LF) > 80 : court ; < 20 : long. ACT.
- A5 Pression spéculative entre indices (Fernandez-Perez, Fuertes, Miffre 2020). Score = M52((longs-courts)/(longs+courts) NC) ; 1 meilleur contre 1 pire parmi SPY QQQ IWM DIA, chaque fin de mois.

### Taux
- T1 Piazzesi-Swanson 2008 : les banques paient pour se couvrir contre la baisse des taux... mesuré par le net NC sur fed funds. Signe de la moyenne de 4 relevés -> SHY long / court (taille maxi 4, comme un contrat 2 ans).
- T2 Suivre les dealers sur le Trésor : P3(DL) > 80 long, < 20 court. OBL.
- T3 Gérants trop investis en durée, à contre-pied : P3(AM) > 80 court, < 20 long. OBL.

### Devises
- D1 Pression spéculative (Fernandez-Perez, Fuertes, Miffre 2020) : score comme A5, 2 contre 2 parmi 6, chaque fin de mois.
- D2 Positions encombrées (Brunnermeier-Nagel-Pedersen 2008) à contre-pied : P3(NC) > 90 court, < 10 long. 6 devises.

### Tous marchés
- X1 Prime de liquidité chacun pour soi : Q dans les 20 % les plus hautes des 52 dernières : court ; 20 % les plus basses : long ; 1 relevé. TOUT.
- X2 Tendance 12 mois (signe de la hausse du prix sur 252 séances au-dessus du cash) coupée si les spéculateurs y sont déjà entassés (P3(NC) > 80 pour une tendance haussière, < 20 pour une baissière). TOUT.
- X3 Indice COT (Briese) : P3(CM) >= 90 long, <= 10 court, gardé jusqu'au retour à 50. TOUT.
- X4 Contre les petits porteurs : P3(NR) > 90 court, < 10 long. TOUT.
- X5 Délaissés contre encombrés, toutes classes : score = - P3(NC), 5 contre 5, chaque fin de mois. TOUT.
- X6 Tendance 12 mois confirmée par l'argent frais : gardée seulement si l'intérêt ouvert croît sur 52 semaines. TOUT.
- X7 Appétit pour le risque des spéculateurs : moyenne de P3(NC) sur AUD CAD cuivre pétrole S&P Nasdaq et de 100-P3(NC) sur yen franc or VIX Trésor 10 ans. P3 de cette moyenne > 80 : court SPY ; < 20 : long SPY.

## Attente avant calcul
Avec le juge (Sharpe > 0,2 sur chaque moitié), une règle sans valeur passe environ 1 fois sur 15 à 20 : 1 à 2 fausses gagnantes attendues sur 25 essais. Toute retenue sera confrontée à des signaux décalés au hasard.

# Deuxième et dernière vague (écrite après l'échec des 25 premières, avant tout calcul sur celles-ci). Aucune retouche des règles de la première vague.
- W1 Vrais producteurs seulement (format détaillé, Producer/Merchant, sans les swap dealers qui brouillent l'ancien « commercial »). Score = - M52((longs-courts)/(longs+courts)) : plus les producteurs sont courts, plus on est payé. 3 contre 3, MP, fin de mois.
- W2 Pression des écarts de calendrier (Y. Gong, « speculative spread pressure » : annonce de faibles gains). Score = - M52(positions NC en écart / intérêt ouvert). 3 contre 3, MP, fin de mois.
- W3 Flux de risque (Cheng-Kirilenko-Xiong 2015) : quand le VIX bondit, les fonds vendent les matières premières aux couvreurs à prix bradé. Si variation du VIX sur la semaine du relevé dans les 20 % les plus hautes des 52 ET variation du net MM dans les 20 % les plus basses : long 4 relevés. MP.
- W4 Débouclage du « basis trade » : si la variation sur 4 semaines du net LF / intérêt ouvert est dans les 10 % les plus hautes des 156 derniers relevés (rachats forcés de contrats, ventes de vrais titres) : long 4 relevés. IEI IEF TLT (SHY exclu : l'agitation n'y paie pas).
- W5 Intérêt ouvert des devises (Hong-Yogo 2012 : hausse = devises étrangères en hausse contre dollar). Croissance 52 semaines moyenne des 6 devises > 0 : long les 6 ; < 0 : court les 6.
- W6 Flux des gérants contre petits porteurs en devises (Menkhoff-Sarno-Schmeling-Schrimpf 2016 : les gérants sont informés, les particuliers non). Score = variation 4 semaines de AM net/OI moins variation 4 semaines des petits porteurs (format financier). 2 contre 2, DEV, fin de mois.
- W7 Mouvement de prix contre la foule : signe du gain sur 65 séances, gardé seulement si le net NC a bougé en sens inverse sur 13 relevés (les spéculateurs devront revenir). TOUT.
- W8 Afflux de participants : score = - croissance sur 52 relevés du nombre de gros intervenants déclarés (moyenne 4 relevés). Marché à la mode = cher. 5 contre 5, TOUT, fin de mois.
- W9 Demande de levier entre indices (Hazelkorn-Moskowitz-Vasudevan, version classement) : score = écart du net DL / OI à sa moyenne 52, en écarts-types 52 ; 1 contre 1 parmi SPY QQQ IWM DIA, fin de mois.
- W10 Portage financé en yen trop chargé : P3(NC yen) < 10 : court SPY ; > 90 : long SPY.
