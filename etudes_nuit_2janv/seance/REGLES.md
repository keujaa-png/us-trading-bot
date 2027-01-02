# Dossier seance : effets dans la séance et dans la nuit. Règles écrites le 2 janv. 2027 AVANT tout résultat.

## Conventions communes
- Marchés : NQ = histdata NSXUSD minute (2010-2022, à valider contre SPY) puis nq.pkl (2023-2026). FX = FXCM minute, milieu bid/ask, 2012-2026 (heure UTC). GEX = /tmp/nuit/dix.csv, valeur de la VEILLE.
- Heures en heure locale de la place (New York, Londres, Paris, Tokyo), donc l'heure d'été est gérée par fuseau.
- P(T) = dernière clôture minute avant T. Un signal utilise P(T) ; l'ordre est exécuté à P(T+1 min). Sortie 16h = P(15:59). Séances raccourcies (fermeture 13h) : pas de trade pour toute règle qui finit après 13h. Changement de contrat NQ au milieu d'un trade : trade annulé (gain 0, frais gardés).
- Gain attribué à la séance US de sortie (ou suivante). Pas d'argent immobilisé (contrats), donc gain = en plus du cash.
- Frais aller-retour : NQ 1,25 point depuis 2018 (1 point + commission), 0,75 point avant ; jamais moins de 0,5 pb. FX : 1 pb (EURUSD, USDJPY), 1,4 pb (GBPUSD, AUDUSD). x2 pour le test.
- Taille : min(2, 5 % / (agitation annuelle sur 63 séances du mouvement du marché pendant la fenêtre du trade, connue la veille x racine(p))) ; p = part des séances où la règle est active, fixée d'avance ci-dessous (1 si tous les jours).
- « 1 écart-type » = écart-type du même mouvement sur les 63 séances précédentes.

