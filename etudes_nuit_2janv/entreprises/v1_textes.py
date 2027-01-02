from outils import *
from v1_comptes import matrice,quint
x=pd.read_csv(B+'textes.csv',header=None,names=['cik','acc','ts','n','cos','jac','neg'],parse_dates=['ts']); x=x[x.cik.isin(c2k)].sort_values(['cik','ts'])
x['s']=I.searchsorted(x.ts.dt.normalize())+1; x['k']=x.cik.map(c2k); x['tn']=x.neg/x.n.replace(0,np.nan)
g=x.groupby('cik'); x['dt']=x.tn-g.tn.shift(1); x.loc[x.cos.isna(),'dt']=np.nan
print('10-K',len(x),'vides',(x.n==0).sum(),'comparés',x.cos.notna().sum(),'sociétés',x.cik.nunique()); print(x[['cos','jac','dt']].describe(percentiles=[.05,.2,.5,.8]).round(4).to_string()); print(x[x.cos.notna()].groupby(x.ts.dt.year).size().to_dict())
Z=matrice([(k,s,v) for k,s,v in zip(x.k,x.s,x.cos) if np.isfinite(v)],400); print('F4'); S,Sn=quint(Z,U1,1); essai('F4 Lazy Prices : 10-K stables contre 10-K changés',lambda f:pf(S,Sn,base=B1,f=f)[0])
Z=matrice([(k,s,v) for k,s,v in zip(x.k,x.s,x.dt) if np.isfinite(v)],400); print('V7'); S,Sn=quint(Z,U1,-1); essai('V7 ton du 10-K moins négatif contre plus négatif',lambda f:pf(S,Sn,base=B1,f=f)[0])
