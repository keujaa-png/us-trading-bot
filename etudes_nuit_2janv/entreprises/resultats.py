"""Dates de résultats : 8-K 2.02 (ou 7.01/9.01 absent) avant chaque 10-Q/10-K -> data/resultats.parquet"""
import sys,pickle; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
D=pd.read_parquet('data/depots.parquet',columns=['cik','form','filingDate','reportDate','items','accepte'])
def seance(acc):
    """séance de réaction : le jour même si accepté avant 16 h, sinon la suivante"""
    j=acc.dt.normalize(); ap=(acc.dt.hour>=16)
    p=I.searchsorted(j); p=p+((ap)&(np.append(I,pd.Timestamp('2200'))[np.minimum(p,len(I))]==j)).to_numpy()
    return p
E8=D[(D.form=='8-K')&D['items'].str.contains('2.02',regex=False)].dropna(subset=['accepte']).sort_values('accepte')
Q=D[D.form.isin(['10-Q','10-K','10-KT','10-QT','10-K405'])].dropna(subset=['accepte','reportDate']).sort_values('accepte').drop_duplicates(['cik','reportDate'])
L=[]
for c,q in Q.groupby('cik'):
    e=E8[E8.cik==c]; a=e.accepte.to_numpy()
    for r in q.itertuples():
        k=a.searchsorted(np.datetime64(r.accepte),side='right')-1
        # 8-K déposé le même jour, même après : accepté
        k2=a.searchsorted(np.datetime64(r.accepte.normalize()+pd.Timedelta(days=1)),side='right')-1
        k=max(k,k2)
        if k>=0 and a[k]>=np.datetime64(r.accepte-pd.Timedelta(days=60)) and a[k]>np.datetime64(r.reportDate): L.append((c,r.reportDate,r.accepte,pd.Timestamp(a[k]),1))
        else: L.append((c,r.reportDate,r.accepte,r.accepte,0))
X=pd.DataFrame(L,columns=['cik','fin','dep','ann','huitk'])
X['R']=seance(X.ann); X=X[X.ann>='2000-01-01'].sort_values(['cik','ann']).drop_duplicates(['cik','R'])
X.to_parquet('data/resultats.parquet')
print(len(X)); print(X.groupby(X.ann.dt.year).agg(n=('cik','size'),soc=('cik','nunique'),h=('huitk','mean')).T.round(2).to_string())
x=X[X.cik==320193].tail(8); print(x.assign(j=[I[min(r,len(I)-1)] for r in x.R]))
# régularité : R(t) contre R(t-1 an)+364 j
X['prev']=X.ann.dt.normalize()+pd.Timedelta(days=364)
