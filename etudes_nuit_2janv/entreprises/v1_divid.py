from outils import *
d=pd.read_parquet(B+'divid.parquet'); d=d[d.type=='D'].copy()
d['j']=pd.to_datetime(d.date,unit='s',utc=True).dt.tz_convert('America/New_York').dt.normalize().dt.tz_localize(None)
d['k']=d.t.map(col); d['s']=I.searchsorted(d.j); d=d[(d.s<N)&(d.val>0)]; d['m']=d.j.dt.year*12+d.j.dt.month
jm={m:np.flatnonzero(MOIS==m) for m in np.unique(MOIS)}
S=np.zeros(A.shape,bool); PA=S.copy()
for k,m in zip(d.k,d.m):
    if m+12 in jm and m+11 in jm: S[jm[m+11][-1]:jm[m+12][-1],k]=True
for k,s in zip(d.k,d.s): PA[s:s+256,k]=True
UP=U1&PA; S&=UP; BP=panier_eq(UP); print('D1 titres',S[3000:].sum(1).mean(),'payeurs',UP[3000:].sum(1).mean())
essai('D1 mois de dividende',lambda f:pf(S,base=BP,f=f)[0])
S=np.zeros(A.shape,bool)
for k,s in zip(d.k,d.s): S[max(s-6,0):max(s-1,0),k]=True
S&=U1; print('D2 titres',S[3000:].sum(1).mean())
essai('D2 cinq séances avant détachement',lambda f:pf(S,base=B1,f=f)[0])
