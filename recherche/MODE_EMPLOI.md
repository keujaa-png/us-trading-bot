# Recherche mensuelle de stratégies

But : trouver, rarement, une stratégie vraiment nouvelle à ajouter au robot IBKR (paper) de Jack, et voir lesquelles s'usent. Ne rien trouver est le résultat normal. C'est Jack qui décide : la recherche ne touche ni au robot (branche `ibkr`), ni au serveur, ni à l'app.

1. `pip install pandas numpy yfinance --break-system-packages`, puis `python juge.py`. S'il échoue, s'arrêter et le dire.
2. Lire `DEJA_TESTE.md` et `SUIVI.md`.
3. Suivi : lancer `python suivi_minutes.py` (il complète `suivi_trades.csv`, à pousser à chaque fois), puis relancer chaque idée de `SUIVI.md` avec `suivre(...)`. C'est la seule preuve qui compte, car ces mois-là n'existaient pas quand l'idée a été trouvée.
4. Chercher sur le web (20 recherches au plus) ce qui est paru depuis le mois précédent : SSRN, arXiv q-fin, NBER, Quantpedia, Concretum, AQR, Alpha Architect. Garder 5 à 15 idées jamais testées, chacune avec une raison économique (qui perd cet argent, et pourquoi il continuera).
   Données utilisables sans clé : Yahoo (yfinance), FRED, Ken French, CBOE (`curl -L https://cdn.cboe.com/api/global/us_indices/daily_prices/CNDR_History.csv`), banques centrales.
5. Écrire les règles et leurs réglages dans `AAAA-MM.py` AVANT tout résultat, les pousser, puis lancer. Aucune retouche après. Un seul passage.
6. `juger(...)` donne le verdict. Une idée RETENUE doit en plus passer : un jour de retard, deux réglages voisins, de vrais prix négociables (pas un indice ni un taux), et n'être proche d'aucune stratégie du robot (corrélation sous 0,3). Une bonne nouvelle trop belle est une erreur de données jusqu'à preuve du contraire.
7. Une idée qui passe tout n'est pas ajoutée au robot : elle entre dans `SUIVI.md` avec sa date, son code et ses chiffres, et elle est proposée à Jack.
8. Mettre à jour `DEJA_TESTE.md` (une ligne par idée, avec le nombre total d'essais), pousser sur la branche `etude-20` seulement.

Jamais de clé, de numéro de compte ni de solde dans ce dépôt : il est public.
Nombre d'idées jugées jusqu'ici : environ 840. Sur 840 essais, une quarantaine passeraient un test ordinaire par pur hasard : d'où les critères stricts, et un t de 4 au moins pour parler de preuve.
Ce qui a le mieux marché : un acteur OBLIGÉ de traiter, à une heure et une date connues. Pièges des données minute : `../etudes_nuit_2janv/RESULTATS.md`.
