import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *
sys.stdout=_o
b=cash.reindex(I).fillna(0); Zr=Z0.fillna(0)
for k in (1,1.25,1.5): z=Zr*k+(1-k)*b-max(k-1,0)*.01/252; q=m(z['2011':]); print(f"x{k} : {q[0]:+.1%} perte {q[2]:.1%} 2007-10 {m(z['2007':'2010'])[2]:.1%} pire jour {100*z['2011':].min():.1f} pire mois {100*z['2011':].rolling(21).sum().min():.1f}")
