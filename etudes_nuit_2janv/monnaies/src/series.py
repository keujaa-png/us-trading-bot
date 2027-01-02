import sys,os,glob,zipfile; sys.path.insert(0,"/tmp/nuit/agents/seance/src"); sys.path.insert(0,"/tmp/nuit/kit")
from base import *
X="/tmp/nuit/agents/monnaies/"; Y="/tmp/nuit/agents/yen/data/"
def brut_hist(p):
    L=[]
    for f in sorted(glob.glob(X+f"hist/{p}_20*.zip")):
        if os.path.getsize(f)<5000: continue
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        d=pd.read_csv(z.open(n),sep=";",header=None,usecols=[0,4],names=["t","c"]); L.append(pd.Series(d.c.to_numpy(float),pd.to_datetime(d.t,format="%Y%m%d %H%M%S")))
    h=pd.concat(L).sort_index(); return h[~h.index.duplicated()]
def utc(h):
    a_,b=h[:"2018-12-31"],h["2019-01-01":]
    ia=a_.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC"); ib=(b.index+pd.Timedelta(hours=5)).tz_localize(LO,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
    h=pd.concat([a_.set_axis(ia),b.set_axis(ib)]); h=h[h.index.notna()].sort_index(); return h[~h.index.duplicated()]
def serie(p):
    f=X+f"data/{p}.pkl"
    if p in ("EURUSD","AUDUSD","NZDUSD"): return pd.read_pickle(Y+p+"_long.pkl")
    if os.path.exists(f): return pd.read_pickle(f)
    h=utc(brut_hist(p))
    if p=="GBPUSD":
        m=fx(p)[0]; hh=set(ns64(m.index.floor("h"))); x=h[~pd.Series(ns64(h.index.floor("h"))).isin(hh).to_numpy()]; h=pd.concat([m,x]).sort_index(); h=h[~h.index.duplicated()]
    h.to_pickle(f); return h
def cc(x,y):
    y=np.nan_to_num(y.to_numpy()); x=x.clip(-.005,.005).to_numpy(); return abs(np.corrcoef(x,y)[0,1]) if y.std()>0 and x.std()>0 else 0.
def calage(p):
    """chaque semaine : décalage (heures) entre la série convertie en UTC et EURUSD qui maximise la corrélation des |mouvements| de 5 min"""
    s=serie(p).resample("5min").last().ffill(limit=6); e=pd.read_pickle(Y+"EURUSD_long.pkl").resample("5min").last().ffill(limit=6)
    rs,re=s.pct_change(fill_method=None),e.pct_change(fill_method=None); R=[]
    for w,x in rs.groupby(rs.index.tz_localize(None).to_period("W")):
        x=x.dropna()
        if len(x)<800: continue
        b=[]
        for k in range(-6,7):
            y=re.reindex(x.index+pd.Timedelta(hours=k)); 
            b.append((cc(x,y),k))
        b.sort(reverse=True); R.append((w.start_time,b[0][1],b[0][0],b[1][0]))
    return pd.DataFrame(R,columns=["sem","dec","c","c2"])
if __name__=="__main__":
    for p in sys.argv[1:]:
        h=serie(p); print(p,len(h),h.index[0],h.index[-1],"minutes/an (k)",{k:int(v/1000) for k,v in h.groupby(h.index.year).size().items()})
        r=calage(p); ny=lambda t: bool(pd.Timestamp(t).tz_localize(NY).dst()); lo=lambda t: bool(pd.Timestamp(t).tz_localize(LO).dst())
        r["ecart_ete"]=[ny(t+pd.Timedelta(days=2))!=lo(t+pd.Timedelta(days=2)) for t in r["sem"]]; r["an"]=r["sem"].dt.year
        r=r[r.c>0]; bad=r[(r.dec!=0)]; print("  semaines",len(r),"decalage nul",(r.dec==0).sum(),"| semaines d'heure d'ete decalee : ",len(r[r.ecart_ete]),"dont nul",(r[r.ecart_ete].dec==0).sum(),"| autres :",bad.groupby(["an","dec"]).size().to_dict())
