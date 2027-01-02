# Dossier monnaies : le « gotobi » des autres pays. Règles écrites le 2 janv. 2027 (21 h 20) AVANT tout calcul de gain.
Au moment d'écrire, les fichiers minute sont en cours de téléchargement ; aucun gain, aucun profil horaire n'a été regardé. 9 recherches web faites (dates d'impôts, heures des fixings), une gardée en réserve.

## Le mécanisme cherché
Au Japon : des entreprises OBLIGÉES d'acheter des dollars, à une DATE connue, au prix d'une MINUTE connue. Partout ailleurs le flux forcé le plus sûr est l'IMPÔT (et la paie) : une entreprise qui gagne des devises doit acheter la monnaie locale avant l'échéance. Le sens est donc presque toujours : la monnaie LOCALE monte avant l'échéance (sauf euro et dividendes suédois).

## Deux sortes d'acteurs, décidées d'avance
- **Petites et moyennes entreprises servies au guichet de leur banque**, au cours fondé sur le fixing du jour, argent le jour même (comme au Japon) : Mexique, Pologne, Hongrie, Tchéquie, Afrique du Sud, Turquie, factures en euros. Jour du trade = jour de l'échéance D.
- **Grandes entreprises qui traitent au comptant interbancaire** (livraison 2 jours ouvrés plus tard, 1 jour pour USDCAD) : Norvège, Suède, Suisse, Royaume-Uni, Nouvelle-Zélande, Canada. Jour du trade = D-2 (D-1 pour le Canada).
L'autre convention est un CONTRÔLE affiché, jamais un choix après coup.

## Conventions
- Prix : histdata (cours ACHETEUR, minute), étiquette = début de la minute ; P(T) = clôture de la minute étiquetée T-1. Heure du fichier : New York jusqu'à fin 2018, puis Londres - 5 h, à revérifier série par série contre EURUSD (déjà en UTC). EURUSD, AUDUSD, NZDUSD : séries du dossier yen.
- Cours acheteur : si la fourchette s'élargit à l'entrée, le cours acheteur est trop bas à l'entrée. Biais possible contre les ventes de devises étrangères. Le témoin « autres jours » le mesure.
- Entrée : 0h00 heure locale pour les monnaies qui ont un contrat liquide au CME (MXN, CAD, CHF, GBP, EUR, AUD, NZD) ; 8h00 locale pour celles qui ne se traitent qu'au comptant et sont illiquides la nuit (NOK, SEK, PLN, HUF, CZK, TRY, ZAR). Lundi où le marché est fermé à 0h locale (NZ, Australie) : premier prix 30 min après l'ouverture du dimanche 17h New York.
- Sortie : la minute du fixing. Prix périmé de plus de 30 min : pas de trade.
- Jour férié : échéance reportée au jour ouvré suivant pour un impôt ; avancée au jour ouvré précédent pour une paie. Calendriers du paquet `holidays`, plus les fermetures bancaires mexicaines (jeudi et vendredi saints, 2 nov., 12 déc.).
- Frais aller-retour (avec commission) : MXN 2 pb, CAD 1,4, CHF 1,4, GBP 1,4, AUD 1,2, NZD 1,6, EUR 0,8, NOK 4, SEK 3, PLN 3,5, HUF 4, CZK 3,5, ZAR 4, TRY 10. x2 pour le test.
- Intérêts de nuit : toute position qui traverse 17h New York reçoit l'écart de taux (au jour le jour, OCDE/FRED, décalé d'un mois), 1 jour par soir, 3 le mercredi. Les trades de la journée n'en ont pas.
- Taille : min(2 ; 5 % / (agitation annuelle de la fenêtre sur 63 jours ouvrés, connue la veille, x racine(p))), p = part des jours actifs, fixée ci-dessous. Gain daté du jour de sortie, reporté à la séance américaine suivante.
- Gain par opération donné sur 2001-10 (CAD, CHF, GBP, EUR seulement), 2011-18, 2019-22, 2023-26, et face aux AUTRES JOURS du mois.

