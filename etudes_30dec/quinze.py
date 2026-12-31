import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from egal2 import *
sys.stdout=_o
a='2012-01-01'; X={'Robot en ligne':ref[a:],'Robot IBKR (futures)':f_[a:],'S&P 500':R.SPY.reindex(i)[a:]}
for n,x in X.items(): q=m(x); e_=(1+x).cumprod(); mo=(1+x).groupby(x.index.to_period('M')).prod()-1; print(n,x.index[0].date(),x.index[-1].date(),f"{q[0]:+.1%}/an x{e_.iloc[-1]:.1f} 100k -> {1e5*e_.iloc[-1]:,.0f} perte {q[2]:.1%} S {q[1]:.2f} mois perdants {(mo<0).mean():.0%} pire mois {mo.min():+.1%}")
T=pd.DataFrame({n:Yr(x) for n,x in X.items()}); print(T.map(lambda v:f"{v*100:+.1f}").to_string()); print('années devant',int((T.iloc[:,0]>T['S&P 500']).sum()),'futures',int((T.iloc[:,1]>T['S&P 500']).sum()),'/',len(T))
E_=pd.DataFrame({n:(1+x).cumprod() for n,x in X.items()}); y=E_.groupby(E_.index.to_period('Q')).last(); print([f"{p.year}-T{p.quarter}" for p in y.index]); [print(n,[round(100*v) for v in y[n]]) for n in y]
