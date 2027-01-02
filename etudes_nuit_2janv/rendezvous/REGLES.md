# Dossier rendezvous : flux forcés à heure connue sur le S&P et le Nasdaq. Règles écrites le 2 janv. 2027 AVANT tout résultat.

## Conventions communes
- Séries : S&P = histdata SPXUSD minute (14 nov. 2010 - 13 nov. 2026), recalé (corrélation 5 min avec SPY et NQ maximale à décalage zéro chaque année, semaines d'heure d'été décalées comprises) ; avant, SPY minute 2008-2010 (séance seulement), jamais mélangé dans un même trade. Nasdaq = NQ_long (histdata 2010-2022, vrai contrat NQ 2023-2026).
- Heures de New York. P(T) = dernière clôture minute avant T. Sortie « clôture » = P(15:59). Entrée sans signal (calendrier connu) = P(heure dite). Entrée avec signal lu à T = P(T+1 min).
- Séances raccourcies (fermeture 13h) : pas de trade pour toute règle dont une jambe finit après 13h. Prix périmé de plus de 30 min ou changement de contrat : pas de trade.
- Frais aller-retour : S&P 0,34 point (un échelon ES + commission), au moins 0,6 pb ; Nasdaq 0,75 point avant 2018, 1,25 ensuite, au moins 0,6 pb. Par jambe. x2 pour le test.
- Nuits sur CFD : on retire le cash (portage) quand on est acheteur, rien n'est ajouté quand on est vendeur. Nuits SPY 2008-2010 : dividende rajouté.
- Taille : min(2, 5 % / (agitation annuelle sur 63 séances du même mouvement mesuré tous les jours, connue la veille x racine(p))), p = part des séances où la règle joue, fixée ci-dessous.
- « 1 écart-type » = écart-type du même mouvement sur les 63 séances précédentes.
- 3e vendredi : si férié, la séance précédente (règle CBOE). VIX : mercredi 30 jours avant le 3e vendredi du mois suivant (avancé d'une séance si férié).
- S&P par défaut ; Nasdaq seulement quand la raison économique le désigne.

## Idées (21)
1. **Pic du 3e vendredi** (Baltussen, Terstegge, Whelan, échantillon 2003-2021 : 27 pb par mois). Qui paie : les teneurs de marché doivent racheter du delta pendant la nuit avant l'enchère de règlement du vendredi 9h30 (charm), puis l'achat s'arrête. S&P : achat jeudi 16h, vente et retournement vendredi 9h30, rachat à la clôture. p=0,048.
2. **Règlement du VIX** : le mercredi à 9h30, les couvreurs de contrats VIX achètent ou vendent le panier d'options S&P à l'enchère, leurs contreparties couvrent le delta. Jouer contre le mouvement mardi 16h - mercredi 9h30, de 9h31 à 12h. S&P. p=0,048.
3. **Grands soirs de clôture** : rééquilibrage S&P trimestriel (3e vendredi mars, juin, sept., déc.), Russell (4e vendredi de juin ; 2e vendredi de novembre depuis 2026), MSCI (dernière séance de fév., mai, août, nov.). Les fonds indiciels exécutent à la clôture quel que soit le prix. Jouer contre le mouvement 15h30-15h59, de 16h01 à 10h le lendemain. S&P. p=0,036.
4. **Pensions, dernière heure du mois** : dernière séance du mois, si |S&P du mois - Trésor 7-10 ans du mois| (SPY, IEF, jusqu'à la veille) > 1 % : jouer contre l'écart de 15h à la clôture. S&P. p=0,035.
5. **Pensions, le lendemain** : même signal, sens inverse (la pression s'arrête), de 16h01 à la clôture du lendemain. S&P. p=0,035.
6. **Première séance du mois** : les versements d'épargne (401k, plans programmés) s'exécutent à l'ouverture du premier jour. Achat la veille 16h, vente et retournement à 9h30, rachat à 12h. S&P. p=0,048.
7. **Accrochage aux prix ronds** (Golez-Jackwerth ; Ni-Pearson-Poteshman) : jours d'échéance d'options S&P à 16h (vendredis ; mercredis depuis le 2 mars 2016 ; lundis depuis le 22 août 2016 ; mardis depuis le 19 avril 2022 ; jeudis depuis le 12 mai 2022 ; dernière séance du mois depuis juillet 2014). À 15h, si le multiple le plus proche (25 points sous 3000, 50 au-dessus) est à moins de 0,25 %, jouer vers ce prix jusqu'à 15h59. Les teneurs acheteurs d'options couvrent vers le prix d'exercice. p=0,2.
8. **Déséquilibres de clôture** : publication NYSE à 15h45 jusqu'au 31 mars 2019, 15h50 ensuite. Si le mouvement des 2 premières minutes dépasse 1 écart-type, le suivre jusqu'à 15h59 (ordres au prix de clôture irrévocables). S&P, tous les jours. p=0,3.
9. **Rachats d'actions autorisés seulement de 9h35 à 15h50** (règle 10b-18) : S&P acheteur de 10h à 15h49 quand la fenêtre est ouverte (du 25 du premier mois au 14 du dernier mois du trimestre), vendeur aux mêmes heures sinon. p=1.
10. **Fed, conférence** : réunions avec conférence depuis mars 2013 (communiqué 14h, conférence 14h30) : jouer contre le mouvement 13h59-14h29, de 14h31 à 15h59 (Narain-Sangani : la conférence défait la première réaction). S&P. p=0,025.
11. **Fed, le lendemain** : jouer contre le mouvement 13h59-15h59 du jour de Fed, le lendemain de 9h31 à 15h59 (débouclage des couvertures prises avant la Fed). S&P. p=0,032.
12. **Inflation et emploi, à l'ouverture** : jours d'inflation et d'emploi, si |8h29-9h29| > 1 écart-type, jouer contre de 9h31 à 12h (la nuit peu liquide exagère, la liquidité de la séance absorbe). S&P. p=0,06.
13. **Adjudications 10, 20, 30 ans à 13h** : les primary dealers, obligés de prendre le papier, vendent avant et rachètent après (Lou-Yan-Zhang) ; le Nasdaq est l'action la plus sensible aux taux longs. Nasdaq vendeur de 9h31 à 12h59, acheteur de 13h02 à 15h59. p=0,13.
14. **Réaction à l'adjudication** : mêmes jours, si |12h59-13h02| du Nasdaq > 1 écart-type, suivre de 13h03 à 15h59 (les dealers mal servis ou chargés se couvrent). p=0,05.
15. **Appels de marge** : lendemain d'une séance S&P (clôture à clôture) en baisse de plus de 1 écart-type : les ventes forcées des comptes sur marge tombent le matin ; achat à 11h, sortie 15h59. p=0,12.
16. **Baisse du lundi** : première séance de la semaine en baisse de vendredi 16h à 10h30 : achat 10h31, sortie 15h59 (rachats de fonds et appels de marge du week-end exécutés le matin). S&P. p=0,09.
17. **Retour de long week-end** : première séance après un week-end de 3 jours ou plus : jouer contre l'écart clôture - 9h30, de 9h31 à 12h (ordres accumulés exécutés à l'ouverture). S&P. p=0,03.
18. **Jours d'impôt** : 15 janv., mars, avril, juin, sept., déc. (ou jour ouvré suivant) : ménages et entreprises vendent pour payer. S&P vendeur de 9h31 à 15h59 la veille et le jour même. p=0,048.
19. **Course au cash de fin de mois** (Etula, Rinne, Suominen, Vaittinen) : dernière séance où une vente est réglée avant la fin du mois : J-3 jusqu'au 4 sept. 2017, J-2 jusqu'au 27 mai 2024, J-1 depuis (J = dernière séance). S&P vendeur ce jour-là de 9h31 à 15h59, puis acheteur jusqu'à la clôture du lendemain. p=0,048.
20. **Marquage de fin de mois** (Carhart et al. ; Ben-David et al.) : les gérants poussent leurs titres dans les dernières minutes du mois. Nasdaq : achat 15h30-15h59 la dernière séance du mois, puis vente de 16h01 à 10h le lendemain. p=0,048.
21. **Fonds de calls couverts** (indices BXM et BXN : nouveau call vendu au prix moyen 11h30-13h30 le 3e vendredi) : leurs contreparties vendent du Nasdaq pendant ces deux heures. Nasdaq vendeur de 11h30 à 13h30 le 3e vendredi. p=0,048.

## Contrôles fixés d'avance pour toute RETENUE
Un jour de retard (même règle la séance suivante, doit disparaître) ; heures voisines d'entrée et de sortie (deux de chaque côté) ; placebo (vendredis 1, 2, 4 ou autre date équivalente) ; autre indice (Nasdaq si S&P et inversement) ; vrai contrat NQ 2023-2026 ; chaque jambe à part ; gain par opération 2008-10, 2011-18, 2019-22, 2023-26 ; sans les 5 meilleurs jours ; corrélation avec chaque stratégie du robot ; exécution 1 min plus tard.

## Non testable ici (dit d'avance)
- Roll trimestriel (écart entre deux échéances) : pas d'historique minute des deux contrats. Collar de JPMorgan : 4 dates par an depuis 2017, ne peut pas atteindre +1 point/an. Rachats d'actions : par entreprise, pas de données de fenêtres réelles.

# DEUXIÈME VAGUE (écrite après les 21 résultats, avant tout calcul des règles ci-dessous et avant tout diagnostic des règles 1 et 19)
Constat vague 1 : rien de retenu. Règle 1 (pic du 3e vendredi) : +16 pb net par mois mais -6 pb depuis 2023, juste après la publication ; perte maximale -13,1 % contre -12,3 %. Règle 19 (course au cash) : +15 pb par opération, les trois périodes positives, t=2,9, mais perte maximale -16,0 %. Avec 21 essais, un t de 2,9 n'est pas une preuve : il faut un vrai hors échantillon. Les places étrangères n'ont jamais été regardées ici.
Données : histdata JPXJPY, GRXEUR (DAX), ETXEUR (Euro Stoxx), UKXGBP (FTSE), AUXAUD (ASX), HKXHKD, téléchargés par l'agent « bourses » (lecture seule), recalés par moi sur leur heure d'ouverture avant tout résultat.
Frais aller-retour : DAX, Euro Stoxx, FTSE 1,5 pb ; Nikkei, ASX 2 pb ; Hang Seng 2,5 pb. Chaque place : cible 2,5 %, taille maxi 1 ; on additionne les places. Gain daté de la première séance US à partir de la date locale de sortie.

22. **Pic avant règlement, places étrangères** : même mécanisme que la règle 1. Achat à la clôture de la veille, vente et retournement à l'heure du règlement mensuel, rachat à la clôture. Nikkei : 2e vendredi, 9h00 Tokyo ; DAX : 3e vendredi, 13h00 Francfort ; Euro Stoxx : 3e vendredi, 12h00 Francfort ; FTSE : 3e vendredi, 10h15 Londres ; ASX : 3e jeudi, 10h10 Sydney. Si férié : séance précédente. p=0,048 par place.
23. **Course au cash, places étrangères** : règle 19 mot pour mot avec le délai de règlement de chaque place. Dernière séance de vente = J-k : DAX k=2 ; Euro Stoxx et FTSE k=3 jusqu'au 5 oct. 2014, 2 ensuite ; Nikkei k=3 jusqu'au 15 juil. 2019, 2 ensuite ; ASX k=3 jusqu'au 6 mars 2016, 2 ensuite ; Hang Seng k=2. Vendeur ce jour-là de l'ouverture à la clôture, puis acheteur jusqu'à la clôture suivante. p=0,096 par place.
24. **Course au cash, calendrier exact de l'article** (Etula et al. : avec un règlement à 3 jours, baisse de J-8 à J-4, rebond de J-3 à J+3) : SPY quotidien depuis 1999, vendeur pendant les séances J-k-5 à J-k-1, acheteur de J-k à J+3, k = 3, 2, 1 selon l'époque. Frais 1 pb par unité échangée. p=1 (taille sur l'agitation quotidienne).
25. **Assignations du lundi** : les vendeurs d'options sur actions et ETF sont assignés le samedi qui suit le 3e vendredi et régularisent le lundi matin (vente forcée des titres reçus après une baisse, rachat des titres livrés après une hausse). Première séance suivante : suivre le sens du S&P depuis le 3e vendredi précédent, de 9h31 à 11h. S&P. p=0,048.
26. **Toutes les règles de la vague 1 ensemble**, sans tri : moyenne des 21 gains, ramenée à 5 % d'agitation avec le passé seulement (`panier` du juge).
Écarté d'avance faute de dates suffisantes pour +1 point/an : séances raccourcies (2 à 3 par an), collar de JPMorgan (4 par an).

Diagnostics prévus pour les règles 1 et 19 (aucun ne peut les repêcher à lui seul) : chaque jambe à part, autres vendredis, Nasdaq, vrai contrat NQ 2023-2026, table jour par jour autour de la date limite de règlement par époque (l'effet doit se déplacer avec le règlement), closes SPY 1999-2010 jamais regardés, risque réduit à 2 % et 3 %.

## Précisions avant calcul de la 2e vague (21h10)
- Règle 22 ABANDONNÉE avant tout calcul : l'agent « bourses » teste déjà exactement ce mécanisme (ses règles B04 et B05). Voir son rapport.
- Règle 23 : l'agent « bourses » a trouvé que le fichier GRXEUR contient l'Euro Stoxx du 15 juin 2020 au 1er déc. 2023, et qu'ETXEUR s'arrête en 2019. Places retenues : continent (GRXEUR, k=2 tout du long), CAC (k=3 jusqu'au 5 oct. 2014, 2 ensuite), FTSE, Nikkei, ASX, Hang Seng. Jambe de séance sur le CFD minute (ouverture + 1 min -> clôture) ; jambe de nuit clôture à clôture sur l'indice officiel Yahoo (évite les sauts d'échéance). Cible par place 2,5 %, maxi 1.
- Diagnostic règle 1 : le Nasdaq-100 (dont les options se règlent aussi le 3e vendredi à l'ouverture, et pour lequel l'article trouve la même chose) sort plus net que le S&P (+30 pb par mois, +18 pb depuis 2023, perte maximale -13,0 %). Ce n'était PAS la règle écrite : il compte comme un essai de plus, choisi après coup entre deux indices. Contrôles complets faits sur les deux.
