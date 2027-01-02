"""Momentum du Trésor américain à 2 ans (Quantpedia, mars 2026), en futures. Mise à l'épreuve : durées voisines, tailles, moyennes, 2000-2010, frais, vrai contrat ZT, hasard, perte propre, années."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from enligne import *
sys.stdout=_o
ex=R.SHY.fillna(0)-cash                       # rendement d'un contrat : obligation 2 ans moins le taux court
def roc(ns,t=3.,fr=1e-4,ret=0):
    x=(1+ex).cumprod(); s=mens(sum(np.sign(x/x.shift(n)-1) for n in ns)/len(ns)*t).shift(ret).fillna(0); q=s.shift(1).fillna(0); return q*ex-s.diff().abs().fillna(0)*fr-q.abs()*.0002/252*4      # 0,01 % par ordre, 4 roulements par an
def sma(n,t=3.): x=(1+ex).cumprod(); s=mens(np.sign(x-x.rolling(n).mean())*t); q=s.shift(1).fillna(0); return q*ex-s.diff().abs().fillna(0)*1e-4
def add(g): return J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1]))
def u(n,g):
    s=g['2011':]; h=g['2000':'2010']; e_=(1+s).cumprod(); x=add(g); q=m(x['2011':]); a=m(REF['2011':]); pr=[100*(m(x[p:k])[0]-m(REF[p:k])[0]) for p,k in (('2007','2010'),('2011','2018'),('2019','2026'))]
    print(f"{n:46s} seule S {s.mean()/s.std()*252**.5:.2f} perte {(e_/e_.cummax()-1).min():.0%} | 2000-10 S {h.mean()/h.std()*252**.5:.2f} | robot {q[0]:+.1%} ({100*(q[0]-a[0]):+.1f} ; 2007-10 {pr[0]:+.1f}, {pr[1]:+.1f} {pr[2]:+.1f}) perte {q[2]:.1%} S {q[1]:.2f}",flush=True)
if __name__=="__main__":
    base_=roc((189,252)); u('9 et 12 mois, 3x (retenue)',base_)
    for k in ((21,),(63,),(126,),(189,),(252,),(504,)): u(f'{k[0]//21} mois, 3x',roc(k))
    for n in (252,504): u(f'moyenne {n//21} mois, 3x',sma(n))
    for t_ in (1,2,5): u(f'9 et 12 mois, {t_}x',roc((189,252),t_))
    u('frais x5',roc((189,252),fr=5e-4)); u('signal en retard de 5 jours',roc((189,252),ret=5)); u('achat seulement (jamais vendeur)',roc((189,252)).where(mens(sum(np.sign((1+ex).cumprod()/(1+ex).cumprod().shift(n)-1) for n in (189,252))).shift(1)>0,0)); u('toujours acheteur 3x',3*ex)
    x=(1+ex).cumprod(); sg=mens(sum(np.sign(x/x.shift(n)-1) for n in (189,252))/2); print('position :',{int(k):f"{v:+.1f}" for k,v in sg['2007':].groupby(sg['2007':].index.year).mean().items()}); print('gain de la poche, points :',{int(k):round(100*v,1) for k,v in base_['2000':].groupby(base_['2000':].index.year).sum().items()})
    zt=yf.download("ZT=F",start="2001-01-01",progress=False,auto_adjust=False,multi_level_index=False)["Close"].reindex(I).ffill().pct_change(); mo=lambda s:(1+s).groupby(s.index.to_period('M')).prod()-1; a=pd.DataFrame({'ex':mo(ex['2005':]),'zt':mo(zt['2005':].fillna(0))}); print('contrat réel ZT contre calcul, corrélation mensuelle',round(a.corr().iloc[0,1],2),'jours ZT lus',int(zt.notna().sum()))
    q=sg.shift(1).fillna(0)*3; gz=(q*zt.fillna(0).clip(-.01,.01)); u('mêmes signaux, prix du contrat ZT (brut)',gz)
    rng=np.random.default_rng(4); mm_=sg.groupby(I.to_period('M')).last(); g=[]; v=m(add(base_)['2011':])[0]
    for _ in range(300):
        s2=pd.Series(np.roll(mm_.to_numpy(),int(rng.integers(6,len(mm_)-6))),mm_.index); q=pd.Series(s2.reindex(I.to_period('M')).to_numpy(),I).shift(1).fillna(0)*3; y_=(q*ex)['2011':]; g.append(y_.mean()/y_.std()*252**.5)
    b=base_['2011':]; print(f"hasard : Sharpe vrai {b.mean()/b.std()*252**.5:.2f}, signaux décalés {np.mean(g):.2f}, fait au moins aussi bien {np.mean(np.array(g)>=b.mean()/b.std()*252**.5):.0%} du temps")
    y_=add(base_)['2011':]; A2=np.column_stack([REF['2011':].to_numpy(),y_.to_numpy()]); o=[]
    for _ in range(2000): s=rng.integers(0,len(A2)-63,len(A2)//63); c=np.cumprod(1+A2[(s[:,None]+np.arange(63)).ravel()],0); o.append((c/np.maximum(np.maximum.accumulate(c,0),1)-1).min(0))
    print('rejoué, perte médiane',np.median(o,0).round(3),'1 fois sur 20',np.quantile(o,.05,0).round(3),'| 5 pires',round(pires(REF['2011':]).mean(),3),round(pires(y_).mean(),3)); print('années',{int(k):f"{100*(v-w):+.0f}" for (k,v),w in zip(Yr(y_).items(),Yr(REF['2011':]))})
