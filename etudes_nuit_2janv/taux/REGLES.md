# Règles écrites AVANT tout résultat (famille taux / Trésor / plomberie) — vague 1

Conventions communes, identiques partout :
- Poche du juge : agitation visée 5 %, taille max 2, frais 1 pb par unité échangée (2 pb pour un écart à deux pattes), roulement 0,0008/an pour un pari directionnel sur obligations (faisable en contrats ZN), coût d'emprunt 0,3 %/an pour un écart d'ETF.
- « ex(X) » = gain de l'ETF X moins le cash. « couvert(X|Y) » = ex(X) - b x ex(Y), b = bêta de X sur Y sur 63 séances, connu la veille.
- z_n(x) = (x - moyenne des n dernières valeurs) / écart-type des n dernières valeurs.
- Dates de publication : adjudications 13 h le jour même (avant la clôture) ; bilan Fed H.4.1 du mercredi publié jeudi 16 h 30 -> signal à la clôture du vendredi (décalage 2) ; compte du Trésor (DTS) du jour D publié D+1 à 16 h -> clôture D+2 ; positions des primary dealers du mercredi publiées le jeudi de la semaine suivante 16 h 15 -> clôture du vendredi (décalage 7) ; taux CMT, MOVE, point mort d'inflation : décalage 1 ; SOFR/EFFR publiés D+1 au matin -> décalage 2 ; taux hypothécaire Freddie Mac du jeudi midi -> décalage 1 ; courbe zéro-coupon de la Fed (GSW) -> décalage 6.
- 1 règle = 1 essai. Aucune retouche après résultat.

A. Demande et offre de dette
1. Demande à l'adjudication (suite de mouvement). Raison : l'adjudication révèle la demande des gros acheteurs, les autres s'ajustent lentement. Adjudications nominales 5, 7, 10, 20, 30 ans (réouvertures comprises). Score = moyenne de z(couverture) et de -z(taux le plus haut - taux médian), contre les 12 précédentes de même échéance (6 min.), borné à +/-2. Signal = moyenne des scores des 5 dernières séances / 2, borné à +/-1. Actif : IEF.
2. Part des primary dealers (prime de stockage). Raison : quand les dealers doivent absorber, ils exigent un prix bas et se font payer ensuite. z(part acceptée des primary dealers / montant concurrentiel) contre les 12 précédentes, même échéance. Signal = moyenne des z bornés des 10 dernières séances / 2 (positif = acheter). Actif : IEF.
3. Banques centrales étrangères. Raison : acheteurs insensibles au prix, lents et persistants. Variation sur 13 semaines des Treasuries en garde à la Fed (WMTSECL1), z sur 156 semaines. Signal = signe. Actif : IEF.
4. Stock des dealers (prime de risque). Raison : des dealers chargés en duration doivent être payés pour la porter. Position nette en coupons : 3-6 ans x4 + 6-11 ans x7,5 + plus de 11 ans x16, z sur 156 semaines, borné à +/-1, positif = acheter. Actif : IEF.
5. Stock des dealers par échéance. Même raison, mais neutre au niveau des taux. z sur 156 semaines de chaque tranche (3-6, 6-11, >11). Long l'ETF de la tranche où le z est le plus haut (IEI, IEF, TLT), vendeur de celle où il est le plus bas, à agitation égale (63 séances).
6. Surprise d'offre. Raison : une hausse de taille annoncée pèse sur les prix pendant que les dealers se couvrent. À l'annonce de chaque adjudication nominale de 2 à 30 ans : duration x (taille - taille moyenne des 3 précédentes de même échéance et même type neuf/réouverture), cumulée sur 20 séances. Signal = -signe (0 si aucun changement au-delà de 1 % du volume). Annonce publiée dans la matinée ; on prend la clôture du jour d'annonce. Actif : IEF.

