import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from deuxans import *
sys.stdout=_o
g3=roc((189,252)); g2=roc((189,252),2.); x=(1+ex).cumprod(); sg=mens(sum(np.sign(x/x.shift(n)-1) for n in (189,252))/2)
def lg(n,y): q=m(y['2011':]); a=m(REF['2011':]); pr=[100*(m(y[p:k])[0]-m(REF[p:k])[0]) for p,k in (('2011','2018'),('2019','2026'))]; w=y.drop(y['2022':'2022'].index)['2011':]; w0=REF.drop(REF['2022':'2022'].index)['2011':]; print(f"{n:62s} {q[0]:+.1%} ({100*(q[0]-a[0]):+.1f} ; {pr[0]:+.1f} {pr[1]:+.1f}) perte {q[2]:.1%} S {q[1]:.2f} | 2007-10 perte {m(y['2007':'2010'])[2]:.1%} | 5 pires {pires(y['2011':]).mean():.1%} | sans 2022 {100*(m(w)[0]-m(w0)[0]):+.1f}")
lg('en ligne',REF); lg('+ Trésor 2 ans 3x (futures)',add(g3))
# version Alpaca : même signal, avec l'ETF IEF (obligations 7-10 ans), marge 50 %, crédit, vente à découvert sans intérêts
for t_ in (.25,.5,.75):
    s=sg*t_; q=s.shift(1).fillna(0); g=q.clip(lower=0)*(R.IEF-cash-CR)+q.clip(upper=0)*(R.IEF+.003/252)-s.diff().abs().fillna(0)*5e-4; lg(f'Alpaca : même signal avec IEF, {t_:.0%} du compte',J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1]+.5*s.abs().reindex(bon[1].index).fillna(0))))
fut=(bon[0],bon[1]*0); lg('IBKR : zone et soir en futures',J2(b=fut)); y=J2(b=(fut[0]+g3.reindex(bon[0].index).fillna(0),fut[1])); lg('IBKR : zone et soir en futures + Trésor 2 ans 3x',y); lg('IBKR : idem, Trésor 2 ans 2x',J2(b=(fut[0]+g2.reindex(bon[0].index).fillna(0),fut[1])))
k=egaliser(y,.0-m(REF['2011':])[2]*-1); print('IBKR complet à perte max égale',round(k,2),f"{m(echelle(y,k)['2011':])[0]:+.1%}")
