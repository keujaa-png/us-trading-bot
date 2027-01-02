# Idées suivies depuis leur découverte

Code à relancer avec `from juge import *` puis `suivre(nom, idée, date)`.

| Idée | Découverte | Code | Pourquoi elle est suivie |
|---|---|---|---|
| Obligations indexées, 5 dernières séances du mois | 2027-01-02 | `x = prix(["TIP"]).pct_change(fill_method=None); idee = lambda f: poche(x.TIP - CASH, DERNIERES(5), f)` | passe les critères, mais même pari que « fin de mois » |
| Dollar-yen avant le fixing de Tokyo (« yen ») | 2027-01-02 | `suivi_minutes.py` | candidate proposée à Jack ; attendu 3,8 pb net par opération |
| Tokyo après un jour férié (« tokyo ») | 2027-01-02 | `suivi_minutes.py` | candidate proposée à Jack ; environ 12 opérations par an |
| NISA, 1er et 2e jours ouvrés (« nisa ») | 2027-01-02 | `suivi_minutes.py` | effet né en 2024, trop court pour conclure |
| 3e vendredi, Nasdaq (« vendredi ») | 2027-01-02 | `suivi_minutes.py` | fort jusqu'en 2022, faible depuis |
| Impôts mexicains du 17 (« mexique ») | 2027-01-02 | `suivi_minutes.py` | fenêtre choisie après coup |
| Rebond de janvier des fonds de particuliers | 2027-01-02 | `x = prix(["PCEF","PFF","AMLP","BIZD","IWC","GDXJ","SPY"]).pct_change(fill_method=None); s = ((RESTE.shift(-1) <= 8) & (I.month == 12) \| (I.month == 1)).astype(float); idee = lambda f: poche(x.drop(columns="SPY").mean(axis=1) - x.SPY, s, f, cible=.16, maxi=1.6, cout=3e-4)` | version simplifiée ; une seule saison par an |
