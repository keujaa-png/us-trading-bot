"""Combinaisons annoncées et voisins. Base commune : la moitié du levier vendue le jour même quand l'alerte VIX est confirmée (S&P sous sa moyenne 50 j), soit le même signal que l'achat de VIXY."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from pertes2 import *
sys.stdout=_o
P50=Bj('j2',.5*panq.astype(float)); fut=lambda b:(b[0],b[1]*0)
demi=pd.Series(np.where(panq,.5,0),I); L85=Bj('k85',1-(1-demi)*.85); L75=Bj('k75',1-(1-demi)*.75)
print(f"EN LIGNE {f(REF['2011':])}, 5 pires {pires(REF['2011':]).mean():.1%}")
print('-- voisins de « moitié du levier coupée »')
for c in (.25,.75): lig(f'coupe {c:.0%}',J2(b=Bj(f'v{c}',c*panq.astype(float))))
for k in (30,75,200): lig(f'S&P sous moyenne {k} j, moitié',J2(b=Bj(f'w{k}',.5*(al&(S<ma(S,k))).astype(float))))
lig('alerte VIX seule, moitié',J2(b=Bj('w0',.5*al.astype(float)))); lig('S&P sous moyenne 50 j seul, moitié',J2(b=Bj('w1',.5*(S<m50).astype(float))))
print('-- combinaisons')
CO={'A. moitié du levier coupée':dict(b=P50),'B. A + soir plafonné à 2x au total':dict(b=P50,sexpo=se((2-.4-.8*lev*(1-demi)).clip(0,1))),'C. A + soir à 0,75x':dict(b=P50,sexpo=.75),'D. A + soir à moitié':dict(b=P50,sexpo=.5),
 'E. A + levier x0,85':dict(b=L85),'F. A + levier x0,75':dict(b=L75),'G. A + levier x0,85 + soir 0,75x':dict(b=L85,sexpo=.75),'H. A + levier x0,75 + soir 0,75x':dict(b=L75,sexpo=.75),'I. A + levier x0,75 + soir 0,5x':dict(b=L75,sexpo=.5)}
X={}
for n,k in CO.items(): X[n]=J2(**k); lig(n,X[n])
print('-- les mêmes, zone et soir en futures (IBKR)'); X['futures, en ligne']=J2(b=fut(bon)); lig('futures, en ligne',X['futures, en ligne'])
for n,k in CO.items(): X['fut '+n]=J2(**{**k,'b':fut(k['b'])}); lig('futures '+n,X['fut '+n])
rng=np.random.default_rng(7); T_=['EN LIGNE']+list(X); A2=np.column_stack([REF['2011':].to_numpy()]+[X[n]['2011':].to_numpy() for n in X]); o=[]
for _ in range(1500): s=rng.integers(0,len(A2)-63,len(A2)//63); q=np.cumprod(1+A2[(s[:,None]+np.arange(63)).ravel()],0); o.append((q/np.maximum(np.maximum.accumulate(q,0),1)-1).min(0))
o=np.array(o); print('-- histoires rejouées : perte médiane / 1 fois sur 20')
for n,a,b in zip(T_,np.median(o,0),np.quantile(o,.05,0)): print(f"   {n:46s} {a:.1%} / {b:.1%}")
