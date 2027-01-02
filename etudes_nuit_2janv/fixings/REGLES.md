# Dossier fixings : prix de référence fixés à heure précise (or, argent, pétrole, dollar)
Règles écrites le 2 janv. 2027 AVANT tout calcul de gain (les données étaient encore en cours de téléchargement).

## Conventions communes
- Données : minute histdata XAUUSD (2009-nov. 2026), XAGUSD, WTIUSD et BCOUSD (fin 2010-nov. 2026), EURUSD minute FXCM (2012-2026). Trou connu du WTI (janv. 2024 - début juin 2026) : rempli par le BRENT minute (BCOUSD), même règle, même heure. Chaque série est recalée en heure avant tout calcul, année par année (statistiques de 8h30, stocks de 10h30, pause quotidienne, EURUSD en UTC).
- P(T) = dernière clôture minute avant T. Un signal qui dépend du prix utilise P(T), l'ordre part à P(T+1 min). Prix périmé de plus de 30 minutes : pas de trade.
- Heures locales de la place (Londres, New York, Pékin, Bombay, Francfort, Singapour).
- Jours : jours ouvrés de la place concernée (fériés anglais pour Londres, américains pour New York, chinois pour Shanghai). Veilles de fête américaines à séance courte : pas de trade pour les règles de règlement.
- « 1 é-t » = écart-type du même mouvement sur les 63 séances d'avant, connu la veille.
- Frais par aller-retour : or 1 pb, argent 2,5 pb, WTI 2 pb, Brent 2,5 pb, EURUSD 1 pb. Deux aller-retours = deux fois.
- Taille = min(2, 5 % / (agitation annuelle de la fenêtre du trade sur 63 séances, connue la veille, x racine(p))) ; p = part des séances actives, fixée d'avance ci-dessous.
- Gain daté du jour de sortie, reporté à la séance américaine suivante si besoin. Contrats à terme : pas d'argent immobilisé. Les positions tenues toute la nuit entrent APRÈS 17 h New York et sortent avant (pas de portage caché du prix au comptant).
- Une règle = un essai. Deux jambes d'une même règle sont jugées ensemble.

