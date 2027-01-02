"""Que faut-il pour 100 % par an ? La version IBKR complète, multipliée par k (financement au taux court + 0,5 % sur ce qui dépasse, futures comprises)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science4 import *
sys.stdout=_o
if __name__=="__main__":
    g=reeq(.5)+CA(.6)+AU(.6); N=add(base_ib+g,fut); y=add(moitie(g2)+moitie(f30)+moitie(g),fut); ca=cash.reindex(N.index).fillna(0); pd.to_pickle(dict(N=N,demi=y),'/tmp/etudes2/N.pkl')
    for k in (1,1.25,1.5,1.75,2,2.25):
        o=[]
        for x in (N,y): z=k*(x-ca)+ca-(k-1)*.005/252; o.append(z)
        h=rej(o[0]); hh=rej(o[1]); a,b=o; an=(1+a['2012':]).groupby(a['2012':].index.year).prod()-1
        print(f"x{k:<5} simulé {m(a['2011':])[0]:+.0%} perte {m(a['2011':])[2]:.0%} 2007-10 {m(a['2007':'2010'])[2]:.0%} rejouées {h[0]:.0%} / {h[1]:.0%} pire jour {a['2011':].min():.0%} pire année {an.min():+.0%} | gains futures /2 : {m(b['2011':])[0]:+.0%} perte {m(b['2011':])[2]:.0%} rejouées {hh[0]:.0%} / {hh[1]:.0%}",flush=True)
    s=N['2011':]; v=s.std()*252**.5; print('agitation annuelle %.1f %%'%(100*v),'Sharpe %.2f'%(m(s)[1]))
