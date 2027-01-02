# Règles écrites AVANT tout résultat — matières premières vues par les données physiques (vague 1)

Commun à toutes : gains = ETF réels moins le cash (`x - CASH`), `poche` à 5 % d'agitation (sauf M20), frais par échange : énergie et métaux 3 pb, céréales et sucre 4 pb, XLE/XLU/XLP/XOP/FCG/raffineurs 2 pb par jambe (comptés 4 pb par paire), portage/emprunt 1 %/an sur toute position. Panier de plusieurs marchés = `panier`.
"Norme 5 ans" = moyenne de la même semaine sur les 5 années PRÉCÉDENTES (au moins 1 ; les stocks de gaz commencent en 2010). "Semaine finissant le vendredi W" : gaz publié le jeudi W+6, daté ici W+7 ; pétrole publié le mercredi W+5 (jeudi si férié), daté W+6. Signal daté à cette clôture, gain à partir de la séance suivante. Pas de seuil sauf mention : signal = +1 ou -1.

| n° | Idée | Qui perd, et pourquoi cela dure | Règle exacte |
|---|---|---|---|
| M01 | Gaz, niveau des stocks | Théorie du stockage (Gorton-Hayashi-Rouwenhorst) : stocks bas = les industriels paient pour se couvrir ; stocks hauts = l'acheteur passif d'UNG paie le portage | Stock sous la norme 5 ans : UNG +1 ; au-dessus : -1 |
| M02 | Gaz, surprise de la semaine, suite | Information digérée lentement par les particuliers d'UNG | Variation hebdo moins variation normale (5 ans) : plus basse = +1, plus haute = -1, tenu jusqu'au chiffre suivant |
| M03 | Gaz, équilibre corrigé de la météo | Le chiffre brut est lu par tous, l'équilibre offre-demande hors météo demande un calcul | Régression variation = a + b.degrés chauffage (gaz) + c.degrés climatisation sur 104 semaines passées (52 au moins), moyenne des 4 derniers écarts : négative = +1, positive = -1 |
| M04 | Gaz, révision de la prévision météo | Les opérateurs passent leurs ordres sur plusieurs jours | Prévision NOAA 7 jours du jour (en ligne à 10 h New York, donc avant la clôture) moins celle de la veille sur les 6 jours communs (chauffage gaz + climatisation) : au-delà de +1 écart-type (252 j) = +1, sous -1 = -1, sinon 0 ; tenu 1 jour |
| M05 | Gaz, prime de peur du froid/chaud | La météo revient à la normale, la peur est payée trop cher | Écart de la prévision 7 jours à la moyenne des 10 années passées (mêmes dates), divisé par son écart-type sur 252 j : > +1 = -1, < -1 = +1, sinon 0 |
| M06 | Producteurs de gaz contre pétrolières | Les actionnaires lisent les résultats, pas les stocks | FCG - XLE ; variation sur 4 semaines de l'écart à la norme 5 ans : baisse = +1, hausse = -1 |
| M07 | Pétrole, niveau des stocks | Comme M01 | Brut commercial US (WCESTUS1) sous la norme 5 ans : USO +1, sinon -1 |
| M08 | Pétrole, tendance des stocks totaux | Information diffusée lentement | Brut + produits hors réserve (WTESTUS1), écart à la norme 5 ans, variation sur 4 semaines : baisse = USO +1, hausse = -1 |
| M09 | Produits rares contre brut | Stocks de produits bas = raffineurs peu couverts, prime pour l'acheteur de produits | UGA - USO selon l'essence (WGTSTUS1) ; HO - CL (contrats, 3 jours autour de l'échéance retirés) selon le distillat (WDISTUS1) : sous la norme 5 ans = +1, sinon -1 ; panier |
| M10 | Cushing et WTI/Brent | Goulet physique au point de livraison | USO - BNO ; stocks de Cushing, écart à la norme 5 ans, variation 4 semaines : baisse = +1, hausse = -1 |
| M11 | Raffineurs et stocks de produits | Les actionnaires réagissent avec retard aux données physiques | Raffineurs (VLO, DINO, MPC, PSX, PBF, DK, CVI à parts égales) - XLE ; essence + distillat, écart à la norme, variation 4 semaines : baisse = +1, hausse = -1 |
| M12 | Marge de raffinage, retour à la moyenne | Les actionnaires extrapolent une marge haute | Raffineurs - XLE ; marge 3-2-1 (RB, HO, CL), z sur 252 j : > +1 = -1, < -1 = +1, sinon 0 |
| M13 | Producteurs de pétrole contre la bourse | Comme M11 | XOP - SPY avec le signal de M08 |
| M14 | Portage réel par deux ETF | Les acheteurs passifs du contrat proche paient le portage | Gain 63 j de UNL - UNG (gaz) et USL - USO (pétrole) : positif (portage négatif) = vendre UNG/USO, négatif = acheter ; panier |
| M15 | Stocks LME, tendance | Stocks qui baissent = demande réelle, visible mais peu suivie | Cuivre (CPER) : stock LME sur 63 j ; DBB : moyenne des variations log cuivre, alu, zinc : baisse = +1, hausse = -1, lendemain de publication ; panier |
| M16 | Tension du cuivre au comptant | Comptant plus cher que 3 mois = métal rare | (comptant - 3 mois)/comptant au LME, moyenne 20 j, au-dessus de sa moyenne 252 j : CPER +1, sinon -1 |
| M17 | Demande chinoise et cuivre | Les fonds occidentaux lisent peu le détail du PMI officiel | Nouvelles commandes - stocks de produits finis (PMI NBS), publié le dernier jour du mois, daté le 2e jour ouvré : au-dessus de sa moyenne 12 mois = CPER +1, sinon -1 |
| M18 | WASDE, suite de la révision | Sous-réaction à un rapport complexe | Stock final/utilisation US de la même campagne : révision contre le rapport précédent ; baisse = +1, hausse = -1, nulle = 0 ; maïs CORN, soja SOYB, blé WEAT ; daté lendemain du rapport, tenu 20 séances ; panier |
| M19 | WASDE, niveau des stocks | Théorie du stockage | Stock/utilisation US de la campagne en cours contre la moyenne des 5 années précédentes (même mois de rapport) : sous = +1, sur = -1 ; panier des 3 |
| M20 | Prime des jours de WASDE | Celui qui porte le risque la veille du rapport est payé | CORN, SOYB, WEAT achetés à la clôture de la veille, vendus à la clôture du jour (dates annoncées un an avant), cible 15 % car 12 jours par an |
| M21 | État des cultures, suite | Information régionale diffusée lentement | Part "bon + excellent" (rapport du lundi 16 h, daté mardi), variation 4 semaines : baisse = +1, hausse = -1, hors saison 0 ; CORN, SOYB, WEAT (blé d'hiver, à défaut de printemps) ; panier |
| M22 | Vendre la peur de la sécheresse | Les acheteurs de panique paient une prime météo en mai-juillet | Indice de sécheresse (US Drought Monitor, mardi, publié jeudi, daté vendredi) moyen IA, IL, IN, MN, NE > 100 entre le 1er mai et le 31 juillet : CORN et SOYB -1, sinon 0 |
| M23 | El Niño | Effet connu mais lent, récoltes touchées des mois plus tard | Niño 3.4 hebdo, moyenne 13 semaines, daté +9 jours : >= +0,5 : CANE +1, CORN SOYB WEAT -1 ; <= -0,5 : l'inverse ; sinon 0 ; panier |
| M24 | Panier "théorie du stockage" | Gorton-Hayashi-Rouwenhorst, diversifié | Panier des règles de NIVEAU : gaz (M01), brut (M07), essence UGA (contre norme 5 ans), cuivre CPER (stock LME contre moyenne des 5 années passées), maïs, soja, blé (M19) |
| M25 | Météo et services publics | Les analystes corrigent les bénéfices après les résultats | XLU - XLP ; degrés-jours (chauffage + climatisation, population) des 60 derniers jours contre la moyenne des 10 années passées : au-dessus = +1, sinon -1 |

Écartée d'avance : inflation surprise et panier (filtre macro, 10 filtres déjà rejetés) ; Baltic Dry (pas de série libre longue) ; acier (pas de contrat négociable long).

Précisions ajoutées à la préparation des données, avant tout résultat :
- M17 : la série PMI détaillée n'est libre que depuis février 2025. Remplacée par le solde d'opinion officiel des industriels chinois (FRED CHNBSCICP02STSAM, OCDE, tiré du PMI NBS), moins sa moyenne 12 mois, daté 35 jours après la fin du mois. Série révisable : si la règle passait, il faudrait s'en méfier.
- Stocks LME : valeurs aberrantes de saisie (écart > 30 % à la médiane des 3 derniers jours) remplacées par la valeur précédente.
- WASDE : révision lue dans le rapport lui-même (colonne du mois contre colonne du mois précédent) ; en mai, nouvelle campagne, pas de révision = 0.
- Météo : 98 % des jours ont un fichier de prévision depuis 2014 ; un jour absent = pas de signal.

# Vague 2 (écrite après la vague 1, avant tout résultat de la vague 2 ; dernière)

Ce que la vague 1 a appris, dit franchement : la révision météo (M04) passe ; l'idée inverse « vendre la peur » (M05) et le retour à la moyenne des marges (M12) perdent nettement, ce qui suggère un élan. V01 est donc inspirée par l'échec de M12 : elle n'a de valeur que si V02, sur des titres jamais regardés, confirme. Mêmes frais et mêmes conventions.

| n° | Idée | Raison | Règle exacte |
|---|---|---|---|
| V01 | Élan de la marge de raffinage, raffineurs US | Les analystes relèvent leurs bénéfices avec retard | Raffineurs US - XLE ; marge 3-2-1 aujourd'hui contre il y a 63 séances : hausse = +1, baisse = -1 |
| V02 | Le même, raffineurs hors US (preuve indépendante) | Idem | 5019.T 5020.T 5021.T 010950.KS 096770.KS 6505.TW TOP.BK MOH.AT ELPE.AT NESTE.HE PKN.WA ALD.AX VEA.AX à parts égales - IXC ; même signal avec un jour de retard de plus (fuseaux horaires) ; frais 10 pb |
| V03 | Canicule prévue et céréales (même mécanisme que M04, autre marché) | Les ordres s'étalent sur plusieurs jours | Juin à août : révision de la prévision 7 jours de degrés de climatisation, moyenne IA IL IN MN NE, au-delà de 1 écart-type (252 j, 40 au moins) : hausse = CORN et SOYB +1, baisse = -1 ; tenu 1 jour ; cible 15 % (une vingtaine de jours par an) |
| V04 | Révision météo et producteurs de gaz | Les actions réagissent après le contrat | Signal de M04 sur FCG - XLE |
| V05 | Équilibre gazier corrigé de la météo et producteurs | Les actionnaires ne font pas le calcul | EQT, RRC, CNX, AR à parts égales - XLE ; signal de M03 |
| V06 | Panier de TOUTES les règles « suite de l'information » de la vague 1, perdantes comprises | Sous-réaction aux données physiques, sans tri après coup | M02 M03 M04 M06 M08 M10 M11 M13 M15 M18 M21 à parts égales |
| V07 | Sécheresse au Brésil : café et sucre | Zones peu suivies, récolte touchée des mois plus tard | Pluie des 90 derniers jours (NASA POWER, datée +5 jours) contre la moyenne des 10 années passées : dessous = +1, dessus = -1 ; café KC=F (Sul de Minas, 3 jours autour de l'échéance retirés) et sucre CANE (Ribeirão Preto) ; panier |
| V08 | Demande réelle de carburants | Donnée hebdo peu lue, brut lu d'abord | Essence + distillat livrés, moyenne 4 semaines contre la norme 5 ans : au-dessus = USO +1, sinon -1 |
| V09 | Production US de brut | L'offre réagit lentement | Croissance sur 13 semaines moins sa moyenne des 104 semaines passées : ralentit = USO +1, accélère = -1 |
| V10 | Or détenu par l'ETF GLD | Entrées lentes des investisseurs | Tonnes de GLD sur 20 séances (publiées le soir, datées lendemain) : hausse = GLD +1, baisse = -1 |