## Première vague : 20 règles, une par idée
| n° | Idée | Qui est forcé | Règle exacte | p |
|---|---|---|---|---|
| D01 | Mexique, impôts du 17 | Maquiladoras et exportateurs payés en dollars, impôts (ISR, TVA, retenues) dus le 17 en pesos. FIX de Banxico : moyenne de trois relevés entre 9h et 12h, publiée à midi | Le 17 (ou jour ouvré suivant) : vendre USDMXN 0h00 -> 12h00 Mexico | .048 |
| D02 | Mexique, paie de quinzaine | Mêmes entreprises : salaires en pesos le 15 et le dernier jour du mois (jour ouvré précédent si fermé) | Ces jours : vendre USDMXN 0h00 -> 12h00 Mexico | .095 |
| D03 | Canada, le 25 du pétrole | Le brut canadien se paie le 25 du mois suivant la livraison (samedi : vendredi ; dimanche ou férié : lundi). Producteurs payés en dollars US, dépenses en dollars canadiens | D-1 : vendre USDCAD 0h00 -> 12h00 Toronto (« noon rate » de la Banque du Canada jusqu'au 28 avril 2017 ; depuis, moyenne de la journée : l'effet, s'il existe, devrait faiblir) | .048 |
| D04 | Canada, fin de mois | Acomptes mensuels d'impôt des sociétés, redevances et paie le dernier jour ouvré | D-1 : vendre USDCAD 0h00 -> 12h00 Toronto | .048 |
| D05 | Suisse, paie du 25 | Exportateurs suisses (ventes en dollars, salaires en francs le 25, avancé si fermé) | D-2 : vendre USDCHF 0h00 -> 14h15 Zurich (concertation BCE) | .048 |
| D06 | Norvège, impôt pétrolier | Les pétrolières changent leurs devises pour payer un impôt géant : 1er fév., avr., juin, août, oct., déc. (20 à 80 Md NOK chacune) ; 10 échéances par an depuis août 2025 (1er fév., mars, avr., 2 mai, 1er juin, août, sept., oct., nov., déc.) ; jour ouvré suivant si fermé | D-2 : vendre EURNOK 8h00 -> 14h15 Oslo | .025 |
| D07 | Norvège, les deux semaines d'avant | Le même flux est trop gros pour une journée : il est étalé | Vendre EURNOK de D-12 à D-2, 14h15 à 14h15 (intérêts comptés) | .3 |
| D08 | Norvège, le retour | Le flux s'arrête | Acheter EURNOK de D-2 14h15 à D+3 14h15 (intérêts comptés) | .15 |
| D09 | Suède, compte fiscal | Cotisations et impôts dus le 12 (17 en janvier et août), TVA des grandes entreprises le 26 : les exportateurs achètent des couronnes | D-2 des deux dates : vendre EURSEK 8h00 -> 14h15 Stockholm | .095 |
| D10 | Suède, saison des dividendes | 70 Md SEK de dividendes à des actionnaires étrangers (38 % de la Bourse), changés d'office par les dépositaires | Du 25 mars au 15 mai, chaque jour ouvré : acheter EURSEK 8h00 -> 14h15 Stockholm | .14 |
| D11 | Pologne, 20 et 25 | Impôts sur les bénéfices et la paie le 20, TVA le 25, en zlotys ; exportateurs payés en euros ; cours de la NBP relevés à 11h | D : vendre EURPLN 8h00 -> 11h00 Varsovie | .095 |
| D12 | Hongrie, 12 et 20 | Cotisations le 12, TVA et acomptes le 20, en forints ; fixing de la MNB à 11h | D : vendre EURHUF 8h00 -> 11h00 Budapest | .095 |
| D13 | Tchéquie, 20 et 25 | Cotisations le 20, TVA le 25 ; fixing CNB (relevé 14h15, publié 14h30) | D : vendre EURCZK 8h00 -> 14h30 Prague ; rien du 7 nov. 2013 au 6 avril 2017 (plancher à 27) | .095 |
| D14 | Afrique du Sud, dernier jour ouvré | TVA mensuelle, plus acompte d'impôt des sociétés fin fév., juin, août, déc. ; mines payées en dollars ; cours de la SARB vers 10h30 | D : vendre USDZAR 8h00 -> 10h30 Johannesburg | .048 |
| D15 | Turquie, TVA | TVA et retenues dues le 26 (le 28 depuis 2022) ; les courtiers notent une « demande de livres » ce jour-là ; cours de la banque centrale à 15h30 | D : vendre USDTRY 8h00 -> 15h30 Istanbul | .048 |
| D16 | Royaume-Uni, impôts | Acomptes d'impôt des grandes sociétés le 14 (janv., avr., juil., oct. ; et mars, juin, sept., déc. depuis avril 2019) et TVA le 7 de chaque mois ; multinationales payées en dollars | D-2 : acheter GBPUSD 0h00 -> 16h00 Londres | .065 |
| D17 | Nouvelle-Zélande, le lait | Fonterra (ventes en dollars US) paie les éleveurs le 20 jusqu'en mai 2023, le 15 depuis juin 2023 | D-2 : acheter NZDUSD 0h00 -> 11h10 Auckland (cours de la banque centrale) | .048 |
| D18 | Australie, le 28 du BAS | Déclaration trimestrielle (28 fév., avr., juil., oct.) : TVA, paie, acomptes ; mines payées en dollars US | Les 3 derniers jours ouvrés jusqu'au 28 inclus (ou suivant) : acheter AUDUSD 0h00 -> 16h00 Sydney (intérêts comptés) | .048 |
| D19 | Zone euro, échéances de factures | Énergie et matières premières facturées en dollars, payables le 10, le 15 et le dernier jour ouvré ; fixing BCE 14h15. Le vrai jumeau du gotobi | D : vendre EURUSD 0h00 -> 14h15 Francfort | .14 |
| D20 | Tous les jours d'impôt ensemble | Même mécanisme partout, chaque pays est une répétition indépendante | Somme à parts de risque égales de D01, D03, D04, D05, D06, D09, D11, D12, D13, D14, D15, D16, D17, D18 (les impôts et paies), chacune à 5 % / racine(14) | - |

Attente honnête avant calcul : Norvège et Mexique sont les plus plausibles (flux énorme ou heure légale de conversion), Turquie et Europe de l'Est mangées par les frais, D04 pollué par le rééquilibrage de fin de mois des fonds.

## Écartées d'avance (pas testées)
- USDSGD : taux surveillé par la MAS, pas de fixing local depuis 2013 dont le sens soit connu. USDHKD : bande de 7,75-7,85, mouvements d'un ou deux pb par jour, sous les frais. Retour de D01-D19 heure par heure : seulement si la première jambe existe (2e vague). EURGBP et USDNOK, USDPLN : mêmes dates que GBPUSD, EURNOK, EURPLN, ce serait deux fois la même idée. Dividendes suisses : les sociétés achètent des francs, les actionnaires étrangers les revendent, sens net inconnu. Impôts australiens du 21 : déjà fait (yen C2).

## Contrôles fixés d'avance, affichés pour TOUTES les règles (pas seulement les bonnes)
(1) autres jours du mois, mêmes heures (écart et t de l'écart) ; (2) profil de D-5 à D+5 ; (3) lendemain ouvré ; (4) sortie 30 min plus tôt, 30 min et 60 min plus tard ; entrée 3 h plus tard (ou 9h pour les entrées de 8h) ; (5) 2023-26 seul ; (6) frais doublés. Pour une retenue : en plus, sans les 5 meilleurs jours, par an, corrélations, vrai contrat ou fourchette réelle, placebo de 1000 tirages de jours au hasard.
Seuil que je me fixe : avec 20 essais, un t sous 3 contre les autres jours n'est pas une preuve.

# DEUXIÈME VAGUE (dernière ; écrite après les 20 résultats, avant tout calcul des règles ci-dessous)
## Ce que la vague 1 a appris
- Le même code retrouve bien le gotobi (7,0 / 8,6 / 5,9 / 3,9 pb, les autres jours 0,3 à 2,4) : l'absence d'effet ailleurs n'est pas un défaut de l'outil.
- Aucun jour d'impôt ne fait monter la monnaie locale : panier de 14 pays, écart actif - autres +0,013 écart-type par jour (t +0,6). Seule trace : la Pologne (écart +3,1 pb, t 2,8, les trois périodes du bon côté), mais sous les frais de 3,5 pb.
- Surprise vue dans le TÉMOIN (les autres jours) : la monnaie locale BAISSE presque partout pendant la matinée locale, tous les jours (t -7,5 sur 2011-26). En Europe de l'Est et en Turquie, une partie vient du cours acheteur trop bas à 8h (fourchette large). Le franc suisse est le seul liquide où c'est gros et stable : USDCHF monte de 3,4 / 3,0 / 3,4 / 4,0 pb par jour de 0h à 14h15 Zurich.
- Mexique : USDMXN remonte les deux jours qui suivent le 17 (13,6 et 9,4 pb).
ATTENTION : V1 et V3 partent de chiffres DÉJÀ VUS sur les mêmes données. Leur passage au juge n'est donc pas une preuve ; la preuve doit venir de données jamais regardées (indiquées).

| n° | Idée | Acteur | Règle exacte | p |
|---|---|---|---|---|
| V1 | Franc, heures de bureau suisses | Breedon-Ranaldo : chacun achète des devises pendant SES heures de bureau (importateurs, caisses de pension suisses qui placent à l'étranger, longtemps la BNS) ; Krohn-Mueller-Whelan : le dollar monte avant le fixing de 14h15 | Chaque jour ouvré de Zurich : acheter USDCHF 0h00 -> 14h15 Zurich. 1,4 pb. Preuve demandée : VRAIES fourchettes FXCM 2012-26 (jamais vues), achat au cours vendeur et vente au cours acheteur | 1 |
| V2 | Franc, le retour | Les Suisses ont fini, les Américains achètent des francs | Chaque jour ouvré : vendre USDCHF 14h15 -> 22h55 Zurich (avant 17h New York, pas d'intérêts). 1,4 pb | 1 |
| V3 | Mexique, le lendemain des impôts | Les exportateurs ont vendu leurs dollars d'avance pour le 17 ; ensuite l'offre de dollars manque | Les deux jours ouvrés APRÈS le jour D01 : acheter USDMXN 0h00 -> 12h00 Mexico. 2 pb. Preuve demandée : cours de midi de la Fed (DEXMXUS) 1996-2010, de D à D+2 | .095 |
| V4 | Le lendemain des impôts, partout ailleurs | Même mécanisme que V3, 13 autres pays : répétition de V3 | Les deux jours ouvrés après chaque jour de trade de D03 à D06, D09, D11 à D18 : position inverse, mêmes heures, panier à risque égal (5 % / racine(13)) | .095 |
| V5 | Banque de Norvège, nouvelle du mois | Elle change chaque jour un montant fixe annoncé le dernier jour ouvré du mois d'avant à 10h : flux forcé, connu d'avance | Si le montant annoncé va plus vers les achats de couronnes que celui du mois d'avant : vendre EURNOK du jour de l'annonce 14h15 au dernier jour ouvré du mois suivant 14h15 ; l'inverse si moins ; rien si inchangé. Intérêts comptés, 4,5 pb | 1 |
| V6 | Banque de Norvège, niveau | Même acteur | Même calendrier, sens du montant lui-même (elle achète des couronnes : vendre EURNOK ; elle en vend : acheter EURNOK ; zéro : rien) | 1 |
| V7 | États-Unis, acomptes d'impôt | Les multinationales américaines rapatrient des dollars pour les acomptes du 15 avril, juin, sept., déc. Le dollar est ici la monnaie « locale » | Les 3 jours ouvrés de New York jusqu'au 15 inclus (ou suivant) : acheter le dollar contre EUR, GBP, AUD, NZD, CAD, CHF à parts égales, 0h00 -> 11h00 New York (fixing de 16h à Londres). 1,3 pb | .048 |
Total deuxième vague : 7 essais. Les montants de V5 et V6 viennent du tableau officiel de la Banque de Norvège (2000-2027) ; quand un montant a été changé en cours de mois, on garde celui annoncé avant le mois (nov. 2021 : -1700).
Contrôles de V1 et V2 fixés d'avance : entrées 1h, 2h, 3h, 8h ; sorties 13h15, 13h45, 14h45, 15h15 ; EURCHF et EURUSD séparés (est-ce le franc ou le dollar ?) ; par année ; sans 2011-2015 (plancher de la BNS) ; depuis 2023 ; un vrai contrat 6S à l'heure (Yahoo 2024-26) ; sans les 5 meilleurs jours ; corrélations ; un jour de retard n'a pas de sens pour une règle quotidienne, remplacé par 5 et 15 minutes de retard.

# RÉSULTATS ET SUITE (ajouté après les deux vagues, 21 h 40). Aucune règle retouchée au juge.
- 27 essais + D12 rejoué avec entrée à 8h05 (EURHUF n'est coté que dès 8h00 depuis 2019) + 2 contrôles de V1. Aucune RETENUE.
- V1 (franc) est un ARTEFACT : à 0h Zurich = 18h New York la fourchette vaut 3,6 pb, et histdata ne donne que le cours acheteur. Au milieu FXCM : +1,0 pb par jour (t 1,4). À éviter pour tout le monde : entrée histdata entre 17h et 18h05 New York.
- V3 telle qu'écrite échoue à sa preuve (Fed 1996-2010 : -6 pb au lieu de monter).
## PISTE trouvée en faisant le diagnostic de D01 et V3 : « le 17 du Mexique dans la fenêtre du FIX » (HORS JUGE, règle écrite après coup)
Règle gelée le 2 janv. 2027, à ne plus toucher : jour d'impôt = le 17, ou le jour ouvré bancaire mexicain suivant. Ce jour-là, vendre USDMXN à 9h00 Mexico et racheter à 12h00. Le lendemain ouvré, acheter USDMXN à 9h00 et vendre à 12h00. 9h-12h est la fenêtre légale des trois relevés du FIX (Circular 3/2012), citée dans D01 avant tout calcul. Taille : risque 3 %, plafond 2, p = 0,095. Frais 3 pb par opération.
Scripts : src/mx_diag.py, mx_diag2.py, mx_diag3.py, mx_eval.py ; gains quotidiens à 5 % : data/mx_reference.pkl. Premier vrai test : lundi 18 et mardi 19 janvier 2027 (le 17 est un dimanche).
