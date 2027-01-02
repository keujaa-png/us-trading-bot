Règles écrites avant tout résultat (2 janv. 2027, 20h30). Multiplicateurs appliqués aux stratégies du robot, décidés avec le passé seulement, coût 1 pb par unité de capital déplacée (approx.), décalage d'un jour.
R1 poids moyenne-variance réestimés chaque année (fenêtre croissante depuis 2000), rétrécis à 50 % vers l'actuel, bornés 0,5-1,5, même agitation totale.
R2 parité des risques entre stratégies (3 ans), bornée 0,5-1,5, même agitation totale.
R3 élan des stratégies : x1,25 si gain 12 mois > 0, sinon x0,75.
R4 agitation totale constante : 63 jours vers la médiane passée, borné 0,67-1,5.
R5 taille réduite à 0,7 quand la corrélation moyenne entre stratégies (63 j) dépasse son 80e centile passé, 1,1 sinon.
R6 après un recul de plus de 5 % du robot : x1,25 jusqu'au nouveau plus haut (les reculs se rattrapent), x1 sinon.
R7 poids Kelly demi-fraction par stratégie (moyenne/variance passées, 5 ans), borné 0,5-1,5.
R8 comme R1 mais sans rétrécissement et borné 0-2 (contrôle : plus libre, devrait être moins bon).
