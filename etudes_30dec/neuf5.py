"""Vérifications après neuf4.py (donc plus suspectes) : la fin de mois sur les obligations indexées (TIP) et hypothécaires est-elle nouvelle, ou seulement plus du même pari ? Et le panier des 5 rééquilibrages ?"""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf,neuf2; from neuf4 import *; from neuf2 import li,PER
sys.stdout=_o
import numpy.linalg as la
neuf2.BB,neuf2.B1=BB,B1
def bil(n,g):
    z=add(BB+g,fut)['2011':]; q=m(z); lo,hi=.3,1.5
    for _ in range(35):
        k=(lo+hi)/2; lo,hi=(lo,k) if m(z*k)[2]<B1[0][2] else (k,hi)
    dd=(1+z).cumprod(); dd=dd/dd.cummax()-1; h=[100*(m(z[a:b])[0]-B1[i][0]) for i,(a,b) in enumerate(P)]; print(f"   {n:52s} {q[0]:+.1%} ({h[0]:+.1f} ; {h[1]:+.1f} {h[2]:+.1f}) perte {q[2]:.1%} S {q[1]:.2f} | à perte égale {m(z*lo)[0]:+.1%} | 2007-10 {m(add(BB+g,fut)['2007':'2010'])[2]:.1%}",flush=True)
def alpha(n,y,x_,a='2011',b='2026'):
    y,x_=y[a:b],x_[a:b]; X=np.c_[np.ones(len(y)),x_.to_numpy()]; c=la.lstsq(X,y.to_numpy(),rcond=None)[0]; e=y.to_numpy()-X@c; se=(e.var()*la.inv(X.T@X)[0,0])**.5; print(f"   {n:52s} {a}-{b} : corrélation {y.corr(x_):+.2f}, reste {c[0]*25200:+.1f} pt/an t {c[0]/se:+.1f} (en tout {y.mean()*25200:+.1f})")
fdm=(reste.shift(-1)<=5).astype(float); dbt=(rang.shift(-1)<=5).astype(float); moisact=f30+CA(.6)+AU(.6); usm=fm('TLT',.3)
T=lambda t,f=1,ls_=False,c=.05,cap=2:pf(rk[t]-cash,fdm-(dbt if ls_ else 0),f,cap=cap,roul=0.,cible=c)
bil('référence avec Canada',0*BB)
for t in ('TIP','MBB','LQD','MUB'):
    li('fin de mois '+t,T(t)); alpha(t+' contre la poche fin de mois actuelle',T(t),moisact); alpha(t+' avant 2019',T(t),moisact,'2011','2018'); alpha(t+' depuis 2019',T(t),moisact,'2019','2026')
ief=(R.IEF.fillna(R.SHY)-cash)
for t,b in (('TIP',.75),('MBB',.55),('LQD',.9)): y=rk[t]-cash-b*ief; g=pf(y,fdm,1,cap=2,roul=0.,pret=.01,cout=2*F1); li(f'{t} couvert par le Trésor, fin de mois',g)
ZN_=lambda f=1,ls_=True,c=.05:pf(ief*1.25,fdm-(dbt if ls_ else 0),f,cible=c); li('ZN fin de mois et début',ZN_()); li('ZN fin de mois seulement',ZN_(1,False)); alpha('ZN contre la poche actuelle',ZN_(),moisact)
bil('+ TIP 5 %',T('TIP')); bil('+ TIP plafonné à 50 % du capital',T('TIP',cap=.5)); bil('+ ZN fin de mois et début 5 %',ZN_()); bil('+ ZN fin de mois et début 2,5 %',ZN_(1,True,.025)); bil('+ ZN fin de mois seulement 5 %',ZN_(1,False))
for k in (.25,.5,1.): bil(f'poche fin de mois actuelle x{1+k}',k*moisact)
bil('Trésor US fin de mois 30 % -> 45 %',.5*f30)
ief2=R.IEF.fillna(R.SHY)
def re_(a,b,f=1,k=.5): w=reeq_l(a,b)*k; return (w*(a.fillna(0)-b.fillna(0))-w.diff().abs().fillna(0)*2*F1*f).where(a.notna()&b.notna(),0).fillna(0)
A={'EFA':(R.SPY,rk.EFA),'EEM':(R.SPY,rk.EEM),'LQD':(rk.LQD,ief2*1.1),'or':(R.SPY,R.GLD),'VNQ':(r.VNQ,ief2)}; G={k:re_(*v) for k,v in A.items()}; us=reeq(.5)
for k,g in G.items(): li('rééquilibrage '+k,g); alpha(k+' contre US et Canada',g,us+CA_['g'])
pa=.2*sum(G.values()); alpha('panier des 5 contre US et Canada',pa,us+CA_['g']); bil('+ panier des 5',pa); bil('+ EFA, EEM et or à 0,17',.34*(G['EFA']+G['EEM']+G['or'])); bil('+ immobilier à 0,25',.5*G['VNQ'])
pd.to_pickle({'moisact':moisact,'ZN':ZN_()},'/tmp/etudes2/neuf5.pkl')
