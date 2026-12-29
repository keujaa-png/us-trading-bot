"""Dernier tour. Refuge noté comme les secteurs (moyenne 3, 6, 12 mois : même règle que Dual Momentum, aucun réglage nouveau). Objectif : perte max <= en ligne."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from booster import *
sys.stdout=_o
def refDM(noms=("GLD","IEF","TLT","DBC","BIL"),n=1):
    M_=sum(C[list(noms)].pct_change(k_) for k_ in bs.LOOKBACKS)/3; M_=M_.fillna(-9); fin=(pd.Series(I,I).groupby(I.to_period('M')).transform('max')==I).to_numpy(); W=(M_.rank(axis=1,ascending=False,method='first')<=n).astype(float)/n; W=W[fin].reindex(I).ffill().fillna(0); return (W.shift(1).fillna(0)*R[list(noms)].fillna(0)).sum(axis=1)-W.diff().abs().sum(axis=1).fillna(0)*5e-4
rd,rd2=refDM(),refDM(n=2); mel=lambda b,p=.2,r=rd:((1-p)*b[0]+p*r.reindex(b[0].index),b[1]*(1-p)+p*.5); bx=Bx('x3_17',x3,1/6); Zr=lambda c:(c/s14).clip(upper=2.).shift(1).reindex(i).fillna(1.); D5={}
D5['1. Refuge noté 3/6/12 mois']=JJ(mel(b0)); D5['1b. idem, 2 refuges à 10 %']=JJ(mel(b0,r=rd2)); D5['2. ETF x3 à 17 %']=JJ(res(bx,GI(.2)))
for c in (.02,.0225): D5[f'3. ETF x3 à 17 %, zone à {c*100:g} %']=JJ(res(bx,GI(.2)),zexpo=Zr(c))
D5['4. ETF x3 à 17 %, réserve 30 %']=JJ(res(bx,GI(.3))); D5['5. 1 + 2']=JJ(mel(bx)); D5['6. 1b + 2']=JJ(mel(bx,r=rd2)); D5['7. 1 + 2, zone à 2 %']=JJ(mel(bx),zexpo=Zr(.02)); D5['8. 1b + 2, zone à 2 %']=JJ(mel(bx,r=rd2),zexpo=Zr(.02)); D5['9. 1b + 2, réserve 30 %']=JJ(mel(bx,.3,rd2)); D5['10. 1b + 2, réserve 30 %, zone à 2 %']=JJ(mel(bx,.3,rd2),zexpo=Zr(.02))
P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010'),('2008','2010')); mr=[m(ref[a:b]) for a,b in P]
def lig(n,x):
    q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g=[100*(q[k][0]-mr[k][0]) for k in range(5)]; dv=100*(q[3][2]-mr[3][2]); ok='<<< RETENUE' if g[0]>=1 and g[1]>0 and g[2]>0 and dp>=-.5 and dv>=-1 and g[3]>=-.5 else ''
    s=x['2011':]; e_=(1+s).cumprod(); dd=e_/e_.cummax()-1; w=[]; z_=dd.copy()
    for _ in range(3): b_=z_.idxmin(); a_=e_[:b_].idxmax(); r2=dd[b_:][dd[b_:]>=-1e-9].index; w.append(f"{z_.min():.0%} {b_:%Y-%m}"); z_[a_:(r2[0] if len(r2) else dd.index[-1])]=0
    print(f"{n:40s} {q[0][0]:+.1%} ({g[0]:+.1f}) perte {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} | {g[1]:+.1f} {g[2]:+.1f} | 2000-10 {q[3][0]:+.1%} {q[3][2]:.0%} | 2008-10 {q[4][0]:+.0%} | {', '.join(w)} {ok}")
lig('EN LIGNE',ref); [lig(n,x) for n,x in D5.items()]
print('frais x2 :','en ligne',f(jouer(b=bon,zexpo=ZR,cout=6e-4)),'| 2.',f(jouer(b=res(bx,GI(.2)),zexpo=ZR,cout=6e-4)),'| 3 (2 %)',f(jouer(b=res(bx,GI(.2)),zexpo=Zr(.02),cout=6e-4)),'| 8.',f(jouer(b=mel(bx,r=rd2),zexpo=Zr(.02),cout=6e-4)))
sel={'en ligne':ref,'2.':D5['2. ETF x3 à 17 %'],'3 (2 %)':D5['3. ETF x3 à 17 %, zone à 2 %'],'6.':D5['6. 1b + 2'],'8.':D5['8. 1b + 2, zone à 2 %'],'S&P':R.SPY[i]}; print(pd.DataFrame({n:Yr(x['2011':]) for n,x in sel.items()}).map(lambda v:f"{v*100:+.1f}").T.to_string())
r1,m1=base('x3_17',None) if False else bx; print('marge moyenne prise : en ligne',round(bon[1]['2011':].mean(),2),'x3',round(res(bx,GI(.2))[1]['2011':].mean(),2),'| UPRO/TQQQ réel contre SSO/QLD 1,5x : corr',round((R.UPRO*2/3)[I>='2010-03'].corr(R.SSO[I>='2010-03']),4),round((R.TQQQ*2/3)[I>='2010-03'].corr(R.QLD[I>='2010-03']),4))
