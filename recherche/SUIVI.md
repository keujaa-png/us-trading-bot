# Idées suivies depuis leur découverte

Code à relancer avec `from juge import *` puis `suivre(nom, idée, date)`.

| Idée | Découverte | Code | Pourquoi elle est suivie |
|---|---|---|---|
| Obligations indexées, 5 dernières séances du mois | 2027-01-02 | `x = prix(["TIP"]).pct_change(fill_method=None); idee = lambda f: poche(x.TIP - CASH, DERNIERES(5), f)` | passe les critères, mais même pari que « fin de mois » |
