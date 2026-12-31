"""Suite de egal.py : libérer de la marge pour la zone, chez Alpaca (ETF x3) ou IBKR (futures). Mêmes critères, plus : perte max médiane et à 95 % sur 2 000 histoires rejouées (blocs de 3 mois) pas pire."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from egal import *
sys.stdout=_o
def tirage(xs,n=2000,L_=63):
    rng=np.random.default_rng(5); A_=np.column_stack([x['2011':].to_numpy() for x in xs]); N=len(A_); nb=N//L_; out=[]
    for _ in range(n):
        s=rng.integers(0,N-L_,nb); ix=(s[:,None]+np.arange(L_)).ravel(); c=np.cumprod(1+A_[ix],0); out.append((c/np.maximum(np.maximum.accumulate(c,0),1)-1).min(0))
    o=np.array(out); return np.median(o,0),np.quantile(o,.05,0)
sansm=lambda b:(b[0],b[1]*0)
lq=pd.concat([oui(liq>=liq.shift(w),liq.shift(w)) for w in (21,42,63,84,105,126)],axis=1).mean(axis=1); bliq=res(V('liqm',taux=lambda a,j:U(a,j)*max(0.,1-.5*sum(not x.at[j] for x in (h,e))-.5*(1-round(lq.at[j]*3)/3))),GI(.2))
bx=res(Bx('x3_17',x3,1/6),GI(.2)); bu=res(Bx('upro',{"SPY":"UPRO","QQQ":"QLD"},.25) if False else base('mixte',None) if False else Bx('x3_17',x3,1/6),GI(.2))
def moins(b,a): return (a*b[0]+(1-a)*R.BIL.reindex(b[0].index).fillna(0),a*b[1])
ref_,dr=jouer(depuis='2000',b=bon,zexpo=ZR,det=True); f_,df_=jouer(depuis='2000',b=sansm(bon),zexpo=ZR,det=True)
jz=(dr.zone['2011':]!=0); print('taille de la zone les jours où elle trade : voulue',round(ZR.reindex(I)['2011':][jz].mean(),2),'x | obtenue Alpaca',round(dr.ez['2011':][jz].mean(),2),'x | futures',round(df_.ez['2011':][jz].mean(),2),'x ; jours bridés',f"{(dr.ez['2011':][jz]<ZR.reindex(I)['2011':][jz]-.02).mean():.0%}")
D={'EN LIGNE':ref,'Alpaca : levier en UPRO/TQQQ à 17 % (même exposition)':JJ(bx),'Alpaca : base 0,9x':JJ(moins(bon,.9)),'Alpaca : UPRO/TQQQ 17 %, base 0,9x':JJ(moins(bx,.9)),
 'IBKR : zone et soir en futures':f_,'IBKR : idem, frais 0,5 pb':JJ(sansm(bon),cout=1.5e-4),'IBKR : idem, frais 2 pb':JJ(sansm(bon),cout=6e-4),'(en ligne, frais 2 pb)':JJ(cout=6e-4),'IBKR : idem, base 0,9x':JJ(sansm(moins(bon,.9))),'IBKR : idem, base 0,8x':JJ(sansm(moins(bon,.8))),'IBKR : idem + liquidité 6 fenêtres':JJ(sansm(bliq)),'IBKR : zone max 2,5x':JJ(sansm(bon),zexpo=(.025/s14).clip(upper=2.5).shift(1).reindex(i).fillna(1.)),'IBKR : zone max 1,5x':JJ(sansm(bon),zexpo=(.025/s14).clip(upper=1.5).shift(1).reindex(i).fillna(1.))}
P=(('2011','2026'),('2011','2018'),('2019','2026')); r_=[m(ref[a:b]) for a,b in P]; med,q95=tirage(list(D.values()))
for (n,x),a,b in zip(D.items(),med,q95):
    q=[m(x[c:d]) for c,d in P]; k=egaliser(x); z=m(echelle(x,k)['2011':]); print(f"{n:54s} {q[0][0]:+.1%} ({100*(q[0][0]-r_[0][0]):+.1f} ; {100*(q[1][0]-r_[1][0]):+.1f} {100*(q[2][0]-r_[2][0]):+.1f}) p {q[0][2]:.1%} S {q[0][1]:.2f} | 5 pires {pires(x['2011':]).mean():.1%} | rejoué : perte médiane {a:.1%}, 1 fois sur 20 {b:.1%} | à perte égale {k:.2f}x {z[0]:+.1%}")
print('\nannées',pd.DataFrame({n:Yr(D[n]['2011':]) for n in ('EN LIGNE','Alpaca : levier en UPRO/TQQQ à 17 % (même exposition)','IBKR : zone et soir en futures')}).map(lambda v:f"{v*100:+.0f}").T.to_string())
for n in ('EN LIGNE','IBKR : zone et soir en futures'):
    x=D[n]['2011':]; e_=(1+x).cumprod(); dd=e_/e_.cummax()-1; b_=dd.idxmin(); print(n,'pire baisse',e_[:b_].idxmax().date(),b_.date(),f"{dd.min():.1%}")
