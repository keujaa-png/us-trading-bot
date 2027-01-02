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
