import sys; sys.path.insert(0, "/tmp/nuit/kit"); sys.path.insert(0, ".")
import juge, builtins, runpy
C = {}; juge.juger = lambda n, i, montrer=True: C.__setitem__(n.split()[0], i)
import outils; outils.comparer = lambda *a: None
v = builtins.print; builtins.print = lambda *a, **k: None; runpy.run_path("vague1c.py"); builtins.print = v
from juge import *
for k in C:
    g = C[k](1).reindex(I).fillna(0); t = (1 + (Z + g)["2011":]).cumprod(); d = t / t.cummax() - 1
    print(k, "perte", round(100*d.min(),1), d.idxmin().date(), {c: round(g["2011":].corr(ROBOT[c]["2011":]), 2) for c in ROBOT if c not in ("robot", "cash")}, (100*g["2011":].groupby(g["2011":].index.year).sum()).round(1).to_dict())
