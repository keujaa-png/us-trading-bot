import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *
sys.stdout=_o
b=cash.reindex(I).fillna(0)
for k in (1,.9,.8,.7,.5): z=(Z0*k+(1-k)*b)['2011':]; q=m(z); print(f"robot à {k:.0%} du capital, le reste en cash : {q[0]:+.1%} perte {q[2]:.1%} S {q[1]:.2f} 2007-10 {m((Z0*k+(1-k)*b)['2007':'2010'])[2]:.1%}")
