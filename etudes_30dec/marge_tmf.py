import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures7 import *
sys.stdout=_o
d=yf.download(['TMF'],start='2007-01-01',auto_adjust=True,progress=False)['Close'].reindex(I); d=(d['TMF'] if hasattr(d,'columns') else d).pct_change(fill_method=None); tl=R.TLT; H_=d.fillna(3*tl-2*cash-.01/252)
def v(taille,marge,a=5):
    wl=(jours(I,a,0).shift(-1).fillna(0)>0)*taille/3; g=(wl.shift(1).fillna(0)*(H_-cash)-wl.diff().abs().fillna(0)*5e-4).fillna(0); mg=wl*marge
    return J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1]+mg.reindex(bon[1].index).fillna(0)))
for t,mg in ((0,1),(.5,.75),(.5,1.),(.3,1.),(.75,1.)):
    x=v(t,mg); q=[m(x[i:k]) for i,k in (('2011','2026'),('2011','2018'),('2019','2026'),('2012','2026'),('2007','2010'))]; an=(1+x['2012':]).groupby(x['2012':].index.year).prod()-1
    print(f"taille {t:.0%} marge {mg:.0%} : {q[0][0]:+.1%} ({100*(q[0][0]-A0[0][0]):+.1f} ; {100*(q[1][0]-A0[1][0]):+.1f} {100*(q[2][0]-A0[2][0]):+.1f}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} | 2007-10 {q[4][0]:+.1%} {q[4][2]:.1%} | 2012-26 {q[3][0]:+.1%} perte {q[3][2]:.1%} 100k -> {(1+x['2012':]).prod()/10:.2f} M$ pire année {an.min():+.1%} ({an.idxmin()}) 2026 {100*an[2026]:+.1f}",flush=True)
x=v(.5,1.); pd.to_pickle(x,'/tmp/etudes2/AL.pkl')
