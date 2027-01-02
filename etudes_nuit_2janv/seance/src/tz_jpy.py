import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
import zipfile,glob
L=[]
for f in sorted(glob.glob(D+"USDJPY_20*.zip")):
    if os.path.getsize(f)<5000: continue
    z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]; d=pd.read_csv(z.open(n),sep=";",header=None,names=["t","o","h","l","c","v"]); d.index=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); L.append(d.c)
d=pd.concat(L).sort_index(); d=d[~d.index.duplicated()]; d.to_pickle(D+"USDJPY_hraw.pkl")
def us(t): return bool(pd.Timestamp(t).tz_localize(NY).dst())
def eu(t): return bool(pd.Timestamp(t).tz_localize(LO).dst())
# contre FXCM
m=fx("USDJPY")[0]; m.index=m.index.tz_localize(None)
res=[]
for w,x in d.groupby(d.index.to_period("W")):
    if w.start_time<pd.Timestamp("2012-01-09") or len(x)<4000: continue
    z=m[x.index[0]:x.index[-1]+pd.Timedelta(hours=7)]
    if len(z)<4000: continue
    r=x.pct_change(fill_method=None); b=max((r.corr(pd.Series(z.to_numpy(),z.index-pd.Timedelta(hours=h)).pct_change(fill_method=None)),h) for h in (3,4,5,6)); t=w.start_time+pd.Timedelta(days=2); res.append((w.start_time.year,us(t),eu(t),b[1],b[0]))
r=pd.DataFrame(res,columns=["an","us","eu","h","c"]); print("heures à ajouter au fichier pour avoir UTC"); print(r.groupby(["an","us","eu","h"]).c.agg(["size","median"]).to_string())
# avant 2012 : pic du vendredi emploi
a=d[:"2011"].pct_change(fill_method=None).abs(); f=a[(a.index.dayofweek==4)&(a.index.day<=7)]; f=f[(f.index.hour>=6)&(f.index.hour<=11)]
for y,g in f.groupby(f.index.year):
    o={}
    for lab,t in (("hiver",[not us(x) for x in g.index.normalize()]),("ete",[us(x) for x in g.index.normalize()])):
        q=g[t]; s=q.groupby(q.index.strftime("%H:%M")).mean().nlargest(2); o[lab]=list(s.index)
    print(y,o)
# semaines où US et EU different avant 2012 : heure du pic d'activité 8h30/10h ?
