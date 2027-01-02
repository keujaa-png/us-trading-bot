# Contre-vérification des deux corrections : étiquette de minute et intérêts de nuit
import sys; sys.path.insert(0,'/tmp/nuit/kit'); from juge import *
import datetime as dt
H='/tmp/nuit/agents/seance/hist/'
s=pd.read_pickle(H+'USDJPY_long.pkl'); s=s[~s.index.duplicated()].sort_index()
# 1. l'étiquette : premier vendredi du mois, 8h30 New York : dans quelle minute étiquetée le prix saute-t-il ?
n=s.copy(); n.index=n.index.tz_convert('America/New_York'); z={}
for a,b in((2003,2011),(2012,2018),(2019,2022),(2023,2026)):
    m={k:[] for k in range(-2,4)}
    for y in range(a,b+1):
        for mo in range(1,13):
            d=pd.Timestamp(y,mo,1); d+=pd.Timedelta(days=(4-d.weekday())%7)
            for k in m:
                try: m[k].append(abs(n.loc[str(d.date())+' '+(dt.datetime(2000,1,1,8,30)+dt.timedelta(minutes=k)).strftime('%H:%M')].iloc[-1]/n.loc[str(d.date())+' '+(dt.datetime(2000,1,1,8,30)+dt.timedelta(minutes=k-1)).strftime('%H:%M')].iloc[-1]-1)*1e4)
                except Exception: pass
    z[f'{a}-{b}']={f'8:{30+k}':round(float(np.median(v)),1) for k,v in m.items() if v}
print('saut médian (pb) entre la clôture de la minute étiquetée et la précédente'); print(pd.DataFrame(z).to_string())
# 2. taux : écart US - Japon à un jour
us=fred('DFF'); jp=fred('IRSTCI01JPM156N'); ec=(us-jp.shift(30).ffill()).clip(lower=-1); print('écart de taux moyen', {k:round(float(ec[k].mean()),2) for k in('2003','2007','2012','2018','2021','2023','2024','2025','2026')})
src=open('/tmp/nuit/verif/g.py').read().split("r=gain(0,0,9,55)")[0].split("print('FXCM'")[0].rsplit('\n',1)[0]; exec(src+"\n"+open('/tmp/nuit/verif/g.py').read().split("print(f.head(2))\n")[1].split("r=gain(0,0,9,55)")[0])
def serie(h2,m2,h1=(23,59)):
    o={}
    for d in J:
        a=px(d,7,14) if d.weekday()==0 else px(d-dt.timedelta(1),23,59); o[pd.Timestamp(d)]=px(d,h2,m2)/a-1
    return pd.Series(o)
g=pd.Series([d in G for d in J],pd.to_datetime(J))
# nuits d'intérêt : passage de 17h New York le soir d'avant ; mercredi soir NY = 3 jours (règlement à 2 jours) ; lundi (achat après l'ouverture) = 0
nuits=pd.Series([{0:0,1:1,2:1,3:3,4:1}[d.weekday()] for d in J],g.index); car=nuits*ec.reindex(ec.index.union(g.index)).ffill().reindex(g.index)/100/360
R={}
for nom,(h,m) in {'sortie 9h55 pile':(9,54),'sortie 9h56':(9,55),'étalée 9h50-9h55':None or (0,0)}.items():
    R[nom]=serie(h,m) if h else sum(serie(9,k) for k in range(50,55))/5
for nom,r in R.items():
    for lab,q in(('comptant',r),('avec intérêts',r+car)):
        o=[]
        for a,b in(('2001','2010'),('2011','2018'),('2019','2022'),('2023','2026')):
            x=q[g][a:b].dropna(); y=q[~g][a:b].dropna(); o.append('%.1f (t %.1f) contre %.1f'%(1e4*x.mean(),x.mean()/x.std()*len(x)**.5,1e4*y.mean()))
        x=q[g].dropna(); print(f'{nom:18s} {lab:14s}',' | '.join(o),'| total t %.1f n %d'%(x.mean()/x.std()*len(x)**.5,len(x)))
def poc(r,cible,co,maxi=2.):
    v=r.rolling(63,min_periods=40).std().shift(1); w=(cible/(v*71**.5)).clip(upper=maxi)
    return lambda f: ((w*(r-co*f)).where(g).dropna()).pipe(lambda s: s.groupby(I.searchsorted(s.index).clip(max=len(I)-1)).sum().rename(index=dict(enumerate(I))))
for nom in R:
    q=R[nom]+car; juger(f"VERIF2 gotobi 6J, {nom}, risque 3%",poc(q,.03,1.4e-4))
p=poc(R['étalée 9h50-9h55']+car,.03,1.4e-4)(1); print({k:round(v,1) for k,v in (100*p.groupby(p.index.year).sum()).items() if k>2000}); print('moyenne simple/an 2011-26 %.1f ; 2019-26 %.1f ; 2023-26 %.1f ; recul max seul %.1f'%(100*p['2011':].sum()/16,100*p['2019':].sum()/8,100*p['2023':].sum()/4,100*((1+p).cumprod()/(1+p).cumprod().cummax()-1).min()))
p.to_pickle('/tmp/nuit/verif/gotobi_final.pkl')