B. Liquidité
7. Liquidité nette. Bilan Fed - compte du Trésor - RRP, variation 13 semaines. Signal = signe, long ou vendeur SPY. Raison : réserves bancaires = capacité de financement du risque.
8. Compte du Trésor rapide. Variation 10 séances du compte du Trésor / réserves bancaires, z sur 252 séances. Signal = -z/1 borné à +/-1 sur SPY. Raison : impôts et émissions aspirent des réserves, puis les dépenses les rendent.
9. Impulsion budgétaire. Déficit de caisse cumulé sur 65 séances (émissions - remboursements - variation du compte du Trésor), moins la même somme un an plus tôt. Signal = signe sur SPY. Raison : argent versé au secteur privé.
10. Tension repo. SOFR (avant avril 2018 : enquête repo des primary dealers) moins taux sur les réserves (IOER/IORB). Médiane de 5 séances - médiane de 60 séances > 5 pb => vendeur SPY, sinon rien. Départ : oct. 2008. Raison : un financement tendu force les fonds à levier à vendre.
11. Bilan des dealers en fin de trimestre. Vendeur des produits à écart (LQD couvert par IEF et MBB couvert par IEF, moitié-moitié) pendant les 5 dernières séances du trimestre, acheteur pendant les 5 premières du suivant. Raison : maquillage de bilan.

