"""Perte d'avantage (2 janv. 2027). Règles écrites avant : couper une stratégie quand son gain sur 1, 2 ou 3 ans est négatif (ou quand sa perte dépasse le seuil 1 sur 20), la remettre quand il redevient positif (signal fictif suivi en continu). Limites d'alerte : histoires rejouées par blocs de 21 séances."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import marge_fut as MF_
from moments import *
sys.stdout=_o
d=MF_.df_; q=lambda s:s.reindex(I).fillna(0)
P={'Dual Momentum':q(d.base)-cash.reindex(I).fillna(0),'Zone de bruit':q(d.zone),'Achat du soir':q(d.soir),'Protection krach':q(d.vixy),'Trésor 2 ans':g2,'Fin de mois':f30+CA(.6)+AU(.6),'Fonds de pension':reeq(.5)}
rng=np.random.default_rng(4)
def rejeu(v,n,N=3000,L=21):
    k=n//L+1; j=(rng.integers(0,len(v)-L,(N,k))[:,:,None]+np.arange(L)).reshape(N,-1)[:,:n]; x=v[j]; e=np.cumprod(1+x,1); return e[:,-1]-1,(e/np.maximum(np.maximum.accumulate(e,1),1)-1).min(1)
T={**P,'ROBOT ENTIER':N}
print('limites (gain simulé, puis gain divisé par 2)')
for n,g in T.items():
    s=g['2011':]; v=s.to_numpy(); S=sh(s); h=v-(v!=0)*v[v!=0].mean()/2; a=rejeu(v,252); b=rejeu(h,252); c=rejeu(h,252*3); z=rejeu(v-(v!=0)*v[v!=0].mean(),252)
    r12=(1+s).rolling(252).apply(np.prod,raw=True)-1
    print(f"{n:18s} Sharpe {S:.2f}, années pour t=2 : {(2/S)**2:.1f} | 1 an : 1 fois sur 20 sous {100*np.percentile(a[0],5):+.0f} % | demi-gain {100*np.percentile(b[0],5):+.0f} % | perte 1 sur 20 en 1 an {100*np.percentile(a[1],5):.0f} %, demi-gain sur 3 ans {100*np.percentile(c[1],5):.0f} % | 12 mois négatifs {100*(r12.dropna()<0).mean():.0f} % du temps, pire {100*r12.min():+.0f} % | si avantage nul, sous la limite en 1 an : {100*(z[0]<np.percentile(a[0],5)).mean():.0f} %",flush=True)
print('couper puis remettre'); b0=N['2011':]; print(f"référence {ca_(b0):+.1%} perte {dd(b0):.1%}")
for nom,f in (('gain 1 an < 0',lambda g:g.rolling(252).sum()>=0),('gain 2 ans < 0',lambda g:g.rolling(504).sum()>=0),('gain 3 ans < 0',lambda g:g.rolling(756).sum()>=0)):
    y=N.copy(); det=[]
    for n,g in P.items():
        if n=='Protection krach': continue
        on=f(g).where(g.rolling(252).sum().notna(),True).shift(1).fillna(True).astype(bool); on=on|(g.ne(0).cumsum()<504); m_=-(g*(~on)).reindex(J).fillna(0); y=y+m_; z=(N+m_)['2011':]; det.append(f"{n} coupé {100*(~on['2011':]).mean():.0f} % -> {100*(ca_(z)-ca_(b0)):+.1f} pt, perte {100*dd(z):.1f}")
    y=y['2011':]; print(f"{nom}: toutes {ca_(y):+.1%} perte {dd(y):.1%} | "+' ; '.join(det),flush=True)
