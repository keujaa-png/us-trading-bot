import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from shortvix import *
sys.stdout=_o
b=cash.reindex(I).fillna(0); Zr=Z0.fillna(0)
def niv(but):
    lo,hi=.3,2.
    for _ in range(40): k=(lo+hi)/2; lo,hi=(lo,k) if m((Zr*k+(1-k)*b)['2011':])[2]<but else (k,hi)
    return lo,m((Zr*lo+(1-lo)*b)['2011':])
for t in (.05,.10):
    z=add(BB+fixe(y,SG['VIX < VIX 3 mois'],t,1),fut)['2011':]; q=m(z); k,r_=niv(q[2]); print(f"short VIX {t:.0%} : {q[0]:+.1%} perte {q[2]:.1%} | robot simplement grossi x{k:.2f}, même perte : {r_[0]:+.1%} | 2016 {100*((1+z['2016']).prod()-1):+.1f} % contre {100*((1+Zr['2016']).prod()-1):+.1f} %")
