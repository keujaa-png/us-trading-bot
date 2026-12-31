"""Dernière vérification : 25 % de S&P pendant 20 jours après la fin d'une alerte VIX, + VIXY seulement si le S&P est sous sa moyenne 50 j. Durées, tailles et seuils voisins, crise 2007-10, histoires rejouées."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from scie2 import *
import scie2 as S2
from egal import pires
sys.stdout=_o
def T(n=20,t=.25,k=50,titre='SPY',f=5e-4): return panique(n,t,True,f=f,titre=titre),VX.where(S<ma(S,k),0)
D3={}
def aj(nom,**kw): (p,v),(p2,_)=T(**kw),T(f=1e-3,**kw); D3[nom]=V2(p,p2,vixy=v)
aj('CANDIDAT 20 j, 25 %')
for n in (10,15,30,40): aj(f'{n} jours',n=n)
for t in (.15,.35,.5): aj(f'taille {t:.0%}',t=t)
for k in (30,75,100): aj(f'VIXY sous moyenne {k} j',k=k)
aj('QQQ au lieu du S&P',titre='QQQ')
for n,(x,x2_) in D3.items(): lig(n,x,x2_)
c=D3['CANDIDAT 20 j, 25 %'][0]; v5=D2['VIXY seulement sous la moyenne 50 j'][0]
for n,x in (('en ligne',ref),('VIXY sous moyenne 50 j',v5),('candidat',c)): e_=(1+x['2007':'2010']).cumprod(); print(f"{n:24s} 2007-10 {m(x['2007':'2010'])[0]:+.1%}/an perte {m(x['2007':'2010'])[2]:.0%}",'| 5 pires 2011-26',f"{pires(x['2011':]).mean():.1%}",{int(a):f"{b:+.0%}" for a,b in Yr(x['2007':]).items()})
rng=np.random.default_rng(5); A2=np.column_stack([x['2011':].to_numpy() for x in (ref,v5,c)]); o=[]
for _ in range(2000): s=rng.integers(0,len(A2)-63,len(A2)//63); q=np.cumprod(1+A2[(s[:,None]+np.arange(63)).ravel()],0); o.append((q/np.maximum(np.maximum.accumulate(q,0),1)-1).min(0))
print('rejoué, perte médiane (en ligne, VIXY 50 j, candidat)',np.median(o,0).round(3),'1 fois sur 20',np.quantile(o,.05,0).round(3))