## Première vague
| n° | Idée | Acteur forcé, et pourquoi cela dure | Règle exacte | p |
|---|---|---|---|---|
| F01 | Or, avant le fixing de 15 h | Les mines et les affineurs vendent leur production au prix du fixing de l'après-midi (contrats physiques indexés dessus) | Vendre l'or de 14h00 à 15h10 Londres (début 15h00, durée habituelle d'environ 10 min) | 1 |
| F02 | Or, après le fixing de 15 h | Les ventes forcées s'arrêtent, le prix revient | Acheter de 15h10 à 16h10 Londres | 1 |
| F03 | Or, fixing du matin | Idem pour 10h30 | Vendre 9h30-10h40 puis acheter 10h40-11h40 Londres (2 aller-retours) | 1 |
| F04 | Or, déséquilibre au fixing de 15 h | Un gros solde d'un côté pousse le prix pendant l'enchère, puis plus rien | Si le mouvement 14h00-15h10 dépasse 1 é-t : jouer contre de 15h11 à 16h10 | 0,3 |
| F05 | Argent, fixing de midi | Mines et affineurs vendent au fixing (Caminschi 2014 : creux de 10 à 12 pb jusqu'en 2013) | Vendre 11h00-12h10 puis acheter 12h10-13h10 Londres (2 aller-retours) | 1 |
| F06 | Benchmark de Shanghai | Bijoutiers et importateurs chinois achètent au benchmark de 10h15 et 14h15 | Acheter 9h00-10h15 et 13h30-14h15 Pékin, jours ouvrés chinois, depuis le 19 avril 2016 (création du benchmark) (2 aller-retours) | 1 |
| F07 | L'Asie achète | Importateurs de métal physique d'Asie, acheteurs nets pendant leurs heures | Acheter de 18h05 New York (veille, dimanche compris) à 15h30 Pékin (fermeture de Shanghai) | 1 |
| F08 | L'Occident vend | Producteurs et banques vendent pendant les heures de Londres et du COMEX | Vendre de 8h00 Londres à 13h30 New York (règlement du COMEX) | 1 |
| F09 | Or, fixing de fin de mois | Les fonds à poids fixe, valorisés au fixing, vendent ce qui a monté et achètent ce qui a baissé | Dernier jour ouvré de Londres : sens contraire du gain de l'or depuis le fixing de fin de mois précédent (jusqu'à la veille 15h), de 12h00 à 15h10 Londres | 0,048 |
| F10 | Or, après le fixing de fin de mois | Le flux s'arrête | Même jour : position inverse de F09, de 15h11 au lendemain ouvré 15h00 Londres | 0,048 |
| F11 | Fêtes indiennes de l'or | Bijoutiers indiens obligés de livrer pour Dhanteras et Akshaya Tritiya | Les 5 derniers jours ouvrés jusqu'à la veille incluse de chaque fête : acheter l'or de 9h00 à 17h00 Bombay | 0,04 |
| F12 | Nouvel An chinois | Stockage des bijoutiers chinois avant le pic de ventes | Les 10 derniers jours ouvrés chinois avant le congé du Nouvel An : acheter l'or de 9h00 à 15h30 Pékin | 0,04 |
| F13 | Expiration des options sur l'or, aimant | Les vendeurs d'options qui couvrent leur delta ramènent le prix vers le prix d'exercice chargé | Jour d'expiration COMEX (4e jour ouvré avant la fin du mois ; avancé d'un jour si vendredi ou veille de férié) : à 10h30 New York, si le prix est à plus de 0,1 % du multiple de 25 $ le plus proche, jouer vers ce multiple jusqu'à 13h30 | 0,048 |
| F14 | Expiration des options sur l'or, avant et après | Les couvertures longues des vendeurs de calls sont liquidées quand les calls meurent, puis la pression s'arrête | Vendre de la veille 13h31 au jour d'expiration 13h30 New York, puis acheter de 13h31 au lendemain ouvré 13h30 (2 aller-retours) | 0,096 |
| F15 | WTI, retour après le règlement | Fonds indiciels et produits cotés obligés de traiter au règlement de 14h28-14h30 (Ready-Ready : pression avant, retour partiel après) | Si le mouvement 13h30-14h30 New York dépasse 1 é-t : jouer contre de 14h31 à 16h30 | 0,3 |
| F16 | Brent, retour après le règlement | Idem, règlement 19h28-19h30 Londres | Si 18h30-19h30 Londres dépasse 1 é-t : jouer contre de 19h31 à 21h30 | 0,3 |
| F17 | Métaux, retour après le règlement | Idem, or 13h30 et argent 13h25 New York | Si l'heure avant le règlement dépasse 1 é-t : jouer contre pendant les 2 heures suivantes ; or et argent moitié-moitié | 0,3 |
| F18 | ETF à levier sur le pétrole | UCO, SCO (et produits semblables) doivent acheter après une hausse et vendre après une baisse, au règlement de 14h30 | Si le mouvement depuis le règlement de la veille jusqu'à 14h00 dépasse 1 é-t : suivre de 14h01 à 14h30 New York (pause de 17h-18h retirée du calcul en semaine, pour ne pas compter un changement d'échéance) | 0,3 |
| F19 | ETF à levier sur l'argent | AGQ et ZSL : pareil ; valorisés au fixing de midi de Londres jusqu'au 4 janv. 2019, puis au règlement de 13h25 New York | Si le mouvement depuis la valorisation de la veille jusqu'à 30 min avant celle du jour dépasse 1 é-t : suivre pendant ces 30 minutes | 0,3 |
| F20 | Roll des indices GSCI et BCOM | Les fonds indiciels et USO vendent l'échéance proche au règlement du 5e au 9e jour ouvré | Ces 5 jours : vendre le WTI de 12h30 à 14h30, puis l'acheter de 14h31 à 16h30 New York (2 aller-retours) | 0,24 |
| F21 | WTI, règlement de fin de mois | Fonds et swaps sur indices à poids fixe rééquilibrent au dernier règlement du mois | Dernier jour ouvré de New York : sens contraire du gain du mois (règlement à règlement, jusqu'à la veille), de 12h30 à 14h30 | 0,048 |
| F22 | Brent, fenêtre Platts de Londres | Le brut physique mondial est indexé sur la moyenne 16h00-16h30 : raffineurs et producteurs s'y couvrent | Si 15h30-16h30 Londres dépasse 1 é-t : jouer contre de 16h31 à 18h30 | 0,3 |
| F23 | Brent, fenêtre Platts de Singapour | Idem pour le brut d'Asie, 16h00-16h30 Singapour | Si 15h30-16h30 Singapour dépasse 1 é-t : jouer contre de 16h31 à 18h30 | 0,3 |
| F24 | Fixing de la BCE | Trésoriers européens qui traitent au fixing de 14h15 | EURUSD : si 13h15-14h15 Francfort dépasse 1 é-t, jouer contre de 14h16 à 15h15 | 0,3 |

## Écartées d'avance (pas testées, avec la raison)
- Fixing PBOC de 9h15 et yuan offshore : histdata n'a pas USDCNH ; Yahoo n'a que 2 ans à l'heure. Pas de quoi juger 8 ans.
- Roll mensuel d'USO seul : mêmes jours que F20 (jours ouvrés 6 à 9 environ), donc compris dedans.
- Liquidation forcée des derniers jours du contrat WTI : le CFD a déjà changé d'échéance à ce moment.
- PTAX brésilien, fixings coréen, taïwanais et indien, cuivre du LME à 12h35 : flux forcés bien identifiés, mais pas de minute gratuite.
- Dollar index (UDXUSD) : aucun fixing propre, sert seulement de témoin.
- Or nuit contre jour simple, vendredi de l'or, W des fixings, fixing de 16h de fin de mois : déjà rejetés.

## Contrôles fixés d'avance pour toute règle retenue ou presque
(a) un jour de retard (règles de calendrier : le lendemain ; règles à seuil : signal de la veille) et exécution 5 minutes plus tard ; (b) heures d'entrée et de sortie voisines (15 et 30 min de chaque côté) et seuils 0,75 et 1,25 ; (c) contrat réel (GC, SI, CL, BZ à l'heure chez Yahoo sur 2 ans) ; (d) corrélations ; (e) par année, et par opération sur 2011-18, 2019-22, 2023-26 ; (f) sans les 5 meilleurs jours ; témoin sur un marché ou à une heure sans fixing.

# DEUXIÈME VAGUE (dernière ; écrite après les résultats de la première, avant tout calcul des règles ci-dessous)
Ce que la vague 1 a appris : F12 (Nouvel An chinois) passe le juge de justesse avec 10 jours par an ; F07 (Asie) gagne mais alourdit la perte maximale, comme tout pari « long or » ; F17 (retour après le règlement des métaux) est positif sur les quatre périodes mais trop mince à frais doublés ; F05 (argent à midi) est bien réel avant frais, mangé par deux aller-retours. Les règles S3, S4 et S6 servent de RÉPÉTITION INDÉPENDANTE de F12 et F17 : si elles échouent, c'est une mauvaise nouvelle pour F12 et F17.
| n° | Idée | Acteur forcé | Règle exacte | p |
|---|---|---|---|---|
| S1 | Or, Orient moins Occident | F07 et F08 réunies : importateurs d'Asie acheteurs, mines et banques vendeuses ; la tendance de l'or s'annule en partie | Acheter de 18h05 New York (veille) à 15h30 Pékin, puis vendre de 8h00 Londres à 13h30 New York ; jours ouvrés communs Chine-Londres-New York (2 aller-retours) | 1 |
| S2 | Or, l'Asie achète les baisses | Les bijoutiers et importateurs achètent quand c'est moins cher | Si l'or a baissé de 8h00 Londres à 16h55 New York la veille : acheter de 18h05 New York à 15h30 Pékin | 0,47 |
| S3 | Or, avant la semaine de congés d'octobre en Chine | Même stockage que F12 (deuxième pic de ventes de bijoux de l'année) | Les 10 derniers jours ouvrés chinois avant le 1er octobre : acheter l'or de 9h00 à 15h30 Pékin | 0,04 |
| S4 | Argent, avant le Nouvel An chinois | Même acteur que F12, autre métal | Mêmes jours et heures que F12, sur l'argent | 0,04 |
| S5 | Argent, rebond après une vente forcée au fixing de midi | Les mines sont vendeuses, pas acheteuses : seul l'excès à la baisse vient d'un flux forcé | Si 11h00-12h10 Londres baisse de plus de 1 é-t : acheter de 12h11 à 13h10 (1 aller-retour) | 0,15 |
| S6 | Devises, retour après le règlement du CME de 15h New York | Même mécanisme que F17 (fonds et couvertures en contrats, obligés de traiter au règlement) | EURUSD, GBPUSD, AUDUSD, USDJPY : si l'heure 14h00-15h00 New York dépasse 1 é-t, jouer contre de 15h01 à 16h55 ; un quart chacune ; 1 pb (EUR, JPY), 1,4 pb (GBP, AUD) | 0,3 |
| S7 | WTI, les minutes du règlement | Ready-Ready : pression dans les dernières minutes, retour partiel dans les minutes qui suivent | Si 14h20-14h30 New York dépasse 1 é-t : jouer contre de 14h31 à 15h00 | 0,3 |
