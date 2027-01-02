# Dossier yen : flux forcés du yen et des monnaies asiatiques. Règles écrites le 2 janv. 2027 AVANT tout calcul de gain.

Déjà connu en commençant (donc pas « vierge ») : les moyennes du gotobi par période données dans la mission (6,5 / 7,9 / 3,9 ; 2,3 pb depuis 2023), le sommet à 9h54 et le retour « en deux heures ». Rien d'autre n'a été regardé : ni le détail par date, ni par an, ni les autres devises.

## Conventions
- Données : USDJPY_long (2001-2026). EURUSD, AUDUSD : FXCM 2012-2026 puis histdata pour 2001-2011 et les trous ; NZDUSD : histdata 2006-2026. Croix calculées (EURUSD x USDJPY, etc.). histdata = heure de New York jusqu'à 2018, Londres - 5 h ensuite, à revérifier année par année sur le pic du fixing de Tokyo et des statistiques américaines.
- Jours ouvrés japonais, jours gotobi, P(T), entrée une minute après, lundi 7h15, prix périmé > 30 min = pas de trade : exactement comme `seance/src/gotobi.py`.
- FINANCEMENT (point de comptabilité, pas une idée) : le prix au comptant ne contient pas les intérêts. Un contrat 6J vendu (ou un comptant gardé la nuit) gagne en plus l'écart de taux à chaque passage de 17h New York : 1 jour, 3 jours le mercredi soir. Toute position qui traverse 17h New York reçoit donc +sens x (taux US - taux Japon) x jours / 360 (Fed funds effectif ; taux au jour le jour japonais), avec un mois de retard. Le lundi (achat 7h15 après la bascule du vendredi) : rien. À vérifier sur le vrai contrat 6J avant de s'en servir ; la règle d'origine est gardée SANS ce gain, comme témoin.
- Frais aller-retour : USDJPY 1,4 pb (6J) ; AUDUSD 1,2 pb ; EURUSD 0,6 pb ; croix contre yen 2 pb (deux contrats). Position de plusieurs jours : 1,4 pb + 0,5 pb d'échéance. x2 pour le test du juge.
- Taille : risque 3 % par an (celui de la version déjà vérifiée), plafond 2 fois le capital, agitation du même mouvement sur 63 séances connue la veille, p = part des jours actifs fixée ci-dessous. Témoin aussi à 5 % comme l'original.
- Gain par opération donné sur 2001-10, 2011-18, 2019-22, 2023-26. t de Student par opération.

## A. Le gotobi s'affaiblit : pourquoi ? (un seul conditionnement par hypothèse)
T0. **Témoin** : la règle d'origine, telle quelle (1 pb, sans financement). T0b : la même avec 1,4 pb et le financement.
Pour E1 à E5, critère fixé d'avance : l'écart « condition vraie moins condition fausse » doit être d'au moins +3 pb avec t > 1,5 sur 2001-2010 pour que l'hypothèse soit dite confirmée ; ensuite seulement on regarde 2011-2026, même signe exigé.
E1. **Déficit commercial** : trader le gotobi seulement si le solde commercial japonais cumulé sur 12 mois (douanes) est plus bas qu'un an plus tôt. Publié vers le 20 du mois suivant ; pendant le mois m on utilise les données jusqu'à m-2. Raison : plus d'importations nettes = plus de dollars à acheter au fixing. p=.14
E2. **Tendance du yen** : seulement si USDJPY à 9h55 la veille > moyenne des 200 derniers jours ouvrés. Raison : quand le yen baisse, les importateurs n'attendent plus et les exportateurs retiennent leurs dollars (avances et retards). p=.14
E3. **Écart de taux** : seulement si Trésor US 2 ans - Japon 2 ans < 2 points (connu deux jours avant). Raison : quand l'écart est grand, le dollar à terme est très en dessous du comptant, l'importateur se couvre à terme et n'achète plus au fixing. Prédiction : expliquerait à elle seule la baisse depuis 2022. p=.2
E4. **Déjà acheté** : seulement si USDJPY n'a pas monté entre 15h (veille ouvrée) et 0h Tokyo. Raison : si des devanceurs ont déjà acheté, il ne reste rien. p=.14
E5. **Grands jours de paiement** : seulement fin de mois, 20 et 10 (les échéances contractuelles les plus courantes au Japon), pas 5, 15, 25. p=.14
E6. **Gotobi couvert du dollar** : acheter USDJPY et acheter EURUSD pour (bêta) fois le montant, bêta = - pente du mouvement USDJPY sur EURUSD dans la même fenêtre sur 63 séances passées, borné entre 0 et 1. Raison : enlever les mouvements généraux du dollar, qui ne sont que du bruit autour du flux. Frais 1,4 + 0,6 x bêta. p=.28
Mesures descriptives prévues (pas des stratégies) : profil horaire par période ; gain divisé par l'agitation ; part du mouvement faite avant 0h (devanceurs) ; taille du pic absolu 9h50-9h56 ; rupture : date inconnue, test par permutation ; écart 2023-26 contre 2001-22 avec son incertitude ; mélange bayésien simple pour l'estimation actuelle.

