# Nuit du 2 janv. 2027 : environ 436 idées nouvelles testées

Quinze familles, règles écrites avant tout résultat (`<famille>/REGLES.md`), même juge (`../recherche/juge.py`), tous les essais dans `journal.csv`. Gains en points par an ajoutés au robot simulé (+54,4 %/an, perte max 12,3 %).

## Candidates proposées à Jack
| Idée | Ajout simulé | Perte max | Preuve | Attente honnête |
|---|---|---|---|---|
| **Dollar-yen avant le fixing de Tokyo** (« gotobi »), risque 3 % | +7,6 (+8,5 ; +6,6) | 12,5 % | 1 582 opérations hors lundi depuis 2001, t > 9 ; 3 calculs indépendants ; placebos muets ; 8,0 / 9,5 / 6,5 / 4,9 pb brut en 2001-10 / 2011-18 / 2019-22 / 2023-26 | +1 à +3 %/an |
| **Tokyo après un jour férié japonais**, risque 3 % | +2,8 (+2,7 ; +2,9) | 12,7 % | 188 opérations, t 3,3 ; 15 / 14 / 18 pb ; confirmé sur 1985-2010, mais un tel t peut sortir par chance sur 436 essais | +1 %/an |
| Les deux | +10,5 | 12,9 % | corrélation nulle entre elles et avec le robot | gains divisés par deux : +5, perte 13,0 % |

- Gotobi : la taille de 3 % a été choisie après que 5 % a été refusé (perte 13,2 %). Le lundi est exclu : le contrat 6J n'est pas ouvert à l'heure d'achat et le lundi n'a jamais rien rapporté. Novembre-décembre 2026 : 12 opérations, -9 pb net en moyenne sur le vrai contrat ; 4 % des séries de 12 font aussi mal depuis 2011.
- Code de contrôle : `verif/g2.py`, `verif/g3.py`, `verif/c01.py`, `verif/combo.py`.

## À suivre sans argent
Impôts mexicains du 17 (t 5, mais fenêtre choisie après coup), 3e vendredi sur le Nasdaq (fort jusqu'en 2022, presque rien depuis), NISA début de mois, rebond de janvier des fonds de particuliers, producteurs de gaz selon les stocks (en baisse depuis 2024). Voir `../recherche/SUIVI.md`.

## Rejeté après avoir paru bon
Prime du contrat VIX (+8,7, mais +0,3 pt/an depuis 2023), or avant le Nouvel An chinois, or pendant l'Asie (écart entre CFD et vrai contrat), franc suisse 0h-14h15 (fausse gagnante : fourchette de 18h), tendance hors foule, zone plus grosse selon le GEX (du risque en plus, pas du gain en plus).

## Le robot lui-même
- Le vrai code de décision, rejoué sur des minutes Nasdaq d'une autre source (2010-26, `verif/zone_long.py`) : zone +14,1 pts/an contre +12,4 dans la simulation (corrélation 0,91), achat du soir +4,3 contre +4,1 (0,89). Une minute de retard à l'exécution coûte 3 pts/an à la zone.
- Aucune des 8 façons de redistribuer les tailles ne bat un robot simplement plus gros.

## Pièges nouveaux
- histdata : heure de New York jusqu'en 2018, puis Londres moins 5 h ; prix ACHETEUR, donc jamais d'entrée entre 17h et 18h05 New York ; l'étiquette d'une minute est son début ; « GRXEUR » (DAX) contient l'Euro Stoxx de juin 2020 à déc. 2023 ; l'or en CFD surestime d'environ 1 pb par nuit d'Asie.
- Devises « =X » de Yahoo : décalées d'environ un jour par rapport aux ETF.
- Le comptant oublie les intérêts de nuit : sur 6J, environ 1 pb par nuit en 2026, le triple le mercredi.
