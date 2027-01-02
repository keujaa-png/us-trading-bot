# Jamais testé : autres pays, taux, primes, calendrier (2 janv. 2027, question de Jack)
Scripts `neuf.py` (39 règles écrites avant les résultats), `neuf2.py`, `neuf3.py` (vérifications écrites après, donc plus suspectes). Référence : robot IBKR x1 actuel, +49,8 %/an, perte max 13,1 %, 2011-26.

Premier passage, 5 % d'agitation par idée : **aucune des 40 règles ne passe tous les critères**. Les plus proches échouent sur la perte max :
- Rééquilibrage des fonds (formule US inchangée, indice local contre 10 ans local), 5 pays : +8,3 pts/an mais perte 18,6 %. Canada seul : +8,6 pts, 13,9 %.
- Momentum 9-12 mois des 10 ans étrangers (CA, AU, DE, JP, GB) : +4,9 pts, perte 14,5 %. À perte égale : +48,3 %, moins bien que sans.
- Pente 2-10 ans, tendance 12 mois : US +3,5 pts, perte 15,3 % ; 6 pays +4,3 pts, 15,4 %. À perte égale : 44-45 %.
- Taux courts étrangers (règle du ZT) : +3,8 pts, tout sur 2019-26 (2011-18 : -0,1), perte 15,0 %.
Rejetés nettement : portage et momentum entre obligations de pays, primes d'actions (momentum, qualité, valeur, rachats, trésorerie, calmes contre nerveuses, valeur contre croissance), devises émergentes, courbe du VIX, début de mois, semaine des options, nuit sur or, argent, pétrole et Trésor, secteurs forts contre faibles. Cycle de la Fed (semaines paires, `fedpair.py`, 40e règle) : +2,3 pts/an mais perte 16,2 %, rejeté.

Second passage : rééquilibrage au Canada à la taille de la version US (0,5, non optimisée) : **+4,4 pts/an (taux officiels), +4,0 (ETF XIU contre XBB), perte 13,0 et 12,6 %**, positif sur toutes les périodes (Sharpe 2023-26 : 0,58 contre 0,03 pour la version US), frais x3 : +3,1. Passe les critères.
Réserves : corrélé à 0,66 avec la version US ; une fois retirée cette part, il reste +1,2 pt/an (t 2,2) avec les ETF et +0,5 (t 0,8) avec les taux officiels. Porter la version US de 0,5 à 1,0 donne presque pareil (+5,2 pts, 13,4 %). Gain disparu en partie avec un jour de retard. Hors 2020 : +3,1 pts/an (46,0 puis 49,1 %). Gain divisé par deux : +2,1 pts, perte 13,3 %. Histoires rejouées : pire recul inchangé (médiane 18 %, 95e centile 24 %).
Autres pays à la même formule : Sharpe 2023-26 AU 0,28, DE 0,62, GB -0,29, JP 0,21 ; non retenus.

# Canada : version installable (`canada.py`)
Décider avec les prix de New York (EWC / FXC et IEF) et couvrir avec ZN au lieu de CGB (déjà pris par la fin de mois) donne la même chose : +4,6 pts/an, perte 12,3 % (signal et couverture canadiens : +4,0, 12,6 %). Sharpe par période 0,82 / 1,22 / 1,02 / 1,10 / 0,21 : plus faible depuis 2023 qu'avec CGB (0,52 à 0,70). Codé le 2 janv. 2027, +54,4 %/an, perte 12,3 %, 2011-26.

