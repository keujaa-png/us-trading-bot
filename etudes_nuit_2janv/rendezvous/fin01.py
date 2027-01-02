from ctrl01 import *
import zipfile,glob
from base import raw_hist
n,s=g01(NQ); g=n-s; x=(g-2*FN).where(est(V3)).dropna()["2011":]; ns,ss=g01(SP); gs=ns-ss; y=(gs-2*FS).where(est(V3)).dropna()["2011":]
print("depuis la publication (oct. 2023) Nasdaq",t(x["2023-10":]),"S&P",t(y["2023-10":])); print("avant (2011 - sept. 2023) Nasdaq",t(x[:"2023-09"]),"S&P",t(y[:"2023-09"]))
print("sans le 20 mars 2020 : Nasdaq",t(x.drop(pd.Timestamp("2020-03-20"))),"S&P",t(y.drop(pd.Timestamp("2020-03-20"))))
# tirage : moyenne de 190 vendredis au hasard parmi tous les autres vendredis, même nombre par an
rng=np.random.default_rng(0)
for nom,a_,z,F in (("Nasdaq",g,x,FN),("S&P",gs,y,FS)):
    o=(a_-2*F).where(pd.Series(J.dayofweek==4,J)&~est(V3)).dropna()["2011":]; nb=z.groupby(z.index.year).size(); m=[]
    gr={k:v.to_numpy() for k,v in o.groupby(o.index.year)}
    for _ in range(20000): m.append(np.concatenate([rng.choice(gr[k],min(c,len(gr[k])),replace=False) for k,c in nb.items()]).mean())
    print(nom,"p (autres vendredis au hasard, unilatéral)",round((np.array(m)>=z.mean()).mean(),4))
# contrôle de source : histdata contre vrai contrat en 2023
h=raw_hist("NSXUSD"); h=M(h.c["2022-12":]); d=V3[(V3>="2023-01-01")&(V3<="2023-12-31")]; a1=S(h.r(V("16:00"),T("09:30")))[d]; a2=S(NQ.r(V("16:00"),T("09:30")))[d]; b1=S(h.r(T("09:30"),T("15:59")))[d]; b2=S(NQ.r(T("09:30"),T("15:59")))[d]
print("2023, histdata / vrai NQ, pb"); print((1e4*pd.concat([a1,a2,b1,b2],axis=1,keys=["nuit CFD","nuit NQ","jour CFD","jour NQ"])).round(0).to_string())
for nom,m,F in (("Nasdaq",NQ,FN),("S&P",SP,FS)):
    for lab,kw in (("exécution 9h31",dict(retard=1)),("bascule 9h15",dict(he="09:15")),("bascule 9h45",dict(he="09:45"))):
        a1,b1=g01(m,**kw); q=a1-b1; go(f"CTRL rdv01 {nom} risque 3 %, {lab}",q.where(est(V3)),q,.048,F,2,cible=.03)
