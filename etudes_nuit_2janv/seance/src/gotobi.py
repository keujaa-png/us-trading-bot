import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
import holidays
JH=holidays.Japan(years=range(2000,2028))
def ouvre_jp(d): return d.dayofweek<5 and d.date() not in JH and not (d.month==1 and d.day<=3) and not (d.month==12 and d.day==31)
W=pd.bdate_range("2001-01-08","2026-12-24"); JP=pd.DatetimeIndex([d for d in W if ouvre_jp(d)]); SJ=set(JP)
def longue():
    f=D+"USDJPY_long.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    h=pd.read_pickle(D+"USDJPY_hraw.pkl").astype(float); a_,b=h[:"2018-12-31"],h["2019-01-01":]
    ia=a_.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC"); ib=(b.index+pd.Timedelta(hours=5)).tz_localize(LO,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
    h=pd.concat([a_.set_axis(ia),b.set_axis(ib)]); h=h[h.index.notna()]; m=fx("USDJPY")[0]
    # FXCM prioritaire heure par heure, histdata là où FXCM n'a rien
    hh=set(ns64(m.index.floor("h"))); x=h[~pd.Series(ns64(h.index.floor("h"))).isin(hh).to_numpy()]
    m=pd.concat([m,x]).sort_index(); m=m[~m.index.duplicated()]; m.to_pickle(f); return m
def jours_gotobi(js=(5,10,15,20,25),fin=True,suivant=False):
    g=set()
    for per in pd.period_range("2001-01","2026-12",freq="M"):
        mm=[d for d in JP if d.year==per.year and d.month==per.month]
        for j in js:
            d=pd.Timestamp(per.year,per.month,j); k=0
            while d not in SJ and k<12: d+=pd.Timedelta(days=1 if suivant else -1); k+=1
            g.add(d)
        if fin and mm: g.add(max(mm))
    return np.array([d in g for d in JP])
def rend(U,h1="00:00",h2="09:55",dj=0,retard=1):
    A=ns64(a(JP,h1,TK,dj,retard).tz_convert("UTC")); lun=JP.dayofweek==0
    L=ns64(a(JP,"07:15",TK,0,retard-1).tz_convert("UTC")); A=pd.DatetimeIndex(np.where(lun,L,A)).tz_localize("UTC")
    return U.r(A,a(JP,h2,TK,0,retard-1 if retard>1 else 0))
def idee(r,g,sens=1,cout=1e-4,p=.28,cible=.05):
    lun=JP.dayofweek==0; m=pd.Series(r,JP).where(~lun).ffill(); w=taille(m,p,cible); ok=g&~np.isnan(r)&w.notna().to_numpy()
    return lambda k: attribuer((w*(sens*np.nan_to_num(r)-cout*k)).where(ok,0).fillna(0),JP)
