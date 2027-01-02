# construit les séries minute utilisées : S&P (histdata CFD 2010-11 -> 2026-11, UTC) ; SPY 2008-2021 (UTC) ; contrôle d'horaire année par année. Aucun résultat de stratégie ici.
import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
s=raw_hist("SPXUSD"); s.to_pickle("data/SPX_utc.pkl"); print("SPX",len(s),s.index[0],s.index[-1])
y=pd.read_pickle("/tmp/etudes2/spy1.pkl"); k=pd.DatetimeIndex(pd.to_datetime((y.t+pd.Timedelta(hours=2)).values)).tz_localize(NY).tz_convert("UTC")
y=pd.DataFrame(dict(c=y.close.values,o=y.open.values,v=y.volume.values),index=k).sort_index(); y=y[~y.index.duplicated()]; y.to_pickle("data/SPY_utc.pkl"); print("SPY",len(y),y.index[0],y.index[-1])
n=pd.read_pickle(D+"NQ_long.pkl").close
def ret5(x): return np.log(x.resample("5min").last().ffill(limit=2)).diff()
rs,ry,rn=ret5(s.c),ret5(y.c),ret5(n)
def lag(a,b,sel):
    o={}
    for L in (-60,-5,0,5,60): o[L]=round(a[sel(a.index)].corr(b.shift(L//5)),3)
    return o
us=lambda i: np.array([bool(x.dst()) for x in i.tz_convert(NY)]) 
for an in range(2010,2027):
    m=lambda i:i.year==an
    # semaines où l'Europe et les US ne sont pas à la même heure
    d=pd.date_range(f"{an}-01-01",f"{an}-12-31",tz="UTC"); dec=[t for t in d if (t.tz_convert(NY).dst()!=pd.Timedelta(0))!=(t.tz_convert(LO).dst()!=pd.Timedelta(0))]
    D0=set(x.date() for x in dec); q=lambda i: np.isin(i.normalize(),pd.DatetimeIndex(dec))
    h=s.c[s.index.year==an]; r=np.log(h).diff().abs(); g=r.groupby(h.index.tz_convert(NY).strftime("%H:%M")).mean(); top=g.nlargest(4).index.tolist()
    h2=h[q(h.index)]; r=np.log(h2).diff().abs(); g=r.groupby(h2.index.tz_convert(NY).strftime("%H:%M")).mean(); top2=g.nlargest(3).index.tolist() if len(h2) else None
    print(an,"n",len(h),"jours",h.index.normalize().nunique(),"| pics",top,"| semaines décalées",top2,"| SPX/SPY",lag(rs,ry,m) if an<=2021 else "","| SPX/NQ",lag(rs,rn,m),"| décalées SPX/NQ",lag(rs,rn,lambda i:m(i)&q(i)),flush=True)
