import sys; sys.path.insert(0,'/tmp/etudes2')
from vixy_fort import *
fort=(al&(S<k.s200)); wn=w0.where(~fort,.2); tenu=wn.shift(1).fillna(0); wz=.95*(1-2*tenu); ws=.95*(1-2*tenu.shift(1).fillna(0))
X=pd.DataFrame({'secteurs':.5*k.DM,'levier':.5*k.TR,'zone':wz*zone,'soir':ws*so,'vixy':k.ajout(wn,vix,5e-4)}).reindex(i).fillna(0); X['levier']=base-X.secteurs; X['tout']=X[['secteurs','levier','zone','soir','vixy']].sum(axis=1); X['spy']=k.r('SPY'); X['qqq']=k.r('QQQ')
up=pd.DataFrame({'spy200':S>k.s200,'qqq200':k.Q>k.Q.rolling(200).mean()}).reindex(i)
for a in (2016,2019):
    y=X.loc[str(a)]; M=(1+y).groupby(y.index.to_period('M')).prod()-1; M['SSO on']=up.spy200.loc[str(a)].groupby(y.index.to_period('M')).mean(); M['QLD on']=up.qqq200.loc[str(a)].groupby(y.index.to_period('M')).mean(); M['vix']=k.V.reindex(y.index).groupby(y.index.to_period('M')).mean()/100
    print(a); print(M.map(lambda v:f"{v*100:+.1f}").to_string()); print('année',((1+y).prod()-1).map(lambda v:f"{v:+.1%}").to_dict()); print('somme simple',(y.sum()*100).round(1).to_dict())
    print('secteurs/ETF détenus fin de mois :'); 
    for m_ in pd.period_range(f'{a-1}-12',f'{a}-11',freq='M'):
        j=k.c.index[k.c.index.to_period('M')==m_][-1]; print('  ',m_,{n:round(v,2) for n,v in k.bs.dm_weights(k.c,j).items()})
