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

**Nuit du 2 janv. 2027, première vague (règles et chiffres dans `../etudes_nuit_2janv/`) :**
- CFTC (35 idées) : pression de couverture, extrêmes, variations hebdomadaires, encombrement, intérêt ouvert, VIX, Trésor, devises. Rien.
- Options et sentiment (35) : GEX, DIX, primes de variance et de corrélation, VVIX, SKEW, VIX9D, put/call, actualités, risque géopolitique, contrats VIX réels. Rien de retenu ; une piste (n° 17, prime du contrat VIX contre prévision, Cheng).
- Taux (34) : adjudications, dealers, liquidité nette, compte du Trésor, repo, convexité, Cochrane-Piazzesi, portage, MOVE, impôts. Rien.
- Matières physiques (35) : stocks EIA, météo, WASDE, LME, sécheresse, El Niño, raffinage. Rien de solide.
- Flux mondiaux (34) : couverture de change de fin de mois, GPIF, Norvège, Russell, BCOM, rééquilibrages étrangers, ETF à levier, CTA, volatilité cible, fonds fermés. Rien ; une piste (rebond de janvier des fonds de particuliers).
- Apprentissage automatique (32) : ridge, lasso, arbres, complexité, régimes, réseaux, méta-modèles. Rien.
- Séance et nuit (31) : dérive de nuit, clôture européenne, midi, demi-heures, GEX, annonces 8h30 et 10h, saisonnalité horaire, fixings de Londres, cassure de Londres, dimanche. Une trouvaille : **gotobi** (acheter USDJPY de 0h à 9h55 Tokyo les 5, 10, 15, 20, 25 et fin de mois).
- Réglage des tailles du robot (8 règles) : moyenne-variance, parité des risques, élan des stratégies, volatilité constante, Kelly, après recul. Rien ne bat un robot simplement plus gros.
- Entreprises (35) : prime d'annonce, dividendes, dirigeants (Form 4), entrées et sorties du S&P 500, scissions, 13D, textes des 10-K, accruals, acquisitions. Rien ; ventes à découvert non concluantes (titres disparus).
- Articles 2022-26 (25) : momentum filtré, HAA, SACEVS, Economic Trend, Regimes, Breaking Bad Trends, asymétrie, thématiques, bêta faible. Rien.
- Fixings or, argent, pétrole, euro (31) : rien. Bourses d'Asie et d'Europe à la minute (25) : une trouvaille, **Tokyo après un jour férié japonais**.
- Yen en profondeur (24) : gotobi confirmé, aucune condition ne l'améliore. Autres monnaies (27) : rien de retenu, une piste (impôts mexicains du 17).
- Grands rendez-vous américains à la minute (25) : rien de retenu, une piste (3e vendredi, affaiblie depuis 2023).
