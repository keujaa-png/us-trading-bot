"""Troisième tour : adjudications (voisins, 2002-2010, placebo par dates décalées) ; histoires rejouées pour gaz et adjudications."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures2 import *
sys.stdout=_o
ad=pd.read_csv('/tmp/fut/adjud.csv'); ad=ad[ad.security_type.isin(['Note','Bond'])&(ad.inflation_index_security!='Yes')]
T10=["10-Year","9-Year 11-Month","9-Year 10-Month"]; T30=["30-Year","29-Year 11-Month","29-Year 10-Month"]; dts=sorted({pd.Timestamp(x) for x in ad[ad.security_term.isin(T10+T30)].auction_date})
def adj(t,lev,av,ap,f=1,dec=0,q=(-1,1)):
    s=np.zeros(len(I))
    for d in dts:
        if I[0]<d<=I[-1]:
            a=I.searchsorted(d)+dec
            if 0<=a<len(I): s[max(0,a-av):a]+=q[0]; s[a:a+ap]+=q[1]
    return poc(pd.Series(np.clip(s,-1,1)*lev,I),t,F1*f).fillna(0)
if __name__=="__main__":
    for av,ap in ((2,2),(3,3),(4,4),(5,5),(6,6),(7,7),(3,5),(5,3)):
        g=adj('TLT',.5,av,ap); print(f"avant {av} après {ap}",end=' : '); print('S 2002-10 %+.2f | 2011-18 %+.2f | 2019-26 %+.2f'%tuple(sh(g[a:b]) for a,b in (('2002-09','2010'),('2011','2018'),('2019','2026'))), f"robot {100*(m(add(g)['2011':])[0]-A0[0][0]):+.1f} perte {m(add(g)['2011':])[2]:.1%}",flush=True)
    for q,n in (((-1,0),'vendre avant seulement'),((0,1),'acheter après seulement')): g=adj('TLT',.5,5,5,1,0,q); print(n,'S %+.2f | %+.2f | %+.2f'%tuple(sh(g[a:b]) for a,b in (('2002-09','2010'),('2011','2018'),('2019','2026'))))
    for n in (3,5): pl=[sh(adj('TLT',.5,n,n,1,k)['2011':]) for k in range(-10,11)]; print(f'placebo dates décalées de -10 à +10 j, fenêtre {n} :',' '.join(f'{x:+.2f}' for x in pl))
    g=adj('TLT',.5,5,5); print('par an',{int(k):round(100*v,1) for k,v in g['2003':].groupby(g['2003':].index.year).sum().items()})
