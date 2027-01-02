import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures7 import *
sys.stdout=_o
d=yf.download(['TMF','TMV'],start='2007-01-01',auto_adjust=True,progress=False)['Close'].reindex(I).pct_change(fill_method=None); tl=R.TLT; H_=d.TMF.fillna(3*tl-2*cash-.01/252)
wl=(jours(I,5,0).shift(-1).fillna(0)>0)*.5/3; g=(wl.shift(1).fillna(0)*(H_-cash)-wl.diff().abs().fillna(0)*5e-4).fillna(0); mg=wl*.75
AL=J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1]+mg.reindex(bon[1].index).fillna(0))); g2=roc((189,252)).fillna(0); IB=add(g2+fm('TLT',.3),(bon[0],bon[1]*0)); SP=R.SPY.reindex(REF.index).fillna(0)
pd.to_pickle(dict(REF=REF,AL=AL,IB=IB,SP=SP,g2=g2,fm30=fm('TLT',.3),tmf=g,mg=mg),'/tmp/etudes2/versions.pkl')
T=pd.DataFrame({'actuel':REF,'alpaca':AL,'ibkr':IB,'sp':SP})['2012':]; an=(1+T).groupby(T.index.year).prod()-1; print((100*an).round(1).to_string()); 
for k in T: e=(1+T[k]).cumprod(); n=len(T)/252; print(k,f"{m(T[k])[0]:+.1%}/an perte {(e/e.cummax()-1).min():.1%} 100k -> {e.iloc[-1]/10:.2f} M$ total {e.iloc[-1]-1:+.0%} années négatives {(an[k]<0).sum()} Sharpe {m(T[k])[1]:.2f}")