# Deuxième et troisième séries (62 règles, `neuf4.py`, `neuf6.py`), référence avec le Canada
Critères inchangés. Deux règles passent, aucune n'est vraiment nouvelle (`neuf5.py`) :
- Fin de mois sur les obligations indexées (TIP) : +4,3 pts, perte 12,6 %. Une fois couvert par le Trésor, il ne reste rien : c'est la fin de mois déjà en place, en plus gros. Même règle sur ZN +3,5 pts et 12,6 %, sur le 5 ans +3,8 pts mais 13,3 %. En réserve.
- Panier de 5 rééquilibrages (EFA, EEM, LQD, or, immobilier) : +1,6 pt ; rien de plus que US et Canada (t -0,4).
Rejetés : matières premières entre elles (momentum +3,2 pts mais perte 15,4 % ; loterie, saisons, retournement), mêmes mois des années passées, hiver contre été, janvier, mines/or, pétrolières/pétrole, cuivre/or, argent/or, fuite vers la qualité, jours d'inflation et d'emploi, ETF à levier, crédit en retard, tendance sur 24 marchés (+1,5 pt, négatif à frais doublés), 4 signaux sur obligations, pays perdants de 5 ans, IBS (pays +3,9 pts mais perte 17,7 %), ETF d'Asie la nuit, momentum 1 et 6 mois, services publics (+3,8 pts, 15,0 %), pétrole et S&P, devises (retournement, valeur, dollar de décembre), veille de Fed sur or et Trésor, facteurs US.
Piège : écarts de taux à 10 ans entre 6 pays, retour à la moyenne : Sharpe 2,9 et +21,7 pts/an. Faux (`ecarts.py`) : tout disparaît avec un jour de retard et avec de vrais ETF. Les taux officiels ne sont pas relevés à la même heure ou contiennent du bruit qui se corrige le lendemain.

# Repasser en cash à certains moments (`cash.py`, question de Jack)
28 signaux, tout en cash ou moitié : aucun ne bat un robot simplement plus petit, à perte max égale. Le robot gagne le plus dans la tourmente (rythme +151 %/an quand VIX > 30, +46 % en moyenne). VIX > 30 coupé : +41 %, perte 14,4 %. Pause de 21 jours à -8 % : +28 %, perte 26,6 %. Réserve fixe (`reserve.py`) : 80 % investi +42,5 %, perte 9,9 % ; 50 % +26,0 %, 6,3 %.

# Où le robot gagne le moins (`env.py`)
Marché calme sans direction : VIX 12-14 (20 % du temps) +21 %/an. Pire année 2016 (+2 % ; zone -7, soir -3, krach -3, Dual Momentum +12). 5 trimestres négatifs sur 64, pire -4,1 % (T3 2021). Plus longue attente sous le plus haut : 123 séances (2016).

# Quatrième et cinquième séries, pour marché calme (`neuf7.py`, `neuf8.py`, 34 règles de plus) : rien
Vente d'options (CNDR, BFLY, CMBO, WPUT, PUTR, BXN, hors stress ou VIX < 16) : toutes négatives depuis 2011 une fois la part d'actions retirée. Usure des ETF à levier : négative une fois l'emprunt payé (6 %), et pire dans le calme. Devises croisées (retour à la moyenne) : +3,9 pts mais perte 14,1 % et négatif avant 2011. Élan croisé actions-obligations, 6 pays : +3,1 pts, perte 20,5 %. Cycle des secteurs dans le mois : +2,3 pts, perte 13,9 %. Obligations catastrophe, CLO, BIZD, AMLP, Asie la nuit, jour de paie, or du vendredi, paires d'ETF, rebonds après 3 baisses : non.
Chine (`chine.py`) : les indices et ETF montent le jour (+5 à +9 pb) et baissent la nuit, sur toutes les périodes, mais pas les contrats à terme (jour -4 / +1 / 0 pb). Pas gagnable.
Panier automatique (chaque 1er janvier, garder les idées du jour qui ont marché jusque-là, 138 idées) : sans la fin de mois ni le rééquilibrage, déjà en place, +2,3 pts, perte 15,2 %, négatif à frais doublés. Les idées d'aujourd'hui n'ajoutent donc rien, même prises ensemble.

# Vendre le VIX quand c'est calme (`shortvix.py`, `sv2.py`, question de Jack)
VIX < 16, 10 % du capital vendu en VIXY : +0,7 pt/an, +2,1 sur 2011-18 puis -0,9 sur 2019-26. Aide en 2016 (+6,3 pts). Rejeté.
VIX < VIX 3 mois (92 % du temps, miroir de la protection krach) : gain régulier sur les quatre périodes, +5,8 pts à 10 % et +2,9 à 5 %, mais perte max 15,6 et 14,0 % : moins bien que le robot simplement grossi à même perte. Couvert par VIXM : 0. Le 5 février 2018, les contrats ont doublé après 16h00, ce que VIXY à la clôture (+34 %) ne montre pas. Rejeté.
