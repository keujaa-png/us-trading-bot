"""Contrôles de G04 (non retenue, mais la plus proche). Calculés hors de juger(), pour ne pas inscrire de variantes comme de nouvelles idées."""
from outils import *
ex=lambda x: x-CASH
def beta(a,b,n): return (a.rolling(n,min_periods=60).cov(b)/b.rolling(n,min_periods=60).var()).shift(1)
xS=xr(["SPY"]).SPY; L4=["PCEF","PFF","AMLP","BIZD","IWC","GDXJ"]; X4=xr(L4)
def g4(f=1,deb=8,fin=31,finfev=0,nb=126,retard=0,L=L4,cout=5e-4,detail=False):
    p=(((M==12)&(RESTE<=deb))|((M==1)&(J<=fin))|((M==2)&(J<=finfev))).astype(float)
    r=[poche(ex(X4[c])-beta(X4[c],xS,nb)*ex(xS),demain(p).shift(retard).fillna(0),f,cible=.10*len(L)**.5,cout=cout,pret=.01) for c in L]
    return pd.concat(r,axis=1,keys=L) if detail else moy(r)
def ligne(n,g):
    d=[100*(mesures((Z+g)[a:b])[0]-r[0]) for (a,b),r in zip(PERIODES,REF)]; s=[sharpe(g[a:b][g[a:b].ne(0).cumsum()>0]) for a,b in PERIODES[1:]]
    print(f"{n:34s} {d[0]:+.1f} ({d[1]:+.1f} {d[2]:+.1f}) perte {100*mesures((Z+g)['2011':])[2]:.1f} % S [{s[0]:+.2f} {s[1]:+.2f}] avant 2011 {sharpe(g[:'2010'][g[:'2010'].ne(0).cumsum()>0]):+.2f}")
b=g4(); ligne("règle écrite",b)
ligne("(a) un jour de retard",g4(retard=1))
for k in (4,6,10,12): ligne(f"(b) début {k} séances avant la fin",g4(deb=k))
ligne("(b) fin 15 janv.",g4(fin=15)); ligne("(b) fin 22 janv.",g4(fin=22)); ligne("(b) fin 7 févr.",g4(finfev=7)); ligne("(b) fin 15 févr.",g4(finfev=15))
ligne("(b) bêta 63",g4(nb=63)); ligne("(b) bêta 252",g4(nb=252)); ligne("frais 15 pb",g4(cout=15e-4))
print("(d) corrélations :",{c:round(b["2011":].corr(ROBOT[c]["2011":]),2) for c in ROBOT if c not in("cash",)})
sais=ANNEE+(M==12); print("(e) points par hiver :"); D=g4(detail=True); t=(100*D.groupby(sais).sum()/len(L4)).assign(total=lambda x:x.sum(axis=1)).round(2); print(t.loc[2003:2026].to_string())
x=b.copy(); top=x["2011":].nlargest(5).index; print("(f) 5 meilleurs jours :",[(str(d.date()),round(100*x[d],2)) for d in top]); x[top]=0; ligne("(f) sans les 5 meilleurs jours",x)
for c in L4: ligne("sans "+c,g4(L=[k for k in L4 if k!=c]))
h=t.total.loc[2012:2026]; print("hivers 2012-26 : moyenne",h.mean().round(2),"écart-type",h.std().round(2),"t =",round(h.mean()/h.std()*len(h)**.5,2),"gagnants",(h>0).sum(),"/",len(h))
# perte max : quel épisode ?
for n,r in (("robot",Z),("robot + G04",Z+b)):
    e=(1+r["2011":]).cumprod(); dd=e/e.cummax()-1; print(n,"creux",dd.idxmin().date(),round(100*dd.min(),2))
