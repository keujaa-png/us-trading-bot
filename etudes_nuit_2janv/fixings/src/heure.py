# Recale l'heure des fichiers histdata, semaine par semaine, contre le change FXCM (UTC). Aucun gain calculé ici.
import sys,os,glob,zipfile; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import fx,NY,LO
import numpy as np,pandas as pd
H="/tmp/nuit/agents/fixings/hist/"; S_="/tmp/nuit/agents/seance/hist/"
def brute(pair,ou=H):
    f=H+pair+"_raw.pkl"
    L=[]
    for z_ in sorted(glob.glob(ou+pair+"_20*.zip")):
        if os.path.getsize(z_)<5000: continue
        z=zipfile.ZipFile(z_); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        d=pd.read_csv(z.open(n),sep=";",header=None,names=["t","o","h","l","c","v"]); d.index=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); L.append(d[["o","h","l","c"]].astype("float32"))
    d=pd.concat(L).sort_index(); d=d[~d.index.duplicated()]; d.to_pickle(f); return d
us=lambda t: bool(pd.Timestamp(t).tz_localize(NY).dst()); eu=lambda t: bool(pd.Timestamp(t).tz_localize(LO).dst())
if __name__=="__main__":
    for pair,ref in (("XAUUSD","EURUSD"),("XAGUSD","EURUSD"),("WTIUSD","AUDUSD"),("BCOUSD","AUDUSD")):
        d=brute(pair,S_ if pair=="WTIUSD" else H); c=d.c.astype(float); m=fx(ref)[0]; m.index=m.index.tz_localize(None)
        m5=m.resample("5min").last().ffill(limit=3); res=[]
        print("==",pair,len(c),c.index[0],c.index[-1],"jours/an",c.groupby(c.index.year).apply(lambda x:x.index.normalize().nunique()).to_dict())
        for w,x in c.groupby(c.index.to_period("W")):
            if w.start_time<pd.Timestamp("2012-01-09") or len(x)<3000: continue
            r=x.resample("5min").last().ffill(limit=3).pct_change(fill_method=None); b=[]
            for h in (3,4,5,6):
                q=m5[x.index[0]:x.index[-1]+pd.Timedelta(hours=8)]; q=pd.Series(q.to_numpy(),q.index-pd.Timedelta(hours=h)).pct_change(fill_method=None); b.append((r.corr(q),h))
            b=max((k for k in b if k[0]==k[0]),default=(np.nan,0)); t=w.start_time+pd.Timedelta(days=2); res.append((w.start_time.year,us(t),eu(t),b[1],b[0]))
        r=pd.DataFrame(res,columns=["an","us","eu","h","c"]); r["per"]=np.where(r.an<2019,"<=2018",">=2019")
        print(r.groupby(["per","us","eu","h"]).c.agg(["size","median"]).round(2).to_string())
        # par an : part des semaines d'été et d'hiver conformes à la règle NY (<=2018) / Londres-5h (>=2019)
        r["att"]=np.where(r.an<2019,np.where(r.us,4,5),np.where(r.eu,4,5)); print("conformes par an",r.assign(ok=r.att==r.h).groupby("an").ok.mean().round(2).to_dict())
        # avant 2012 : pics horaires
        a=c[:"2011"].pct_change(fill_method=None).abs(); f=a[(a.index.dayofweek==(4 if pair[0]=="X" else 2))&(a.index.hour>=7)&(a.index.hour<=11)]
        for y,g in f.groupby(f.index.year):
            k=np.array([us(x) for x in g.index.normalize()]); print("  pic",y,"hiver",list(g[~k].groupby(g[~k].index.strftime("%H:%M")).mean().nlargest(3).index),"été",list(g[k].groupby(g[k].index.strftime("%H:%M")).mean().nlargest(3).index))
