# DIAGNOSTIC (après coup, hors juge) : le 17 mexicain dans la fenêtre légale du FIX
from vague1 import *
m=mm("USDMXN"); J,g=jours("D01"); an=J.year.to_numpy(); k0=an>=2010
W={}
for h1,h2 in(("09:00","12:00"),("08:00","12:00"),("06:00","12:00"),("10:00","12:00"),("09:00","11:00"),("09:00","13:00"),("09:00","14:00")): W[(h1,h2)]=m.r(a(J,h1,TZ["MX"]),a(J,h2,TZ["MX"]))
i=np.flatnonzero(g)
def rel(h): z=i+h; z=z[(z>=0)&(z<len(J))]; b=np.zeros(len(J),bool); b[z]=True; return b
for w,r in W.items():
    print(w," ".join(f"D{h:+d} {tpb(r[rel(h)])[0]:+.1f} (t {tpb(r[rel(h)])[1]:+.1f})" for h in range(-3,5)),"| autres %+.1f"%(1e4*np.nanmean(r[~(rel(-1)|rel(0)|rel(1)|rel(2))])))
r=W[("09:00","12:00")]; print("fenêtre du FIX 9h-12h, USDMXN par période"); print("  jour D    ",ligne(r,g,an)); print("  lendemain ",ligne(r,rel(1),an)); print("  D moins lendemain (vendre puis racheter), par mois",end=" ")
d=pd.Series(r,J); x=np.array([-d.iloc[a_]+d.iloc[a_+1] for a_ in i if a_+1<len(J)]); ya=np.array([J[a_].year for a_ in i if a_+1<len(J)]); print(ligne(x,np.ones(len(x),bool),ya)); tot=tpb(x); print("  total %+.1f pb t %+.2f n %d"%tot,"| par an",{int(y):round(1e4*np.nansum(x[ya==y])) for y in range(2011,2027)})
# placebo : même règle, autre date du mois, et maximum sur toutes les dates
def date_k(k): 
    d=dates("MX",[T(y,mo,k) for y,mo in mois],"suiv"); p=J.searchsorted(d); p=p[(p<len(J)-1)]; z=-r[p]+r[p+1]; return tpb(z)
q={k:date_k(k) for k in range(1,29)}; print("placebo, même règle posée un autre jour du mois (t) :"," ".join(f"{k}:{q[k][1]:+.1f}" for k in q)); print("   rang du 17 :",sorted(q,key=lambda k:-q[k][1]).index(17)+1,"sur 28")
# tirage au hasard : même recherche que la mienne (meilleure paire fenêtre x jour relatif)
rng=np.random.default_rng(1); best=[]; Wm=np.array([np.where(k0,w_,np.nan) for w_ in W.values()]); 
def bt(ix): 
    o=[]
    for h in range(-3,5):
        z=(ix+h).clip(0,len(J)-1); o.append(np.array([abs(tpb(w_[z])[1]) for w_ in Wm]))
    return np.nanmax(o)
i2=i[an[i]>=2010]; obs=bt(i2); 
for _ in range(1000):
    dd=rng.integers(1,29); base=dates("MX",[T(y,mo,int(rng.integers(1,29))) for y,mo in mois if y>=2010],"suiv"); p=J.searchsorted(base); p=p[(p>5)&(p<len(J)-5)]; best.append(bt(p))
print("meilleur |t| de ma recherche %.2f ; au hasard, médiane %.2f, 95e centile %.2f ; proba %.3f"%(obs,np.median(best),np.percentile(best,95),np.mean(np.array(best)>=obs)))
