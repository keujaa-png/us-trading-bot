import sys,glob,zipfile; sys.path.insert(0,'/tmp/nuit/kit'); from juge import *
import jpholiday, datetime as dt
# lecture directe des zips, sans le code de l'agent
L=[]
for f in sorted(glob.glob('/tmp/nuit/agents/bourses/hist/JPXJPY*.zip')):
    z=zipfile.ZipFile(f)
    for n in z.namelist():
        if n.endswith('.csv'):
            with z.open(n) as h: L.append(pd.read_csv(h,sep=';',header=None,usecols=[0,1,4],names=['t','o','h','l','c','v']))
d=pd.concat(L); d.columns=['t','o','c'] if d.shape[1]==3 else d.columns; d['t']=pd.to_datetime(d.t,format='%Y%m%d %H%M%S'); d=d.drop_duplicates('t').set_index('t').sort_index(); print(d.shape,d.index[0],d.index[-1])
# heure : New York jusqu'à 2018, puis Londres-5h ; vérifiée par l'ouverture de Tokyo (volume absent : amplitude |clôture/ouverture| par minute)
a=d[:'2018-12-31'].copy(); a.index=a.index.tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT')
b=d['2019':].copy(); b.index=(b.index+pd.Timedelta(hours=5)).tz_localize('Europe/London',ambiguous='NaT',nonexistent='NaT')
d=pd.concat([x[x.index.notna()].tz_convert('Asia/Tokyo') for x in(a,b)]).sort_index()
m=(d.c/d.o-1).abs()*1e4; k=m.between_time('08:40','09:20')
for y in range(2011,2027):
    q=k[str(y)]; q=q.groupby(q.index.strftime('%H:%M')).mean().sort_values(ascending=False); print(y,list(q.index[:2]),end=' ; ')
print()
p=d.c; t=p.index.tz_localize(None).to_numpy().astype('datetime64[m]').astype('int64'); v=p.to_numpy()
def px(D,h,mi,tol=30):
    x=np.datetime64(dt.datetime(D.year,D.month,D.day,h,mi),'m').astype('int64'); i=np.searchsorted(t,x,side='right')-1
    return v[i] if i>=0 and x-t[i]<=tol else np.nan
ouv=lambda D: D.weekday()<5 and not jpholiday.is_holiday(D) and not(D.month==12 and D.day==31) and not(D.month==1 and D.day<=3)
J=[x.date() for x in pd.date_range('2010-11-15','2026-11-13') if ouv(x.date())]
spy=set(x.date() for x in brut(['SPY'])['Close'].dropna().index)
fin=lambda D:(15,29) if D>=dt.date(2024,11,5) else (14,59)
R={};F={}
for A,B in zip(J,J[1:]):
    entre=[A+dt.timedelta(i) for i in range(1,(B-A).days)]; f=any(x.weekday()<5 and x in spy for x in entre)
    c0=px(A,*fin(A)); s=px(B,9,29)/c0-1; g=px(B,*fin(B))/px(B,9,30)-1; R[pd.Timestamp(B)]=(s,g); F[pd.Timestamp(B)]=f
R=pd.DataFrame(R,index=['s','g']).T; F=pd.Series(F); G=(np.sign(R.s)*R.g)
for lab,M in(('retour de férié',F),('jours ordinaires',~F),('ordinaires, même amplitude',~F&(R.s.abs()>R.s[F].abs().median()))):
    o=[]
    for a_,b_ in(('2011','2018'),('2019','2022'),('2023','2026'),('2011','2026')):
        x=G[M][a_:b_].dropna(); o.append('%.1f (t %.1f, n %d)'%(1e4*x.mean(),x.mean()/x.std()*len(x)**.5,len(x)))
    print(f'{lab:28s}',' | '.join(o))
def idee(cible,co=3e-4):
    vol=R.g.rolling(63,min_periods=40).std().shift(1); w=(cible/(vol*12**.5)).clip(upper=2)
    return lambda f:((w*(G-co*f)).where(F).dropna()).pipe(lambda s:s.groupby(I.searchsorted(s.index).clip(max=len(I)-1)).sum().rename(index=dict(enumerate(I))))
juger('VERIF C01 retour de férié Japon, risque 3%',idee(.03)); juger('VERIF C01 retour de férié Japon, risque 5%',idee(.05)); g=idee(.03)(1); print((100*g.groupby(g.index.year).sum()).round(1)['2011':].to_dict() if 0 else {k:round(v,1) for k,v in (100*g.groupby(g.index.year).sum()).items() if k>2010}); g.to_pickle('/tmp/nuit/verif/c01.pkl')
