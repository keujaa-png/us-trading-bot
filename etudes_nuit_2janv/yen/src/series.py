# Séries minute longues EURUSD, AUDUSD, NZDUSD (milieu, UTC), même méthode que seance/src/gotobi.longue
import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
import zipfile,glob
Y="/tmp/nuit/agents/yen/"
def brut_hist(p):
    L=[]
    for f in sorted(glob.glob(Y+f"hist/{p}_20*.zip")):
        if os.path.getsize(f)<5000: continue
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        d=pd.read_csv(z.open(n),sep=";",header=None,usecols=[0,4],names=["t","c"]); L.append(pd.Series(d.c.to_numpy(float),pd.to_datetime(d.t,format="%Y%m%d %H%M%S")))
    h=pd.concat(L).sort_index(); return h[~h.index.duplicated()]
def utc(h):
    a_,b=h[:"2018-12-31"],h["2019-01-01":]
    ia=a_.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC"); ib=(b.index+pd.Timedelta(hours=5)).tz_localize(LO,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
    h=pd.concat([a_.set_axis(ia),b.set_axis(ib)]); return h[h.index.notna()].sort_index()
def longue(p):
    f=Y+f"data/{p}_long.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    h=utc(brut_hist(p))
    if os.path.exists(D+p+".pkl"):
        m=fx(p)[0]; hh=set(ns64(m.index.floor("h"))); x=h[~pd.Series(ns64(h.index.floor("h"))).isin(hh).to_numpy()]; h=pd.concat([m,x]).sort_index()
    h=h[~h.index.duplicated()]; h.to_pickle(f); return h
if __name__=="__main__":
    for p in sys.argv[1:]:
        h=longue(p); print(p,len(h),h.index[0],h.index[-1]); print("minutes/an",h.groupby(h.index.year).size().to_dict())
