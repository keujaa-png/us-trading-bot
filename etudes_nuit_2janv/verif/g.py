# Recalcul indépendant : calendrier, prix, gain. N'importe rien du script de l'agent.
import pandas as pd, numpy as np, jpholiday, datetime as dt
H='/tmp/nuit/agents/seance/hist/'
f=pd.read_pickle(H+'USDJPY.pkl'); print('FXCM',f.shape,getattr(f,'columns',[]),f.index[0],f.index[-1]); print(f.head(2))
s=pd.read_pickle(H+'USDJPY_long.pkl'); s=s[~s.index.duplicated()].sort_index(); s.index=s.index.tz_convert('Asia/Tokyo')
ouv=lambda d: d.weekday()<5 and not jpholiday.is_holiday(d) and not (d.month==12 and d.day==31) and not (d.month==1 and d.day<=3)
J=[d.date() for d in pd.date_range('2001-01-04','2026-12-25') if ouv(d.date())]; S=set(J)
def prec(d):
    while d not in S: d-=dt.timedelta(1)
    return d
G=set()
for y in range(2001,2027):
    for m in range(1,13):
        fin=(pd.Timestamp(y,m,1)+pd.offsets.MonthEnd(0)).date()
        for k in(5,10,15,20,25,fin.day):
            d=dt.date(y,m,k)
            if d<J[0] or d>J[-1]: continue
            G.add(prec(d))
v=s.to_numpy(); t=s.index.tz_localize(None).to_numpy().astype('datetime64[m]').astype('int64')
def px(d,h,m,tol=30):
    x=np.datetime64(dt.datetime(d.year,d.month,d.day,h,m),'m').astype('int64'); i=np.searchsorted(t,x,side='right')-1
    return v[i] if i>=0 and x-t[i]<=tol else np.nan
def gain(h1,m1,h2,m2):
    return pd.Series({d: px(d,h2,m2)/(px(d,h1,m1) if d.weekday()>0 else px(d,max(h1,7),m1 if h1>7 else 15))-1 for d in J})
r=gain(0,0,9,55); r.index=pd.to_datetime(r.index); g=pd.Series([d in G for d in J],r.index)
P=[('2001','2010'),('2011','2018'),('2019','2026'),('2023','2026')]
for a,b in P:
    x=r[g][a:b].dropna(); y=r[~g][a:b].dropna(); print(a,b,'gotobi %.1f pb t %.1f n %d | autres %.1f pb t %.1f n %d'%(1e4*x.mean(),x.mean()/x.std()*len(x)**.5,len(x),1e4*y.mean(),y.mean()/y.std()*len(y)**.5,len(y)))
# profil autour du fixing : où est le sommet ?
pts=[(h,m) for h in range(0,16) for m in(0,15,30,45,50,55) if (h,m)>=(7,15)]; pts=sorted(set(pts+[(9,53),(9,54),(9,56),(9,57),(10,0),(10,5)]))
for nom,M in(('gotobi',g),('autres',~g)):
    D=[d for d,k in zip(J,M) if k and d.year>=2001]; base=np.array([px(d,7,15) for d in D]); z={f"{h}:{m:02d}":1e4*np.nanmean(np.array([px(d,h,m) for d in D])/base-1) for h,m in pts}
    print(nom,{k:round(x,1) for k,x in z.items()})
r.to_pickle('/tmp/nuit/verif/r.pkl'); g.to_pickle('/tmp/nuit/verif/g.pkl')
