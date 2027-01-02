from commun import *
from vague1 import seuil,M04
def mes(n,g):
    g=g.reindex(I).fillna(0); q=[100*(mesures((Z+g)[a:b])[0]-r[0]) for (a,b),r in zip(PERIODES,REF)]
    s=[sharpe(g[a:b][g[a:b].ne(0).cumsum()>0]) for a,b in PERIODES]
    print(f"{n:46s} ajout {q[0]:+.1f} ({q[1]:+.1f} ; {q[2]:+.1f}) Sharpe {s[0]:+.2f} [{s[1]:+.2f} {s[2]:+.2f}] perte robot+idée {100*mesures((Z+g)['2011':])[2]:.1f} %",flush=True); return s
def sig(k=1.,n=252): return seuil(S.prev_rev,k*S.prev_rev.rolling(n,min_periods=min(120,n)).std())
b=lambda s,y=E.UNG,f=1,**k: poche(y,s,f,**(EN|k))
print("référence perte robot",[round(100*r[2],1) for r in REF])
mes("base",b(sig())); g=b(sig())
mes("(a) un jour de retard",b(sig().shift(1)))
mes("    deux jours de retard",b(sig().shift(2)))
for k in (.5,.75,1.25,1.5): mes(f"(b) seuil {k}",b(sig(k)))
for n in (126,189,378,504): mes(f"(b) écart-type sur {n} j",b(sig(1,n)))
mes("(c) contrat NG=F sans échéance",b(sig(),sans_echeance("NG=F"),roulement=.0008))
mes("    UNL (12 échéances)",b(sig(),E.UNL))
mes("    frais x3",b(sig(),f=3)); 
mes("    acheteur seulement",b(sig().clip(lower=0))); mes("    vendeur seulement",b(sig().clip(upper=0)))
m=pd.Series(I.month,I); mes("    hiver nov-mars",b(sig().where(m.isin([11,12,1,2,3]),0))); mes("    reste de l'année",b(sig().where(~m.isin([11,12,1,2,3]),0)))
print("(d) corrélations",{c:round(g["2014":].corr(ROBOT[c]["2014":]),2) for c in ROBOT if c not in("cash",)})
y=g["2014":].groupby(g["2014":].index.year).agg(lambda x:100*x.sum()); print("(e) points par an",y.round(1).to_dict())
h=g.copy(); h[h.nlargest(5).index]=0; mes("(f) sans les 5 meilleurs jours",h); h=g.copy(); h[h.nsmallest(5).index]=0; mes("    sans les 5 pires jours",h)
a=sig()["2014":]; print("jours actifs",(a!=0).mean(),"positions moyennes",(b(sig())!=0)["2014":].mean()); 
r=E.UNG.shift(-1)["2014":]; r0=E.UNG["2014":]
for v in(1,-1): print("signal",v,"n",(a==v).sum(),"gain UNG jour même %.2f %% lendemain %.2f %% surlendemain %.2f %%"%(100*r0[a==v].mean(),100*r[a==v].mean(),100*r.shift(-1)[a==v].mean()))
t=(g["2014":].mean()/g["2014":].std()*len(g["2014":])**.5); print("t",t)
