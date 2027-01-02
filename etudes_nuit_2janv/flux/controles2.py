"""G04 : placebo (mêmes actifs, même couverture, les 11 autres mois), levier réel, hiver par hiver contre hasard ; F20 par hiver."""
from outils import *
ex=lambda x: x-CASH
def beta(a,b,n): return (a.rolling(n,min_periods=60).cov(b)/b.rolling(n,min_periods=60).var()).shift(1)
xS=xr(["SPY"]).SPY; L4=["PCEF","PFF","AMLP","BIZD","IWC","GDXJ"]; X4=xr(L4); R4={c: ex(X4[c])-beta(X4[c],xS,126)*ex(xS) for c in L4}
def moisK(k): 
    av=12 if k==1 else k-1
    return (((M==av)&(RESTE<=8))|(M==k)).astype(float)
print("placebo : points par an 2012-26, même règle déplacée sur chaque mois (1 = janvier, la règle)")
for k in range(1,13):
    g=moy([poche(R4[c],demain(moisK(k)),1,cible=.10*6**.5,cout=5e-4,pret=.01) for c in L4]); cle=ANNEE+((M==12)&(k==1))
    h=100*g.groupby(cle).sum().loc[2012:2026]; print(k, f"{h.mean():+.2f}  t={h.mean()/h.std()*15**.5:+.1f}  gagnants {(h>0).sum()}/15  | 2012-18 {h[:2018].mean():+.2f}  2019-26 {h[2019:].mean():+.2f}")
# levier
W={}
for c in L4:
    y=R4[c]; v=y.rolling(63,min_periods=40).std()*252**.5; W[c]=(.10*6**.5/v).clip(upper=2)/6
W=pd.DataFrame(W).fillna(0); b=pd.DataFrame({c:beta(X4[c],xS,126) for c in L4}); p=moisK(1)>0
print("poids moyens en janvier depuis 2014 :",W[p]["2014":].mean().round(2).to_dict(),"| somme",round(W[p]["2014":].sum(axis=1).mean(),2),"| vente SPY",round((W*b)[p]["2014":].sum(axis=1).mean(),2))
B=brut(L4); va=(B["Close"]*B["Volume"])["2025-12":"2026-01"].mean()/1e6; print("échanges quotidiens (M$) :",va.round(1).to_dict())
# F20
ce=xr(["NVG","NEA","NAD","NZF","MYI","VKQ","NXP","IQI","MQY","VMO"]).mean(axis=1); mub=xr(["MUB"]).MUB
g=poche(ce-mub,demain(moisK(1)),1,cout=1e-3,pret=.01,cible=.10); h=(100*g.groupby(ANNEE+(M==12)).sum()).loc[2008:2026].round(1); print("F20 par hiver :",h.to_dict())
g=poche(ce-mub,demain(moisK(1)).shift(1).fillna(0),1,cout=1e-3,pret=.01,cible=.10); print("F20 un jour de retard : S",[round(sharpe(g[a:b]),2) for a,b in PERIODES[1:]])
e=(1+Z["2011":]+poche(ce-mub,demain(moisK(1)),1,cout=1e-3,pret=.01,cible=.10)["2011":]).cumprod(); dd=e/e.cummax()-1; print("F20 creux du robot + F20 :",dd.idxmin().date(),round(100*dd.min(),1))