## B. Flux japonais nouveaux ou datés (USDJPY)
N1. **NISA, début de mois** : 1er et 2e jours ouvrés du mois (ordre passé le 1er, change exécuté au fixing du lendemain, qui sert à la valeur du fonds), hors gotobi : acheter 0h -> 9h55. Le vrai test est 2024-26 ; 2001-2023 sert de témoin, où rien n'est attendu. p=.09
N2. **NISA, janvier** : 10 premiers jours ouvrés de janvier, hors gotobi (l'enveloppe annuelle se recharge). Acheter 0h -> 9h55. Vrai test 2024-26. p=.03
N3. **Fonds d'investissement (toshin)** : tous les jours ouvrés hors gotobi, acheter 0h -> 9h55, seulement si les achats nets de titres étrangers par les sociétés de fonds (ministère des Finances, mensuel) du mois m-2 dépassent 500 milliards de yens. p=.3
N4. **Fin d'exercice** : vendre USDJPY de 9h55 à T-10 jusqu'à 9h55 à T-2 (T = dernier jour ouvré de mars et de septembre ; le comptant se règle à J+2), puis l'acheter de 9h55 le 1er jour ouvré d'avril et d'octobre jusqu'à 9h55 le 10e. Raison : rapatriement avant clôture des comptes, puis nouveaux placements à l'étranger. p=.14
N5. **Dividendes versés aux étrangers** (30 % de la Bourse) : acheter USDJPY de 9h55 le 20 juin à 9h55 le 5 juillet, et du 1er au 10 décembre. p=.07
N6. **Coupons du Trésor US** : vendre USDJPY de 9h55 le 15 février, mai, août, novembre (ou jour ouvré suivant) à 9h55 trois jours ouvrés plus tard. p=.05
N7. **Veille de long congé** : dernier jour ouvré avant une fermeture de 3 jours ou plus (week-ends de trois jours, Golden Week, Obon n'est pas férié donc absent, Nouvel An) : acheter 0h -> 9h55. Raison : les paiements tombant pendant la fermeture sont avancés. p=.055
N8. **Purge des particuliers et interventions** : si USDJPY a perdu 1 % ou plus en 60 minutes, l'acheter une minute après, garder 24 h (une position à la fois ; si le marché est fermé au bout de 24 h, sortie au premier prix suivant). Raison : coupures automatiques des comptes à marge japonais ; c'est aussi la « suite d'une intervention ». p=.03
N9. **Swap du mercredi** : si écart de taux (Fed funds - Japon) > 1 point, acheter le mercredi de 9h55 Tokyo à 16h55 New York (les particuliers se placent pour toucher trois jours d'intérêts). p=.2
Non testé, décidé d'avance : adjudications de JGB (aucun acteur obligé de changer des yens ce jour-là) ; trou du lundi (déjà fait, seance n° 29) ; stratégie « après intervention officielle » (une dizaine d'épisodes seulement depuis 2010).

## C. Autres monnaies
C1. **Gotobi sur les croix** : panier égal AUDJPY, EURJPY, NZDJPY (NZD dès 2006), acheter 0h -> 9h55 les jours gotobi. Raison : les banques fixent toutes les devises sur le dollar-yen de 9h55. Financement : différence de taux ignorée pour EUR, AUD, NZD (prudent). p=.28
C2. **Impôt australien** : acheter AUDUSD de 9h à 16h Sydney les 3 derniers jours ouvrés jusqu'au 21 inclus (date mensuelle de paiement des impôts des grandes entreprises ; les mines gagnent des dollars US et paient en dollars australiens). p=.14
Séoul, Taipei, Bombay : pas de minute publique, pas de contrat liquide chez IBKR. Singapour (11h) : minute disponible mais aucun acteur forcé dont le SENS soit connu d'avance : pas d'essai.

## D. Le retour après 9h55
R1. **Retour court** : jours gotobi, vendre USDJPY 9h55 -> 11h55. ATTENTION : la durée de 2 h vient du profil déjà vu, ce test n'est donc pas vierge (la version 15h de « seance » avait échoué). p=.28
R2. **Retour du dollar, panier** : tous les jours ouvrés japonais, vendre le dollar contre JPY, EUR, AUD à parts égales, 9h55 -> 11h55 (Krohn-Mueller-Whelan : le dollar monte avant le fixing contre tout, puis rend). Frais 1,1 pb. p=1
R3. **Retour des croix** : jours gotobi, vendre le panier AUDJPY, EURJPY, NZDJPY 9h55 -> 11h55. Frais 2 pb. p=.28

Total : 20 idées + 2 témoins.

# DEUXIÈME VAGUE (écrite après la première, avant tout calcul des règles ci-dessous)
Constat vague 1 : aucun des cinq conditionnements n'est confirmé sur 2001-2010 ; rien de neuf ne passe le juge. Le financement est vérifié sur le vrai 6J (mercredi 3,35 pb mesurés pour 2,97 attendus, autres soirs 1,0 à 1,2 pour 0,99). Le chiffre de 2,3 pb depuis 2023 vient d'une sortie une minute trop tard (`verif/g.py` prend la minute étiquetée 9h55, qui se termine à 9h56 ; l'étiquette est le DÉBUT de la minute, vérifié sur l'emploi américain de 8h30).
E7. **Gotobi, marché calme** : seulement si l'agitation de la fenêtre sur 63 séances est sous sa médiane des 252 précédentes. Raison : à flux égal, le carnet calme laisse voir la poussée. Même critère de confirmation que E1-E5 (+3 pb, t > 1,5 sur 2001-10). p=.14
E8. **Gotobi, yen historiquement faible** : seulement si USDJPY (Fed, clôture deux jours avant) > sa moyenne de 5 ans. Raison : les couvertures anciennes des importateurs sont désactivées ou épuisées, ils achètent au comptant. Même critère. p=.14
V1. **Jeudi après le swap** : miroir de N9. Si écart de taux > 1 point, vendre USDJPY le jeudi de 7h15 à 9h55 Tokyo (les particuliers, intérêts touchés, referment). p=.2
V2. **Pic du fixing, contre** : tous les jours ouvrés japonais, si |9h50 -> 9h55| > 1,5 écart-type des 63 derniers jours, jouer contre de 9h56 à 10h30. Raison : les banques doivent exécuter dans la fenêtre à n'importe quel prix (Ito-Yamada : pics plus fréquents qu'à Londres). Frais 1,4 pb. p=.13
V3. **Trois derniers jours ouvrés avant le gotobi NISA** : rien. (idée abandonnée avant calcul : pas d'acteur identifiable.)
Total deuxième vague : 4 essais. Le début de mois NISA (N1) n'est PAS retouché : il est seulement mis en suivi.

## Contrôles du témoin corrigé T0b (1,4 pb, financement, risque 3 %), fixés d'avance
Un jour ouvré de retard ; entrées 23h (veille) et 2h ; sorties 9h45, 9h50, 9h56, 10h05 ; moyenne des 5 minutes 9h50-9h55 ; sans les 5 meilleurs jours ; par an ; corrélation avec chaque stratégie ; vrai 6J horaire 2024-26 à 9h et 10h ; frais d'équilibre.
