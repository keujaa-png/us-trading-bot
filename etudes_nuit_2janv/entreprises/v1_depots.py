from outils import *
D=pd.read_parquet(B+'depots.parquet',columns=['cik','form','filingDate','items','accepte','fileNumber']); D=D[D.cik.isin(c2k)&(D.filingDate>='2004-06-01')].copy()
D['j']=D.accepte.dt.normalize().fillna(D.filingDate); D['s']=I.searchsorted(D.j)+1; D['k']=D.cik.map(c2k); D=D[D.s<N]
def coup(x,duree):
    S=np.zeros(A.shape,bool)
    for k,s in zip(x.k,x.s): S[s:s+duree,k]=True
    return S&U2
O=np.zeros(A.shape,bool)
x=D[D.form.isin(['NT 10-K','NT 10-Q'])]; S=coup(x,63); print('F1 dépôts',len(x),'titres/jour',S[3000:].sum(1).mean())
essai('F1 dépôts en retard vendus',lambda f:pf(O,S,base=B2,c=1.5e-3,pretn=.03,f=f)[0])
it=D['items'].fillna(''); x=D[(D.form=='8-K')&(it.str.contains('4.02',regex=False)|it.str.contains('2.06',regex=False))]; S=coup(x,63); print('F2 dépôts',len(x),'titres/jour',S[3000:].sum(1).mean())
essai('F2 comptes non fiables ou dépréciation vendus',lambda f:pf(O,S,base=B2,c=1.5e-3,pretn=.03,f=f)[0])
x=D[D.form.isin(['SC 13D','SCHEDULE 13D'])&D.fileNumber.fillna('').str.startswith('005-')]; S=coup(x,63); print('F3 dépôts',len(x),'titres/jour',S[3000:].sum(1).mean())
essai('F3 activistes 13D achetés',lambda f:pf(S,base=B2,c=1.5e-3,f=f)[0])
