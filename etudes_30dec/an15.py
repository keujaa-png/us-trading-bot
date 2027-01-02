import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from moments import *
sys.stdout=_o
sp_=R.SPY.reindex(J).fillna(0); a,b=N['2012':],sp_['2012':]
for y,s in a.groupby(a.index.year): t=b[str(y)]; print(y,f"{100*((1+s).prod()-1):+.1f} perte {100*dd(s):.1f} | S&P {100*((1+t).prod()-1):+.1f}")
for n,s in (('robot',a),('S&P',b)): print(n,f"{100*ca_(s):+.1f}/an perte {100*dd(s):.1f} x{(1+s).prod():.1f}",s.index[0].date(),s.index[-1].date())
