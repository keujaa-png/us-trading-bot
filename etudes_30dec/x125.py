import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from moments import *
sys.stdout=_o
D=pd.read_pickle('N.pkl'); y=D['demi'].reindex(J); sp_=R.SPY.reindex(J).fillna(0)
lev=lambda x,k:k*(x-ca)+ca-max(k-1,0)*.005/252
for a,e in (('2017','2026'),('2012','2026'),('2011','2026')):
    print(a,e,J[J>=a][0].date(),J[-1].date())
    for n,x in (('x1',lev(N,1)),('x1,25',lev(N,1.25)),('x1,5',lev(N,1.5)),('x1,25 futures /2',lev(y,1.25)),('S&P',sp_)):
        s=x[a:e]; print(f"  {n:18s} {ca_(s):+.1%}/an perte {dd(s):.1%} 100k -> {1e5*(1+s).prod():,.0f} pire année {((1+s).groupby(s.index.year).prod()-1).min():+.1%} pire jour {s.min():.1%} pire mois {((1+s).groupby(s.index.to_period('M')).prod()-1).min():.1%}")
x=lev(N,1.25); print('2007-10 perte',dd(x['2007':'2010'])); h=rej(x); print('rejouées',h)
t=pd.DataFrame({k:(1+v['2017':]).groupby(v['2017':].index.year).prod()-1 for k,v in (('x1',lev(N,1)),('x1.25',x),('S&P',sp_))}); print((100*t).round(0).T.to_string())
