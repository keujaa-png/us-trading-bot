"""Heure des fichiers : pour chaque année, heure LOCALE des 3 minutes les plus agitées, selon la règle NY->2018 puis Londres-5, hors et dans les semaines où l'heure d'été diffère."""
from base import *
import sys
T={"JPXJPY":(TK,"08:30","09:30"),"GRXEUR":(PA,"07:30","09:30"),"HKXHKD":(HKT,"09:00","10:00"),"AUXAUD":(SY,"09:30","10:30"),"UKXGBP":(LO,"07:30","08:30"),"FRXEUR":(PA,"08:30","09:30"),"ETXEUR":(PA,"08:30","09:30")}
for p in sys.argv[1:]:
    d=brut_hist(p); tz,a0,b0=T[p]; u=en_utc(d); u.to_pickle(H+p+".pkl"); r=u.pct_change(fill_method=None).abs()
    def dec(t): 
        n=pd.DatetimeIndex(t).tz_convert(NY); l=pd.DatetimeIndex(t).tz_convert(LO); return np.array([bool(x.dst())!=bool(y.dst()) for x,y in zip(n,l)])
    loc=r.index.tz_convert(tz); hm=loc.strftime("%H:%M"); jour=loc.normalize()
    uj=pd.DatetimeIndex(jour.unique()); dj=pd.Series(dec(uj+pd.Timedelta(hours=12)),uj)
    x=pd.DataFrame({"r":r.to_numpy(),"hm":hm,"y":loc.year,"d":dj.reindex(jour).to_numpy()}); q=x[(x.hm>=a0)&(x.hm<=b0)]
    print("##",p,"minutes",len(u),u.index[0],u.index[-1])
    # recherche large pour les semaines décalées
    for y,g in q.groupby("y"):
        o=[]
        for k in (False,True):
            z=g[g.d==k].groupby("hm").r.mean().nlargest(3); o.append(" ".join(z.index))
        w=x[(x.y==y)&x.d]; w=w.groupby("hm").r.mean().nlargest(2)
        print(y,"normal:",o[0]," | semaines décalées:",o[1]," (toute la journée:"," ".join(w.index),") jours",int(g.hm.eq(b0).sum()))
