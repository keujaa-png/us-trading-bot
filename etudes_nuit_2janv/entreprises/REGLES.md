# Famille « entreprises » : règles écrites AVANT tout résultat (2 janv. 2027)

## Univers
- **U1 (grandes)** : membres du S&P 500 à la date (membres actuels depuis leur « Date added » ; anciens membres jusqu'à leur retrait, tableau Wikipedia « Historical components »), prix Yahoo disponible, une seule classe d’action par société, volume médian > 10 M$ par jour (écarte les sigles repris par une autre société). Frais 5 pb par échange.
- **U2 (large liquide)** : toutes les sociétés ayant été dans le S&P 500, 400 ou 600 (actuelles et passées) avec prix Yahoo, volume médian 63 séances > 10 M$ par jour, connu la veille. Frais 15 pb. (Filtre « cours > 5 $ » retiré avant tout calcul : Yahoo donne des cours ajustés des divisions, il aurait exclu les futurs gagnants.)
- Panier de référence = équipondéré de tous les titres de l'univers disponibles ce jour. Gain = signal moins panier. Le panier (tenu court en pratique par un ETF ou un contrat) coûte 0,5 %/an.
- Poids égaux dans le signal, 10 % au plus par titre ; panier court de la même taille que le signal.
- Mise à l'échelle : 5 % d'agitation annuelle visée (252 séances passées, revue en fin de mois), 2 fois le capital au plus par jambe.
- Date d'un dépôt = séance SUIVANT la date d'acceptation par la SEC (heure de New York) ; on prend position à cette clôture, le gain commence le lendemain (marge d'un jour incluse).
- Date de résultats R : dernier 8-K « 2.02 » déposé dans les 60 jours avant le 10-Q ou 10-K (sinon le 10-Q/10-K) ; accepté après 16 h = séance suivante. Date PRÉVUE R^ = R de l'an dernier + 364 jours (séance suivante si fermé).

## Vague 1 (25 essais)
E1. Prime d'annonce, mois. Raison : le risque et l'attention se concentrent autour des annonces, les vendeurs à découvert se couvrent, les petits acheteurs arrivent (Frazzini-Lamont 2007, Barber et al. 2013). U1 : fin de mois, acheter les titres dont R^ tombe le mois suivant, moins panier.
E2. Prime d'annonce, semaine. U1 : gains des séances R^-2 à R^+2.
E3. Prime d'annonce, titres dont le volume se concentre aux annonces (attention). Comme E2, mais seulement le tiers du haut de : volume moyen des séances R-2..R+2 des 4 dernières annonces / volume moyen 252 séances.
E4. Retardataires à la vente (Bagnoli et al. 2002, Johnson-So 2018 : on retarde les mauvaises nouvelles). U1 : aucune publication depuis R^-20 séances alors qu'on est à R^+5 : vente jusqu'à la séance suivant la publication, 30 séances au plus.
E5. Volume avant annonce (Akbas 2016, Gervais et al. 2001 : volume bas = vendeurs à découvert empêchés ou désintérêt avant mauvaise nouvelle). U1, à la clôture R^-3 : volume 10 séances / 50 séances précédentes, en rang dans U1 ; achat du tiers haut, vente du tiers bas ; gains R^-2..R^+2.
E6. Prime d'annonce par ETF de secteur : chaque fin de semaine, part des membres U1 du secteur dont R^ tombe la semaine suivante ; acheter les 2 secteurs où elle est la plus forte (15 % au moins) contre la moyenne des 11 ETF SPDR. 1 pb.
E7. S&P 500 (SPY) tenu seulement quand au moins 15 % des membres ont R^ dans les 5 séances suivantes (Savor-Wilson 2016, risque commun des annonces).
E8. Fenêtre de rachats : SPY tenu seulement quand au moins la moitié des membres U1 sont hors silence (silence = de 14 jours avant la fin du trimestre comptable prévu à R^+1 séance). Raison : les entreprises sont le plus gros acheteur net et s'arrêtent pendant le silence.
D1. Mois de dividende (Hartzmark-Solomon 2013 : les acheteurs de dividendes poussent le cours avant le détachement). U1 : fin de mois, acheter les titres ayant détaché un dividende il y a 3, 6, 9 ou 12 mois civils par rapport au mois à venir ET (règle trimestrielle) dont le même mois de l'an dernier avait un détachement ; moins le panier des payeurs (au moins un dividende en 12 mois). Règle retenue : détachement dans le même mois civil l'an dernier.
D2. Avant le détachement : U1, gains des 5 séances avant la date de détachement (date réelle, annoncée 2 à 4 semaines avant), sortie la veille, moins panier.
I1. Achats groupés de dirigeants (Form 4, code P) : au moins 3 dirigeants ou administrateurs différents en 30 jours (dates de dépôt), 100 000 $ au total. U2, 63 séances, moins panier. Raison : information privée, contre des vendeurs forcés.
I2. Opérations « opportunistes » (Cohen-Malloy-Pomorski 2012) : dirigeants ayant opéré chacune des 3 années civiles précédentes, routiniers (même mois 3 ans de suite) exclus ; achat après leurs achats, vente après leurs ventes, 21 séances. U2.
I3. Sentiment de tous les dirigeants (toutes sociétés de la SEC, disparues comprises, sans biais de survie) : fin de mois, P/(P+S) en nombre de couples société-dirigeant sur 90 jours ; SPY tenu si au-dessus de sa moyenne de 36 mois (Seyhun 1988).
I4. Même rapport par secteur (code SIC vers 9 ETF SPDR), écart à sa moyenne de 36 mois ; 3 meilleurs contre 3 moins bons, mensuel. Sans biais de survie.
S1. Entrées au S&P 500 : achat à la clôture de la séance suivant l'annonce (date de la source citée par Wikipedia, 2 à 30 jours avant l'effet), vente à la dernière clôture avant l'effet, moins SPY. 5 pb. Raison : les fonds indiciels doivent acheter à tout prix.
S2. Sorties du S&P 500 (hors rachats, par construction) : achat à la clôture du jour d'effet +1, 252 séances, moins panier U2 (Arnott 2018 « Nixed » ; vente forcée). 15 pb.
S3. Scissions : sociétés ayant déposé un Form 10-12B, de la 22e à la 273e séance de cotation, moins panier U2 (Cusatis et al. 1993 ; vente forcée par les porteurs de la maison mère). Filtres de liquidité U2. 15 pb.
S4. Même idée par ETF, sans biais de survie : CSD contre MDY, tenu toujours. 3 pb, emprunt 0,5 %/an.
F1. Dépôts en retard : NT 10-K ou NT 10-Q, vente 63 séances, U2, emprunt 3 %/an.
F2. Comptes non fiables ou dépréciation : 8-K point 4.02 ou 2.06, vente 63 séances, U2, emprunt 3 %/an.
F3. Activistes : premier SC 13D (pas les /A) visant la société, achat 63 séances, U2 (Brav et al. 2008).
F4. « Lazy Prices » (Cohen-Malloy-Nguyen 2020) : ressemblance (cosinus des mots) du 10-K avec celui de l'an dernier ; cinquième le plus semblable contre cinquième le moins semblable, mensuel, U1. Raison : les lecteurs ne comparent pas les textes.
C1. Émissions contre rachats (Pontiff-Woodgate 2008) : variation sur un an du nombre d'actions (page de garde, corrigé des divisions) à la vraie date de dépôt ; cinquième bas contre cinquième haut, U1, mensuel.
C2. Accruals (Sloan 1996) : (résultat net - flux d'exploitation) / actif du dernier 10-K ; bas contre haut, cinquièmes, U1 hors financières.
C3. Rentabilité brute (Novy-Marx 2013) : marge brute / actif du dernier 10-K ; haut contre bas, cinquièmes, U1 hors financières.

Contrôle du biais de survie, pour chacun : part des titres-dates (ou événements) sans prix Yahoo ; on ne conclut pas si l'effet peut venir des absents.

## Vague 2 (10 essais, règles écrites avant de les lancer ; F4 n'était pas encore connu). Constat de la vague 1 : sur titres, les frais mangent tout ce qui tourne en quelques jours ; on vise donc des signaux lents ou des ETF.
V1. Saisonnalité des bénéfices (Chang-Hartzmark-Solomon-Soltes 2017 : le marché oublie que tel trimestre est toujours le meilleur). Résultat net trimestriel / actif, 12 à 20 trimestres, sans les 3 derniers ; rang moyen du trimestre fiscal à venir. Parmi les titres U1 dont R^ tombe le mois prochain : cinquième haut contre cinquième bas, tenu le mois.
V2. Acquéreurs payant en actions (S-4 déposé dans les 12 mois) après la clôture de l'opération (8-K point 2.01) : achat 21 séances, U2, moins panier (Mitchell-Pulvino-Stafford 2004 : les arbitragistes rachètent leurs ventes).
V3. Mêmes acquéreurs, premier S-4 : vente 63 séances, U2 (pression des arbitragistes, dilution), emprunt 1 %/an.
V4. Dividende relevé d'au moins 10 % (au plus triplé) par rapport au précédent (60 à 120 jours avant) : achat 63 séances dès la clôture du jour de détachement ; baissé d'au moins 20 % : vente. U1, panier des payeurs (Michaely et al. 1995).
V5. Rapport (10-K ou 10-Q) déposé plus tôt ou plus tard que l'an dernier (délai depuis la fin de période) : cinquième plus tôt contre cinquième plus tard, mensuel, U1 (les mauvaises nouvelles prennent du retard).
V6. 8-K accepté un vendredi à partir de 17 h (sans point 2.02 ni 5.07) : vente 21 séances, U1 (mauvaises nouvelles cachées ; DellaVigna-Pollet 2009).
V7. Ton du 10-K : variation sur un an de la part des mots négatifs (litigation, lawsuit, impairment, adverse, adversely, decline, loss, losses, investigation, default, restructuring) ; cinquième en baisse contre cinquième en hausse, mensuel, U1.
V8. Premiers publieurs : chaque fin de semaine, réaction moyenne (jour R, moins panier U1) des membres de chaque secteur ayant publié dans les 10 dernières séances (3 au moins) ; 2 ETF de secteur les meilleurs contre les 2 moins bons, une semaine (Ramnath 2002).
V9. Retards de dépôt de TOUTES les sociétés de la SEC (sans biais de survie) : (NT 10-K + NT 10-Q)/(10-K + 10-Q) sur 12 mois, en hausse sur un an = SPY contre IWM ; en baisse = IWM contre SPY. Mensuel. Raison : stress des petites sociétés que les cours digèrent lentement.
V10. Offre d'actions nouvelles, toutes sociétés (prospectus 424B4, 6 mois, contre la moyenne de 36 mois) : élevée = IWN contre IWO ; faible = l'inverse (Baker-Wurgler 2006 : les entreprises vendent quand leurs actions sont chères).
