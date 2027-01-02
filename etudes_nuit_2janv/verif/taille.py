import sys; sys.path.insert(0,'/tmp/nuit/kit'); from juge import *
r=pd.read_pickle('/tmp/nuit/verif/r.pkl'); g=pd.read_pickle('/tmp/nuit/verif/g.pkl')
x=r.where(g).dropna()
def poc(cible,co,maxi=2.):
    # taille : agitation des 63 derniers jours ouvrés (tous les jours) x racine(71 trades), connue la veille
    v=r.rolling(63,min_periods=40).std().shift(1); w=(cible/(v*71**.5)).clip(upper=maxi)
    return lambda f: ((w*(r-co*f)).where(g).dropna()).groupby(level=0).sum().reindex(I.union(r.index)).fillna(0).pipe(lambda s: s.groupby(I.searchsorted(s.index).clip(max=len(I)-1)).sum().rename(index=dict(enumerate(I))))
for c in(.03,.05):
    for co in(1.0e-4,1.4e-4): juger(f"VERIF gotobi refait, risque {c:.0%}, frais {co*1e4:.1f} pb",poc(c,co))
p=poc(.03,1.4e-4)(1); print('gain par an %', (100*p.groupby(p.index.year).sum()).round(1).to_dict()); print('moyenne 2011-26',100*p['2011':].mean()*252,'2019-26',100*p['2019':].mean()*252,'2023-26',100*p['2023':].mean()*252)
v=r.rolling(63,min_periods=40).std().shift(1); w=(.03/(v*71**.5)).clip(upper=2); print('taille moyenne',w[g]['2011':].mean(), w[g]['2023':].mean(),'pire jour',100*(w*r)[g]['2011':].min(),(w*r)[g]['2011':].idxmin())
