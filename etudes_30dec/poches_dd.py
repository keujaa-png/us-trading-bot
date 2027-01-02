import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import marge_fut as MF_
from moments import *
sys.stdout=_o
d=MF_.df_; print('colonnes',list(d.columns)[:20])
ca0=cash.reindex(I).fillna(0); q=lambda s:s.reindex(I).fillna(0)
P={'Trésor 2 ans (3x)':g2,'Fin de mois US (30 %)':f30,'Fin de mois Canada+Australie':CA(.6)+AU(.6),'Fin de mois, les trois':f30+CA(.6)+AU(.6),'Fonds de pension':reeq(.5),'Dual Momentum + tendance + réserve (base)':q(bon[0])}
for c in d.columns:
    if d[c].abs().max()<.5 and d[c].std()>0: P['moteur:'+c]=q(d[c])
for n,g in P.items():
    s=g['2011':]; e=(1+s).cumprod(); D=(e/e.cummax()-1); print(f"{n:45s} {100*((1+s).prod()**(252/len(s))-1):+.1f} %/an perte {100*D.min():.1f} % le {D.idxmin().date()} | vol {100*s.std()*252**.5:.1f} % Sharpe {s.mean()/s.std()*252**.5:.2f} | gain/perte {100*((1+s).prod()**(252/len(s))-1)/abs(100*D.min()):.2f}")
