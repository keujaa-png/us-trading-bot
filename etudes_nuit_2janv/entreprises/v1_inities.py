from outils import *
X=pd.read_parquet(B+'inities.parquet'); X=X[(X.fd-X.td).dt.days.between(0,60)]; X['s']=I.searchsorted(X.fd)+1      # clôture de la séance suivant le dépôt
X['diri']=X.rel.fillna('').str.contains('Officer|Director')
def coup(ev,duree,U):
    S=np.zeros(A.shape,bool)
    for k,s in ev:
        if s<N: S[s:s+duree,k]=True
    return S&U
# I1 achats groupés
P=X[(X.code=='P')&X.diri].sort_values('fd'); ev=[];
for c,g in P.groupby('cik'):
    f=g.fd.to_numpy(); o=g.own.to_numpy(); v=g.v.to_numpy(); s=g.s.to_numpy(); der=None
    for i in range(len(g)):
        a=f.searchsorted(f[i]-np.timedelta64(30,'D')); 
        if len(set(o[a:i+1]))>=3 and v[a:i+1].sum()>=1e5 and np.median(v[a:i+1])<1e9:
            if der is None or s[i]>der: ev.append((c,s[i])); der=s[i]
n=len(ev); av=[(c2k[c],s) for c,s in ev if c in c2k]; print('I1 événements',n,'dans la liste avec prix',len(av))
S=coup(av,63,U2); print('I1 titres/jour',{y:round(S[I.year==y].sum(1).mean(),1) for y in range(2007,2027,2)})
essai('I1 achats groupés de dirigeants',lambda f:pf(S,base=B2,c=1.5e-3,f=f)[0])
# I2 opportunistes
X['a']=X.td.dt.year; X['mo']=X.td.dt.month; Y=X[X.diri&X.a.between(2003,2027)]
an={};mm={}
for o,c,a,m in Y[['own','cik','a','mo']].drop_duplicates().itertuples(index=False): an.setdefault((o,c),set()).add(a); mm.setdefault((o,c),set()).add((a,m))
ea,ev_=[],[]
for r in Y[Y.cik.isin(c2k)].itertuples():
    q=(r.own,r.cik); a=r.fd.year
    if not all(a-i in an[q] for i in(1,2,3)): continue
    if any(all((a-i,m) in mm[q] for i in(1,2,3)) for m in range(1,13)): continue
    (ea if r.code=='P' else ev_).append((c2k[r.cik],r.s))
Sa,Sv=coup(ea,21,U2),coup(ev_,21,U2); Sa,Sv=Sa&~Sv,Sv&~Sa; print('I2 achats, ventes par jour',Sa[3000:].sum(1).mean(),Sv[3000:].sum(1).mean())
essai('I2 dirigeants opportunistes, achat contre vente',lambda f:pf(Sa,Sv,base=B2,c=1.5e-3,pretn=.01,f=f)[0])
# I3, I4 : toutes sociétés
Xd=X[X.diri]; SIC=None
import json,zipfile,os
if not os.path.exists(B+'sic.pkl'):
    z=zipfile.ZipFile('sec/submissions.zip'); nn=set(z.namelist()); dd={}
    for c in Xd.cik.unique():
        f=f'CIK{int(c):010d}.json'
        if f in nn:
            h=z.open(f).read(4000).decode('utf8','ignore'); import re; m=re.search(r'"sic":"(\d+)"',h); dd[int(c)]=int(m.group(1)) if m else 0
    pd.Series(dd).to_pickle(B+'sic.pkl')
SIC=pd.read_pickle(B+'sic.pkl')
def secteur(s):
    if s in range(1300,1400) or s in range(2900,3000) or s in range(1200,1300): return 'XLE'
    if s in range(1000,1200) or s in range(1400,1500) or s in range(2600,2700) or s in range(2800,2830) or s in range(2850,2900) or s in range(3200,3400) or s in range(2400,2500): return 'XLB'
    if s in range(2833,2837) or s in range(3840,3852) or s in range(8000,8100) or s in(8731,5047,5122,6324): return 'XLV'
    if s in range(2000,2200) or s in range(5400,5500) or s in(2840,2841,2842,2844,5140,5141,5912,5331): return 'XLP'
    if s in range(3570,3580) or s in range(3660,3700) or s in range(7370,7380) or s in range(3820,3830) or s in range(4800,4830) or s in(5045,5065): return 'XLK'
    if s in range(4900,4992): return 'XLU'
    if s in range(6000,6800): return 'XLF'
    if s in range(3700,3717) or s in range(2300,2400) or s in range(2500,2600) or s in range(3000,3200) or s in range(5200,6000) or s in range(7000,7370) or s in range(7800,8000) or s in range(2700,2800) or s in range(4830,4900) or s in range(3630,3660) or s in range(1520,1540): return 'XLY'
    if s in range(1500,1800) or s in range(3400,3800) or s in range(4000,4800) or s in range(5000,5200) or s in range(7380,7400) or s in range(8700,8745): return 'XLI'
    return None
Xd=Xd.assign(sec=Xd.cik.map(SIC).fillna(0).astype(int).map(secteur)); print('part classée',Xd.sec.notna().mean().round(2)); print(Xd.groupby('sec').size().to_dict())
fin=Xd.fd.max(); print('dernier dépôt',fin)
def rapport(D):
    r=pd.Series(np.nan,I); f=D.fd.to_numpy(); D=D.sort_values('fd'); f=D.fd.to_numpy(); cd=(D.cik*10_000_000_0+D.own).to_numpy(); p=(D.code=='P').to_numpy()
    for t in FINs:
        d=I[t]-pd.Timedelta(days=1)                                                 # un jour de marge
        if d<pd.Timestamp('2006-04-01') or d>fin+pd.Timedelta(days=5): continue
        a,b=f.searchsorted(np.datetime64(d-pd.Timedelta(days=90))),f.searchsorted(np.datetime64(d),side='right')
        P_,S_=len(np.unique(cd[a:b][p[a:b]])),len(np.unique(cd[a:b][~p[a:b]])); r.iloc[t]=P_/max(P_+S_,1)
    return r.iloc[FINs]
rt=rapport(Xd); print(rt.dropna()[::6].round(2).to_dict())
sg=(rt>rt.rolling(36,min_periods=30).mean()).astype(float).where(rt.rolling(36,min_periods=30).mean().notna()&rt.notna(),0).reindex(I).ffill().fillna(0); print('I3 part du temps',sg['2011':].mean())
PX=prix(['SPY','XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY']).pct_change(fill_method=None)
juger('[entreprises] I3 SPY quand les dirigeants achètent plus',lambda f:poche(PX.SPY-CASH,sg,f))
SE=['XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY']
sc=pd.concat({s:rapport(Xd[Xd.sec==s]) for s in SE},axis=1); sc=(sc-sc.rolling(36,min_periods=30).mean()).reindex(I).ffill()
juger('[entreprises] I4 secteurs où les dirigeants achètent',lambda f:croise(PX[SE],sc,3,f,pret=.005))
