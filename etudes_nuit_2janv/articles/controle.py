"""Contrôles après coup, sans inscription au journal : fidélité à l'article, origine de la perte maximale, un jour de retard, années. Ne change aucune règle."""
import sys; sys.path.insert(0, "/tmp/nuit/kit"); sys.path.insert(0, ".")
import juge, runpy
CAP = {}
juge.juger = lambda nom, idee, montrer=True: CAP.__setitem__(nom.split()[0], idee)
import outils; outils.comparer = lambda *a: None
import builtins; vrai = builtins.print; builtins.print = lambda *a, **k: None
M = {}
for s in ("vague1a.py", "vague1b.py", "vague2.py"): M[s] = runpy.run_path(s)
builtins.print = vrai
from juge import *
e = (1 + Z["2011":]).cumprod(); dd = e / e.cummax() - 1
print("robot : perte max le", dd.idxmin().date(), "; par période :", dd[:"2018"].idxmin().date(), dd["2019":].idxmin().date())
for k in ("A2", "A4", "A7", "A10", "A12", "B7"):
    g = CAP[k](1).reindex(I).fillna(0)
    t = (1 + (Z + g)["2011":]).cumprod(); d = t / t.cummax() - 1; b = d.idxmin(); h = t[:b].idxmax()
    an = (100 * g["2011":].groupby(g["2011":].index.year).sum()).round(1)
    tri = g["2011":].sort_values(ascending=False)
    G0 = Z["2011":].copy(); 
    print(f"{k}: perte {100*d.min():.1f} % du {h.date()} au {b.date()} (robot seul {100*Z[h:b].iloc[1:].sum():.1f}, idée {100*g[h:b].iloc[1:].sum():.1f}) | retard 1 j : Sharpe {sharpe(g.shift(1).fillna(0)['2011':'2018']):+.2f} {sharpe(g.shift(1).fillna(0)['2019':]):+.2f} | sans les 5 meilleurs jours {sharpe(g['2011':].drop(tri.index[:5])):+.2f} | années positives {int((an>0).sum())}/{len(an)} | par an {an.to_dict()}")
    print("     corrélations :", g["2011":].to_frame("g").join(ROBOT.drop(columns=["robot","cash"])).corr().g.drop("g").round(2).to_dict())
# retard = position appliquée un jour plus tard, approché ci-dessus par le gain décalé ; vrai retard pour les idées à signal quotidien
a = M["vague1a.py"]; X, s4 = a["X"], a["s4"]; sp = X.SPY - CASH
for n in (1, 2): r = (s4.shift(n) * sp).fillna(0); print(f"A4 vrai retard, gain à t+{n} : 2011-18 {sharpe(r['2011':'2018']):+.2f}  2019-26 {sharpe(r['2019':]):+.2f} | SPY tenu : {sharpe(sp['2011':'2018']):+.2f} {sharpe(sp['2019':]):+.2f}")
W3, U3 = a["W3"], a["U3"]
r = (W3.shift(1) * X[U3]).sum(axis=1)["2006-02":"2025"]; print(f"A3 refait comme l'article (2006-25, sans frais ni cash) : Sharpe {sharpe(r):+.2f} (annoncé 0,95)")
# A6 avec le semestre civil exact
T = a["TSY"]; Q = a["P"][T]; F = a["SEM"]; C = Q[F.to_numpy()]; rk = (C / C.shift(1) - 1).rank(axis=1, method="first"); w = (rk.isin([3, 4]).astype(float) / 2).where(rk.notna().all(axis=1)).reindex(I).ffill().shift(1).fillna(0)
r = (w * X[T].fillna(0)).sum(axis=1)["2007-07":"2025"]; u = X["IEF"]["2007-07":"2025"]
print(f"A6a semestre civil : {100*((1+r).prod()**(252/len(r))-1):.2f} %/an (annoncé 3,79 depuis 2007), Sharpe sans cash {sharpe(r):+.2f} (annoncé 0,61)")
# B7 : réglages voisins, hors juge, notés comme 4 essais de contrôle
v = M["vague2.py"]; X2, P2 = v["X"], v["P"]; y = X2.EEM - X2.SPY
for n in (126, 189, 252, 315, 378):
    s = mensuel(-np.sign(P2["DX-Y.NYB"] / P2["DX-Y.NYB"].shift(n) - 1).fillna(0)); g = poche(y, s, 1, cout=4e-4, pret=.005); q = mesures((Z + g)["2011":])
    print(f"B7 dollar sur {n//21} mois : {100*(q[0]-REF[0][0]):+.1f} pt/an, perte {100*q[2]:.1f} %, Sharpe {sharpe(g['2011':'2018']):+.2f} {sharpe(g['2019':]):+.2f}")
g = poche(y, pd.Series(-1., I), 1, cout=4e-4, pret=.005); print(f"B7 repère, toujours SPY contre EEM : Sharpe {sharpe(g['2011':'2018']):+.2f} {sharpe(g['2019':]):+.2f}")
print("B7 part du temps vendeur d'EEM :", (s7 := v["s7"])["2011":"2018"].lt(0).mean().round(2), s7["2019":].lt(0).mean().round(2))