## Idées
1. **Dérive 8h-9h Paris** : acheter NQ 8h-9h heure de Paris (2h-3h New York), tous les jours. Qui paie : les teneurs de marché rémunérés pour porter la nuit le stock des vendeurs de 16h. p=1. (Boyarchenko-Larsen-Whelan ; les auteurs disent eux-mêmes en 2026 qu'elle a disparu depuis 2021.)
2. **Dérive après vente** : pareil, seulement si la séance US d'avant (9h30-16h) était en baisse. p=0,45.
3. **Autour de l'ouverture européenne** : acheter NQ 23h30-3h30 New York, tous les jours (Bondarenko-Muravyev, incertitude résolue par les Européens). p=1.
4. **Gotobi** : jours 5, 10, 15, 20, 25 et dernier jour ouvré du mois (avancé au jour ouvré japonais précédent si férié) : acheter USDJPY de 0h à 9h55 Tokyo. Qui paie : les importateurs japonais qui règlent leurs factures en dollars au fixing. p=0,28.
5. **Après le fixing de Tokyo** : tous les jours ouvrés japonais, vendre USDJPY de 9h55 à 15h Tokyo (Krohn-Mueller-Whelan, retour après le fixing). p=1.
6. **W des fixings** : panier EURUSD, GBPUSD, AUDUSD, JPYUSD égal ; vendeur de devises contre dollar de 8h à 14h15 Paris, acheteur de 16h Londres à 17h New York. p=1, frais de deux aller-retours.
7. **Fixing de Londres de fin de mois** : dernier jour ouvré du mois, si le S&P du mois (jusqu'à la veille) est positif : acheter le panier EUR, GBP, AUD, JPY contre dollar de 8h à 16h Londres ; l'inverse s'il est négatif (les fonds étrangers rééquilibrent leurs couvertures ; Melvin-Prins). p=0,048.
8. **Après le fixing de fin de mois** : même jour, position inverse de 16h Londres à 16h Londres le lendemain ouvré. p=0,048.
9. **Clôture européenne** : à 11h30 New York, jouer contre le mouvement 9h30-11h30 s'il dépasse 1 écart-type ; sortie 13h. p=0,3.
10. **Repli de midi** : si 12h-13h30 est de sens contraire à 9h30-12h, reprendre le sens du matin de 13h30 à 16h (gros ordres suspendus pendant le déjeuner). p=0,5.
11. **Première demi-heure, jours agités** : sens de veille 16h-10h, joué de 15h30 à 16h, seulement si l'agitation minute de 9h30-10h est dans le tiers haut de 63 séances (Gao, Han, Li, Zhou). p=0,33.
12. **Première demi-heure, gros volume** : pareil, volume 9h30-10h dans le tiers haut. SPY 2008-2020 puis NQ 2023-26. p=0,33.
13. **GEX bas, suivre** : dernière heure 15h-16h dans le sens de veille 16h-15h si le GEX de la veille est sous le 20e centile de 252 séances (vendeurs d'options qui couvrent dans le sens du marché ; Baltussen et al.). p=0,2.
14. **GEX haut, contre** : dernière heure contre le mouvement si GEX de la veille au-dessus du 80e centile. p=0,2.
15. **ETF à levier** : si |veille 16h-15h30| > 1,5 %, suivre de 15h30 à 16h (rééquilibrage obligé ; Cheng-Madhavan). p=0,2.
16. **Contrecoup de la dernière demi-heure** : si |15h30-16h| > 1 écart-type, jouer contre de 16h à 10h le lendemain (pression de prix qui se résorbe). Entrée 15h59. p=0,25.
17. **Annonce de 10h** : si |10h00-10h02| > 3 fois la médiane 63 séances du même mouvement, suivre jusqu'à 10h30. p=0,12.
18. **Annonce de 8h30** : si |8h30-8h32| > 3 fois sa médiane 63 séances, suivre jusqu'à 9h29. p=0,2.
19. **Saisonnalité apprise** : pour chaque heure pleine x jour de la semaine, acheter (vendre) NQ si le t de la moyenne des 250 dernières séances (environ 50 observations) dépasse +2 (-2). Évalué sans anticipation. Taille sur l'agitation de la journée entière, p=0,1.
20. **Même demi-heure** : chaque demi-heure de 9h30 à 16h, sens de la somme des mêmes demi-heures des 20 séances passées (Heston-Korajczyk-Sadka). Frais seulement quand la position change. p=1, agitation 9h30-16h.
21. **Forte nuit confirmée** : si |16h-9h30| > 1 écart-type et 9h30-10h dans le même sens, suivre de 10h à 16h. p=0,15.
22. **L'Asie suit** : si |séance US 9h30-16h| > 1 écart-type, suivre de 20h à 2h New York. p=0,3.
23. **Cassure de Londres** : EURUSD, GBPUSD, USDJPY : première sortie de la fourchette 0h-8h Londres entre 8h et 12h, suivre jusqu'à 16h Londres ; tiers du capital par paire. p=0,9.
24. **Monnaies locales** : vendre EURUSD et GBPUSD 8h-16h Londres, les acheter 16h-21h Londres ; acheter USDJPY 9h-15h Tokyo (Breedon-Ranaldo : chacun achète des devises pendant ses heures de bureau). p=1.
25. **Delta du matin** (2023-2026 seulement, hors juge) : si |acheteurs - vendeurs| / volume sur 9h30-10h30 est dans le tiers haut de 63 séances, suivre le sens de 10h30 à 16h. p=0,33.

Contrôle hors échantillon éventuel : ES/SPXUSD, SPY 2008-2021, Yahoo 60 minutes 2024-2026.

## Précisions techniques (ajoutées avant tout résultat, après contrôle des horaires seulement)
- histdata n'est pas en EST fixe comme annoncé : calé contre SPY et NQ, le fichier est à l'heure de New York jusqu'à fin 2018, puis à l'heure de Londres moins 5 h depuis 2019. Converti ainsi.
- FXCM est en UTC (pics à 8h30 New York hiver comme été). Semaines absentes : 18-31 de 2026, 35 et 51-53 de 2024, 1-2 et 29-30 de 2025 : pas de trade.
- Prix périmé de plus de 30 min : pas de trade. Gotobi un lundi : marché fermé à 0h Tokyo, donc achat à 7h15 Tokyo.
- Règle 23 : cassure jugée sur la clôture minute, exécutée une minute après.
- Règle 6, 24 : agitation mesurée sur le gain brut de la règle elle-même (toujours active). Règle 24 : un tiers par devise. Le vendredi, sortie 16h55 New York au lieu de 17h.

# DEUXIÈME VAGUE (écrite après les résultats de la première, avant tout calcul des règles ci-dessous)
Constat vague 1 : rien de retenu par le juge ; le gotobi (règle 4) échoue seulement sur la perte maximale (-13,2 % contre -12,3 %). On complète ses données SANS toucher la règle : histdata USDJPY 2001-2011 (jamais regardé, vrai hors échantillon) et trous de FXCM 2024-2026 bouchés par histdata. Les deux sources concordent (corrélation minute 0,98-0,99).
26. **Gotobi, le retour** : les mêmes jours gotobi, vendre USDJPY de 9h55 à 15h Tokyo (la demande forcée du fixing s'arrête, le prix revient). p=0,28. 1 pb.
27. **Nuit européenne après vente, marché nerveux** : NQ 23h30-3h30, seulement si la séance d'avant a baissé ET VIX de la veille > 20 (le modèle des auteurs : gain = déséquilibre x variance). p=0,15.
28. **Stocks de pétrole** : mercredi 10h30 New York (jeudi 11h si un férié US tombe du lundi au mercredi), suivre WTI dans le sens de 10h30-10h35 (11h-11h05) jusqu'à 14h30. histdata WTIUSD. Frais 0,015 $ par baril. p=0,2.
29. **Trou du dimanche, devises** : si |dimanche 17h15 contre vendredi 16h55| > 0,2 %, jouer contre de dimanche 17h20 à lundi 8h Londres ; 4 paires, un quart chacune ; VRAIS prix acheteur/vendeur FXCM à l'entrée. p=0,1.
30. **GEX bas, suivre, sur le S&P** : règle 13 exactement, mais sur le S&P (histdata SPXUSD), le marché dont vient le GEX. Frais 0,34 point. p=0,2.
31. **Matinée européenne contre** : si |NQ 3h-9h| > 1 écart-type, jouer contre de 9h30 à 11h30 (la liquidité américaine absorbe la pression de l'Europe). p=0,3.

## Contrôles du gotobi, fixés d'avance
Entrées voisines 22h (veille), 23h, 2h, 4h ; sorties voisines 9h30, 9h45, 10h05, 10h15 ; jours voisins : le lendemain ouvré (retard d'un jour), placebo 3-8-13-18-23-28 ; sans la fin de mois ; report au jour ouvré suivant au lieu du précédent ; placebo EURUSD, contrôle EURJPY ; vrais bid/ask FXCM ; exécution 5 min plus tard ; sans les 5 meilleurs jours.
