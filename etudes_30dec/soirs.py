"""Achat du soir (clôture dans les 20 % du bas de la journée, revente à l'ouverture) sur d'autres marchés en futures. Critères : Sharpe > 0,3 sur 2011-18 et 2019-26 à 2 pb par côté, positif avant 2011."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science4 import *
sys.stdout=_o
if __name__=="__main__":
    F=E; cl,op,hi,lo=(F[k].reindex(I) for k in ('Close','Open','High','Low'))
    def soir(t,x=.2,haut=False,f=2e-4):
        ib=(cl[t]-lo[t])/(hi[t]-lo[t]); s=(ib>1-x) if haut else (ib<x); n=(op[t]/cl[t].shift(1)-1); n=n.where(n.abs()<.12,0).fillna(0); sg=-1 if haut else 1; return sg*s.shift(1).fillna(False).astype(float)*n-s.shift(1).fillna(False).astype(float)*2*f
    L_=[t for t in cl.columns if cl[t].count()>2500]
    R_=[]
    for t in L_:
        for h_ in (False,True):
            g=soir(t,haut=h_); S_=[sh(g[a:b]) for a,b in (('2003','2010'),('2011','2018'),('2019','2026'))]; R_.append((t,'vente après clôture haute' if h_ else 'achat après clôture basse',*S_,g['2011':].mean()*25200))
    D=pd.DataFrame(R_,columns=['t','règle','av2011','2011-18','2019-26','pt/an']); ok_=D[(D['2011-18']>.3)&(D['2019-26']>.3)]; print(len(D),'essais'); print(ok_.round(2).to_string(index=False)); print('QQQ et SPY pour repère'); print(D[D.t.isin(['QQQ','SPY','IWM','TLT','GLD'])].round(2).to_string(index=False))
