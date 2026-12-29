import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from booster3 import *
sys.stdout=_o
bt=yf.download("BTC-USD",start="2014-09-17",auto_adjust=True,progress=False,multi_level_index=False).Close; bj=bt.reindex(I,method='ffill'); r=bj.pct_change().fillna(0); ok=(bt>bt.rolling(200).mean()).reindex(I,method='ffill').fillna(False).astype(float)
def crypto(p,sig): q=(sig*p).reindex(i).fillna(0); return lambda base_y,rb: base_y+q.shift(1).fillna(0)*(r.reindex(i).fillna(0)-rb.reindex(i).fillna(0))-q.diff().abs().fillna(0)*.0025
for p in (.05,.10):
    x=crypto(p,ok)(ref,bon[0]); print(f'Bitcoin {p:.0%} si au-dessus de sa moyenne 200 j',f(x['2011':]),'| depuis 2015-07',f(x['2015-07':]),'contre',f(ref['2015-07':]),'| 2015-20',f(x['2015-07':'2020']),'contre',f(ref['2015-07':'2020']),'| 2021-26',f(x['2021':]),'contre',f(ref['2021':]))
y=ref['2011':]; mo=(1+y).groupby(y.index.to_period('M')).prod()-1; print('en ligne : mois perdants',f"{(mo<0).mean():.0%}",'pire mois',mo.idxmin(),f"{mo.min():+.1%}",'pire jour',y.idxmin().date(),f"{y.min():+.1%}",'années > S&P',int((Yr(y)>Yr(R.SPY[i]['2011':])).sum()))
rng=np.random.default_rng(1); a=y.to_numpy(); s_=rng.integers(0,len(a)-63,(4000,21))
for t_,dec in (('tel quel',0),('moitié',a.mean()/2)): u=np.stack([a[s_+j]-dec for j in range(63)],2).reshape(4000,-1)[:,:1260]; c=np.cumprod(1+u,1); w=(c/np.maximum.accumulate(np.maximum(c,1),1)-1).min(1); print(t_,f"médiane {np.median(c[:,-1]**.2-1):+.0%} perte>20 % {(w<-.2).mean():.0%} >30 % {(w<-.3).mean():.0%}")
