from outils import *
from v1_comptes import F,matrice,quint
X=pd.read_pickle(B+'X.pkl'); D=pd.read_parquet(B+'depots.parquet',columns=['cik','form','filingDate','reportDate','items','accepte']); D=D[D.cik.isin(c2k)].copy(); D['k']=D.cik.map(c2k); D['it']=D['items'].fillna('')
D['j']=D.accepte.dt.normalize().fillna(D.filingDate); D['s']=I.searchsorted(D.j)+1; D=D[D.s<N]; O=np.zeros(A.shape,bool)
# V1 saisonnalité
x=F[(F.tag=='NetIncomeLoss')&F.debut.notna()].copy(); x['n']=(x.fin-x.debut).dt.days; x=x.sort_values('filed')
q3=x[x.n.between(80,100)].drop_duplicates(['cik','fin'])[['cik','fin','val','filed']]
an_=x[x.n.between(350,380)].drop_duplicates(['cik','fin']); m9=x[x.n.between(260,285)].drop_duplicates(['cik','debut'])
q4=an_.merge(m9[['cik','debut','val']],on=['cik','debut'],suffixes=('','_9')); q4=q4.assign(val=q4.val-q4.val_9)[['cik','fin','val','filed']]
Q=pd.concat([q3,q4]).sort_values('filed').drop_duplicates(['cik','fin']); ac=F[F.tag=='Assets'].sort_values('filed').drop_duplicates(['cik','fin'])[['cik','fin','val']]
Q=Q.merge(ac,on=['cik','fin'],suffixes=('','_a')); Q=Q[Q.val_a>0]; Q['x']=Q.val/Q.val_a
par={c:g.sort_values('fin') for c,g in Q.groupby('cik')}; L=[]; jm={m:np.flatnonzero(MOIS==m) for m in np.unique(MOIS)}; note={}
for r in X[X.ann>='2010-01-01'].itertuples():                                                     # r : annonce d'il y a un an ; trimestre à venir = fin + 1 an
    g=par.get(r.cik); 
    if g is None: continue
    j=pd.Timestamp(I[r.R])+pd.Timedelta(days=364); m=j.year*12+j.month
    if m not in jm or m-1 not in jm: continue
    conn=I[jm[m-1][-1]]-pd.Timedelta(days=1); fq=r.fin+pd.Timedelta(days=365)
    h=g[(g.filed<conn)&(g.fin<=fq-pd.Timedelta(days=340))&(g.fin>fq-pd.Timedelta(days=365*5+372))]
    if len(h)<12: continue
    rk=h.x.rank(pct=True); e=((fq-h.fin).dt.days%365.25); mm=(e<20)|(e>345)
    if mm.sum()>=3: note[(r.k,m)]=rk[mm].mean()
S,Sn=O.copy(),O.copy(); par_m={}
for (k,m),v in note.items():
    if U1[jm[m-1][-1],k]: par_m.setdefault(m,[]).append((v,k))
for m,l in par_m.items():
    l.sort(); n=len(l)//5
    if n<3: continue
    a,b=jm[m-1][-1],jm[m][-1]
    for v,k in l[:n]: Sn[a:b,k]=True
    for v,k in l[-n:]: S[a:b,k]=True
S&=U1;Sn&=U1; print('V1 titres/jour',S[4000:].sum(1).mean(),Sn[4000:].sum(1).mean(),'début',I[np.flatnonzero(S.any(1))[0]])
essai('V1 saisonnalité des bénéfices',lambda f:pf(S,Sn,base=B1,f=f)[0])
# V2, V3
s4=D[(D.form=='S-4')].sort_values('s'); s4v={k:g.s.to_numpy() for k,g in s4.groupby('k')}; f2=D[(D.form=='8-K')&D.it.str.contains('2.01',regex=False)]
S=O.copy(); n=0
for k,s in zip(f2.k,f2.s):
    a=s4v.get(k)
    if a is not None and ((a<s)&(a>=s-252)).any(): S[s:s+21,k]=True; n+=1
S&=U2; print('V2 opérations',n,'titres/jour',S[3000:].sum(1).mean()); essai('V2 acquéreurs en actions après clôture',lambda f:pf(S,base=B2,c=1.5e-3,f=f)[0])
S=O.copy()
for k,a in s4v.items():
    der=-999
    for s in a:
        if s-der>126: S[s:s+63,k]=True
        der=s
S&=U2; print('V3 titres/jour',S[3000:].sum(1).mean()); essai('V3 acquéreurs en actions vendus au S-4',lambda f:pf(O,S,base=B2,c=1.5e-3,pretn=.01,f=f)[0])
# V4
d=pd.read_parquet(B+'divid.parquet'); d=d[(d.type=='D')&(d.val>0)].copy(); d['j']=pd.to_datetime(d.date,unit='s',utc=True).dt.tz_convert('America/New_York').dt.normalize().dt.tz_localize(None); d['k']=d.t.map(col); d=d.sort_values(['k','j']); d['s']=I.searchsorted(d.j)
g=d.groupby('k'); d['r']=d.val/g.val.shift(1); d['e']=(d.j-g.j.shift(1)).dt.days; d=d[d.s<N]; PA=O.copy(); S,Sn=O.copy(),O.copy()
for k,s in zip(d.k,d.s): PA[s:s+256,k]=True
for r in d[d.e.between(60,120)].itertuples():
    if 1.10<=r.r<=3: S[r.s:r.s+63,r.k]=True
    elif r.r<=.8: Sn[r.s:r.s+63,r.k]=True
UP=U1&PA; S&=UP; Sn&=UP; print('V4 titres/jour',S[3000:].sum(1).mean(),Sn[3000:].sum(1).mean()); BP=panier_eq(UP); essai('V4 dividendes relevés contre baissés',lambda f:pf(S,Sn,base=BP,f=f)[0])
# V5
q=D[D.form.isin(['10-K','10-Q'])&D.reportDate.notna()].sort_values('j').drop_duplicates(['cik','reportDate']); q['l']=(q.j-q.reportDate).dt.days; L=[]
for k,g in q.groupby('k'):
    rd,l,s,fo=g.reportDate.to_numpy(),g.l.to_numpy(),g.s.to_numpy(),g.form.to_numpy()
    for i in range(1,len(g)):
        dd=(rd[i]-rd[:i]).astype('timedelta64[D]').astype(int); o=np.flatnonzero((np.abs(dd-365)<=10)&(fo[:i]==fo[i]))
        if len(o) and 0<l[i]<200 and 0<l[o[-1]]<200: L.append((k,s[i],float(l[i]-l[o[-1]])))
Z=matrice(L,130); print('V5'); S,Sn=quint(Z,U1,-1); essai('V5 rapports en avance contre en retard',lambda f:pf(S,Sn,base=B1,f=f)[0])
# V6
x=D[(D.form=='8-K')&(D.accepte.dt.dayofweek==4)&(D.accepte.dt.hour>=17)&~D.it.str.contains('2.02',regex=False)&~D.it.str.contains('5.07',regex=False)]; S=O.copy()
for k,s in zip(x.k,x.s): S[s:s+21,k]=True
S&=U1; print('V6 dépôts',len(x),'titres/jour',S[3000:].sum(1).mean()); essai('V6 8-K du vendredi soir vendus',lambda f:pf(O,S,base=B1,f=f)[0])
