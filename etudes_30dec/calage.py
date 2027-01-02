"""Calage des contrats réels sur les ETF de l'étude, et règle jouée avec le calendrier américain."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science3 import *
sys.stdout=_o
if __name__=="__main__":
    F=pd.read_pickle('/tmp/fut/fut.pkl')['Close']; r=F.pct_change(fill_method=None)
    for a,b in (('ZN=F','IEF'),('ES=F','SPY'),('ZT=F','SHY'),('UB=F','TLT')):
        q=pd.DataFrame({'f':r[a],'e':E['Close'][b].pct_change(fill_method=None)})['2018':].dropna(); q=q[q.abs().max(axis=1)<.06].rolling(3).sum().dropna(); print(a,b,'bêta %.2f corr %.2f'%(q.cov().iloc[0,1]/q.e.var(),q.corr().iloc[0,1]),'dernier',F[a].dropna().iloc[-1],'ETF ajusté',E['Close'][b].dropna().iloc[-1])
    TX=lire()
    for t,p in (('XGB.TO','Canada'),('GOVT.AX','Australie'),('IGB.AX','Australie')):
        y=TX[p]/100; x=EU[t].dropna().pct_change(fill_method=None); q=pd.DataFrame({'e':x,'dy':y.diff()})['2018':].dropna().rolling(3).sum().dropna(); q=q[(q.e.abs()<.05)]; print(t,'duration effective %.1f corr %.2f'%(-q.cov().iloc[0,1]/q.dy.var(),q.corr().iloc[0,1]),'taux 10 ans %.2f'%(100*y.iloc[-1]))
    def prix(y,n,c=.06): return sum(c/2*100/(1+y/2)**k for k in range(1,2*n+1))+100/(1+y/2)**(2*n)
    for n,y,m_ in (('CGB (obligation de 8 ans)',.0375,8),('XT 10 ans',.0482,10)): p=prix(y,m_); print(n,'prix %.1f duration %.1f'%(p,-(prix(y+.0001,m_)-prix(y-.0001,m_))/p/.0002))
    # même règle avec le calendrier américain au lieu du calendrier local
    ref={}
    for t,k in (('XGB.TO',.6),('GOVT.AX',.6)):
        x=EU[t].dropna(); rr=x.pct_change(); rr=rr.where(rr.abs()<.08,0).fillna(0)
        for nom,d_ in (('local',None),('US',0),('US, un jour plus tard',1)):
            q=jours(x.index,5,5) if d_ is None else jours(I,5,5,d_).reindex(x.index,method='ffill').fillna(0); g=q*k*rr-q.diff().abs().fillna(0)*F1*k; g=g.groupby(I[np.minimum(I.searchsorted(g.index),len(I)-1)]).sum().reindex(I).fillna(0); ref[(t,nom)]=g; print(t,nom,'S 2012-18 %+.2f 2019-26 %+.2f'%(sh(g['2012-08':'2018']),sh(g['2019':])))
    for nom in ('local','US','US, un jour plus tard'): print('robot complet,',nom,f(add(base_ib+reeq(.5)+ref[('XGB.TO',nom)]+ref[('GOVT.AX',nom)],fut)['2011':]))
