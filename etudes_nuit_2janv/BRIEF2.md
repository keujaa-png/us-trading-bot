# Complément pour la deuxième équipe (lire après BRIEF.md, qui reste valable en entier)

Ce qui a marché dans la première vague : un flux FORCÉ à une heure PRÉCISE et connue d'avance (le fixing de Tokyo). Cherche des effets de même nature. Une idée sans acteur forcé identifiable ne mérite pas d'essai.

Données minute déjà sur la machine (lecture seule) : `/tmp/nuit/agents/seance/hist/` : `USDJPY_long.pkl` (2001-2026, série du milieu, index UTC), `EURUSD.pkl`, `GBPUSD.pkl`, `AUDUSD.pkl`, `USDJPY.pkl` (FXCM 2012-2026, bid/ask/hi/lo), `NQ_long.pkl` (Nasdaq 2010-2026, UTC), `SPXUSD.pkl`. Code de lecture dans `/tmp/nuit/agents/seance/src/`.
Source publique : histdata.com, minute, gratuit, dès 2000 pour le change et 2009-2010 pour XAUUSD, XAGUSD, WTIUSD, BCOUSD, SPXUSD, NSXUSD, GRXEUR (DAX), ETXEUR (Euro Stoxx), FRXEUR (CAC), UKXGBP (FTSE), JPXJPY (Nikkei), HKXHKD (Hang Seng), AUXAUD (ASX), UDXUSD (dollar index). L'agent « seance » a déjà le code de téléchargement dans son dossier src : réutilise-le, doucement (une requête à la fois, pause d'une à deux secondes). Si le site refuse, arrête-toi là.
PIÈGE d'heure : histdata n'est PAS en heure EST fixe. Calé sur SPY, il suit l'heure de New York jusqu'à 2018, puis Londres moins 5 h. Recale toi-même ta série sur un événement daté (ouverture, statistiques de 8h30) avant tout résultat, année par année.
Ce sont des prix de CFD au milieu : applique les coûts du vrai contrat (fourchette + commission) : 6J 1,4 pb aller-retour, MGC/GC 1 pb, CL 2 pb, FDAX/FESX 1,5 pb, Nikkei 2 pb, HSI 2,5 pb, NQ/ES 0,6 pb.
Vérifie toujours que le gain n'a pas fondu depuis 2023 : donne le gain par opération sur 2011-18, 2019-22 et 2023-26.
Découpage conseillé quand l'historique le permet : règle écrite d'après la littérature, contrôle sur 2001-2010, verdict du juge sur 2011-2026.
