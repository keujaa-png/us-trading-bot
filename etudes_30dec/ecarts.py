"""U. Écarts de taux à 10 ans entre pays : Sharpe 2,9, presque trop beau. Soupçon : les taux officiels ne sont pas relevés à la même heure (Sydney et Tokyo ferment avant New York). Un mouvement US de l'après-midi n'apparaît que le lendemain en Australie : l'écart « revient » tout seul, sans rien à gagner en vrai.
Contrôles, écrits avant : (1) un puis deux jours de retard ; (2) par paire, même fuseau (US-Canada, Allemagne-Royaume-Uni) contre fuseaux différents ; (3) prix réels d'ETF cotés ensemble à New York ou à Toronto."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf6 import *; from neuf2 import li
import yfinance as yf
sys.stdout=_o
pays_=list(L10)
def paire(a,b,lag=1,f=1): e=(Y10[a]-Y10[b]); q=(e-e.rolling(60).mean())/e.rolling(60).std(); return pf(L10[a]-L10[b],np.sign(q).where(q.abs()>1.5,0),f,cout=2*F1,lag=lag)
PR=[(a,b) for i,a in enumerate(pays_) for b in pays_[i+1:]]
for lag in (1,2,3,5): g=panier([paire(a,b,lag) for a,b in PR]); li(f'15 paires, retard {lag-1} jour(s) de plus',g)
print('par paire, Sharpe 2011-26 : sans retard, puis un jour de retard')
for a,b in PR: print(f"   {a}-{b}: {sh(paire(a,b)['2011':]):+.2f} {sh(paire(a,b,2)['2011':]):+.2f}",end='')
print(); am=[(a,b) for a,b in PR if {a,b}<= {'US','CA'} or {a,b}<={'DE','GB'}]
for lag in (1,2): li(f'même fuseau {am}, retard {lag-1}',panier([paire(a,b,lag) for a,b in am]))
juge1('même fuseau',panier([paire(a,b) for a,b in am]),panier([paire(a,b,1,2) for a,b in am])); juge1('15 paires, un jour de retard',panier([paire(a,b,2) for a,b in PR]),panier([paire(a,b,2,2) for a,b in PR]))
c=pd.read_pickle('/tmp/fut/canada.pkl')['XBB.TO'].reindex(I).ffill(limit=3).pct_change(fill_method=None); e=(Y10['US']-Y10['CA']); q=(e-e.rolling(60).mean())/e.rolling(60).std(); y=R.IEF-1.05*c; li('US-Canada, vrais ETF (IEF contre XBB)',pf(y,np.sign(q).where(q.abs()>1.5,0),1,cout=2*F1))