C. Prêts hypothécaires
12. Duration des MBS (Hanson 2014 ; Malkhozov et al. 2016). Bêta 63 séances de MBB sur IEF, z sur 756 séances borné à +/-1, positif = acheter IEF. Raison : quand les MBS s'allongent, le marché doit absorber plus de duration et se fait payer.
13. Flux de couverture de convexité. Variation du 10 ans sur 20 séances < -30 pb => acheter IEF 10 séances, > +30 pb => vendre 10 séances (le dernier signal l'emporte). Raison : les détenteurs de MBS courent après leur duration.
14. Écart hypothécaire. Taux 30 ans Freddie Mac - moyenne des taux 5 et 10 ans, au-dessus de sa moyenne de 52 semaines => acheter MBB couvert par IEF, sinon rien. Raison : prime de refinancement payée par les emprunteurs, large quand les acheteurs manquent.
15. MBS après un pic de MOVE. MOVE au-dessus de sa moyenne 252 séances ET sous sa moyenne 21 séances => acheter MBB couvert par IEF. Raison : le MBS est vendeur de volatilité, on la vend une fois le pic passé.

D. Volatilité et primes
16. Prime de variance des taux (Choi, Mueller, Vedolin 2017). MOVE / (écart-type 21 séances des variations du 10 ans, en pb, annualisé), au-dessus de sa médiane 252 séances => acheter IEF, sinon vendre.
17. MOVE en avance sur les actions. Variation log 20 séances du MOVE moins celle du VIX, z sur 252 ; z > 1 => vendeur SPY 10 séances, z < -1 => acheteur 10 séances.
18. Cochrane-Piazzesi glissant. Courbe GSW mensuelle depuis 1971 ; gain excédentaire à 12 mois du zéro-coupon 10 ans régressé sur (taux 1 an, taux à terme 1 an dans 2 ans, dans 4 ans), fenêtre croissante, uniquement des gains déjà réalisés. Signal = prévision / écart-type des prévisions passées, borné à +/-1, revu en fin de mois. Actif : IEF.
19. Portage + descente de courbe neutre en duration. Fin de mois ; pour SHY (1,9 an), IEI (4,5), IEF (8,5), TLT (25) : [taux - taux 3 mois + duration x pente locale] / (duration x agitation des variations du taux sur 252 séances). Long le meilleur, vendeur du moins bon, à agitation égale (63 séances). Durations 1,85 / 4,2 / 7,4 / 16,5.
20. Vingt ans orphelin. F = taux 20 ans - moyenne(10 ans, 30 ans), z sur 252. Signal = z/2 borné à +/-1, positif = acheter TLH couvert par IEF et TLT (régression à deux bêtas, 126 séances). Raison : le 20 ans n'a pas d'acheteur naturel, l'écart revient.
21. Courbe selon le cycle de la Fed (Cieslak 2018 : erreurs d'anticipation). EFFR - EFFR d'il y a 126 séances < -10 pb => pentification (long SHY, vendeur IEF, à agitation égale) ; > +10 pb => aplatissement ; sinon rien.
22. Point mort d'inflation, retour. Point mort 10 ans, z sur 252. Signal = -z/2 borné à +/-1 sur TIP couvert par IEF. Raison : prime de liquidité des TIPS gonflée en stress puis rendue.

E. Divers
23. Retenues à la source. Somme 60 séances des impôts retenus sur salaires, croissance sur un an, moins la même croissance 60 séances plus tôt. Accélération => vendre IEF ; ralentissement => acheter. Raison : mesure quotidienne des salaires, peu suivie.
24. Émissions d'entreprises. LQD couvert par IEF : vendeur les 10 premières séances de janvier, mai et septembre (gros mois d'émissions), acheteur les 10 dernières séances d'août et de décembre. Raison : concession puis disette de papier.
25. Automne obligataire (Kamstra, Kramer, Levi 2015 : pic en octobre, creux en avril). Acheteur d'IEF d'août à novembre, vendeur de février à mai. Raison annoncée : aversion au risque saisonnière.

Écartés d'avance, non codés : jours d'achats de la Fed (aucun achat de coupons depuis 2022, infaisable aujourd'hui) ; écart de swap (série FRED arrêtée en 2016) ; HYG/BAMLH0A0HYM2 (historique FRED limité à 2024) ; rachats du Trésor (depuis 2024 seulement) ; prime de terme THREEFYTP10 (ré-estimée sur tout l'échantillon = anticipation).

Correction de taille faite AVANT tout résultat (seules les dates de début et l'agitation des poches avaient été regardées) : règles 1, 2, 20 et 22, la division par 2 du signal est retirée (la poche n'atteignait que 1,6 à 2 % d'agitation au lieu de 5 %). Mêmes signaux, mêmes bornes à +/-1.

# Vague 2 (écrite après l'échec de la vague 1, avant tout résultat de la vague 2) — 9 règles, dernière vague
Ce que la vague 1 a montré : aucune règle retenue. Le signe de la règle 1 est sorti nettement à l'envers (Sharpe -0,50 et -1,23). L'inverser sur les mêmes adjudications serait de la triche ; on ne peut le tester que sur des adjudications non utilisées, d'où W1.

W1. Retour après adjudication, échantillon neuf. Adjudications de TIPS seulement (autres semaines que les nominales). Même score que la règle 1 (couverture et dispersion contre les 12 précédentes de même échéance), signe inversé, 5 séances, borné à +/-1, IEF. Raison : pression de prix temporaire, la forte demande du jour manque ensuite.
W2. Portage connu des TIPS. L'inflation créditée en mois M (IPC brut de M-2 / M-3, publié au milieu de M-1, jamais révisé) est connue à la fin de M-1. Supérieure au point mort 5 ans / 12 => acheter STIP (TIPS 0-5 ans) couvert par IEI (bêta 63) pendant le mois M, sinon vendre. Raison : les porteurs d'ETF regardent le rendement affiché, pas la saisonnalité de l'IPC brut.
W3. Essence et TIPS courts. Prix de l'essence à la pompe (GASREGW, lundi, publié le soir même -> clôture du mardi), variation 4 semaines > 0 => acheter STIP couvert par IEI, < 0 => vendre. Raison : répercussion lente dans l'inflation attendue courte.
W4. Pari contre la duration (Frazzini et Pedersen 2014). Toujours acheteur de SHY avec levier, vendeur de TLT, à agitation égale (63 séances). Raison : les fonds de pension sans levier surpaient les longues échéances.
W5. Règlements du Trésor et actions. Argent frais par jour de règlement = montants adjugés réglés ce jour - titres arrivant à échéance ce jour (tiré des adjudications, connu la veille). z sur 252 séances > 1 => vendeur SPY ce jour-là, < -1 => acheteur. Raison : les dealers doivent financer le papier, puis les remboursements reviennent sur le marché.
W6. Taux et secteurs. Variation du 10 ans sur 20 séances > 0 => acheter les banques (KBE), vendre les services publics (XLU), à agitation égale ; < 0 => l'inverse. Raison : bénéfices révisés lentement quand les taux bougent.
W7. Retour à 5 séances sur IEF. Signal = -(gain 5 séances / agitation 5 séances) borné à +/-1. Raison : depuis les règles de bilan, les dealers absorbent lentement les gros flux.
W8. Taux hypothécaire et constructeurs. Taux Freddie Mac, variation 4 semaines < 0 => acheter XHB couvert par SPY (bêta 63), > 0 => vendre. Raison : demande de logement révisée lentement.
W9. Liquidité nette et valeurs spéculatives. Même signal que la règle 7, sur SPHB (fort bêta) couvert par SPY. Raison : la liquidité touche d'abord les actifs spéculatifs ; sans pari sur le sens du marché.
