# Ce qui a déjà été testé (jusqu'au 2 janv. 2027). Ne pas refaire.

Le détail et les chiffres sont dans `../etudes_30dec/RESULTATS_*.md`.

**Dans le robot :** Dual Momentum (secteurs et or, S&P x2 et Nasdaq x2 en tendance, 19 pays si le monde bat les US sur 3 ans), zone de bruit Nasdaq, achat du soir Nasdaq, VIXY quand VIX > VIX 3 mois, tendance 9-12 mois du Trésor 2 ans, fin et début de mois sur le Trésor 30 ans, le Canada et l'Australie 10 ans, rééquilibrage des fonds 60/40 aux US et au Canada.

**En réserve (passe ou presque, mais c'est un pari déjà en place, en plus gros) :** fin de mois sur TIP ou ZN ; adjudications du Trésor américain ; bitcoin en tendance (Jack ne veut pas de crypto dans ce robot).

**Rejeté :**
- Intraday et nuit : zone de bruit et dernière demi-heure sur 14 marchés, achat du soir sur 44 ETF et 7 pays, cassure des 5 premières minutes sur actions, nuit contre jour (or, argent, pétrole, Trésor, secteurs, Asie, Chine), écarts d'ouverture.
- Actions : plus hauts historiques, plus fortes, retournement, réactions aux résultats, facteurs (momentum, qualité, valeur, taille, calmes, rachats, trésorerie), momentum des facteurs, introductions dans l'année, IBS (pays, secteurs, indices), paires d'ETF.
- Pays et secteurs : rotation, fort contre faible (1, 6, 12 mois), perdants de 5 ans, même mois des années passées, cycle dans le mois, janvier, hiver contre été, 31 secteurs en tendance.
- Obligations : momentum 9-12 mois des 2 ans et 10 ans étrangers, pente 2-10, courbe 2-5-10, portage et momentum entre pays, 4 signaux « 70 ans de données », fin de mois Allemagne, Japon, Royaume-Uni, LQD, MUB, MBB, EMB, crédit en retard sur les actions, élan croisé actions-obligations.
- Matières premières : 87 règles de fin de cycle, écarts de calendrier gaz et pétrole, saisons, momentum, loterie, retournement, mines/or, pétrolières/pétrole, cuivre/or, argent/or.
- Devises : tendance, portage, fin de mois, émergents, yen et franc en stress, retournement d'une semaine, valeur, croisées, dollar de décembre.
- Volatilité et options : SVXY, VIXM, courbe du VIX, VIX vendu dans le calme, puts et calls vendus, condors, usure des ETF à levier.
- Autres actifs : crédit, prêts, privilégiées, convertibles, municipales, TIPS, immobilier, fusions-acquisitions, uranium, carbone, obligations catastrophe, CLO, BIZD, AMLP, fonds de tendance, tendance sur 24 marchés.
- Calendrier : jours de Fed, d'inflation et d'emploi, cycle de la Fed, début de mois, jour de paie, semaine des options, jours fériés, vendredi de l'or.
- Réglages : 10 filtres macro, levier x2 à certains moments (21 règles), cash à certains moments (28 signaux), couper une stratégie en perte.

**Pièges déjà rencontrés :**
- Taux officiels de plusieurs pays mélangés : relevés à des heures différentes, faux retour à la moyenne (Sharpe 2,9, rien en vrai). Contrôle : un jour de retard, et de vrais ETF.
- Prix d'ouverture de Yahoo : faux sur les indices et avant 2011 sur les ETF.
- Chine : les actions montent le jour et baissent la nuit, pas les contrats à terme.
- Contrats « continus » de Yahoo : sauts aux changements d'échéance.
