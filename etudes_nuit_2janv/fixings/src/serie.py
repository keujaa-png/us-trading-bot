# Séries minute en UTC (index), à partir des fichiers bruts recalés. + vérification par les pics d'agitation.
from heure import *
def serie(pair):
    f=H+pair+"_utc.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    d=pd.read_pickle(H+pair+"_raw.pkl").astype(float); a,b=d[:"2018-12-31"],d["2019-01-01":]
    ia=a.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC"); ib=(b.index+pd.Timedelta(hours=5)).tz_localize(LO,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
    d=pd.concat([a.set_axis(ia),b.set_axis(ib)]); d=d[d.index.notna()]; d=d[~d.index.duplicated()].sort_index(); d.to_pickle(f); return d
if __name__=="__main__":
    for p in ("XAUUSD","XAGUSD","WTIUSD","BCOUSD"):
        d=serie(p); ny=d.index.tz_convert(NY).tz_localize(None); a=pd.Series(np.log(d.h/d.l).to_numpy(),ny)
        dw=4 if p[0]=="X" else 2; f=a[(a.index.dayofweek==dw)&(a.index.hour>=7)&(a.index.hour<=14)]
        if p[0]=="X": f=f[f.index.day<=7]
        ete=np.array([us(x) for x in f.index.normalize()]); euv=np.array([eu(x) for x in f.index.normalize()]); print("==",p)
        for y,g in f.groupby(f.index.year):
            k=f.index.year==y; o={}
            for lab,q in (("hiver",k&~ete&~euv),("decalage",k&ete&~euv|k&~ete&euv),("ete",k&ete&euv)):
                g=f[q]; o[lab]=list(g.groupby(g.index.strftime("%H:%M")).mean().nlargest(2).index) if len(g) else []
            # pause du soir : minutes présentes entre 16h et 19h
            z=ny[ny.year==y]; c=pd.Series(1,z).groupby([z.hour]).size(); print(y,o,"minutes par heure 16-19h",[int(c.get(h,0)/250) for h in (16,17,18,19)])
