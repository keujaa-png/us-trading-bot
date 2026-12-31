"""Marchés en dents de scie (31 déc. 2026). Règles écrites AVANT les résultats, réglages classiques, aucun ajustement.
RETENUE si, ajoutée à la version en ligne : +2 points/an au moins en moyenne sur 2011, 2015 et 2016 ; pas de perte en moyenne sur les 13 autres années ; pas de perte sur 2011-18 ni 2019-26 ;
perte max pas pire de plus de 0,5 point ; encore un gain total avec des frais doublés. Contrôle hors période : trimestres en dents de scie de 2000-2010."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from macro import *
from nouvelles import poche, etat
sys.stdout=_o
y_,dt=jouer(depuis='2011',b=bon,zexpo=ZR,det=True)
print('qui fait quoi, points par an :'); print((dt[['base','zone','soir','vixy']].groupby(dt.index.year).sum()*100).round(1).loc[[2011,2012,2015,2016,2019]].to_string())
r=lambda t:R[t].fillna(0); ma=lambda x,n:x.rolling(n).mean(); vu=lambda s:s.fillna(False).astype(bool)
def rsi_(x,n=2): d_=x.diff(); a=d_.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); b=(-d_.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+a/b)
rs2=rsi_(S); ibsS=(S-L.SPY)/(H.SPY-L.SPY); ibsQ=(Q-L.QQQ)/(H.QQQ-L.QQQ); bas=(S-ma(S,20))/S.rolling(20).std(); m50=ma(S,50)
eff=(S-S.shift(63)).abs()/S.diff().abs().rolling(63).sum(); scie=vu(eff<eff.expanding(504).median())          # marché en dents de scie d'après les 3 derniers mois, connu le jour même
baisse3=vu((S.diff()<0).rolling(3).sum()==3); fin_al=vu((~al)&al.shift(1).fillna(False).astype(bool)); lent=pd.Series(0.,I)
def duree_(sig,n): return sig.rolling(n).max().fillna(0)
sect=[s for s in bs.OFFENSIVE if s.startswith('XL')]; f1=C[sect].pct_change(5).rank(axis=1); sw=pd.Series(I.isocalendar().week.to_numpy(dtype=float),I); ven=(sw!=sw.shift(-1)).to_numpy(); ls=((f1<=3).astype(float)-(f1>=len(sect)-2).astype(float))/3; ls=ls[ven].reindex(I).ffill().fillna(0)
def neutre(p,f):
    q=(ls*p).shift(1).fillna(0); return (q*R[sect].fillna(0)).sum(axis=1)-(ls*p).diff().abs().sum(axis=1).fillna(0)*f-p*(bil.fillna(0)+.025/252)*0-p*.005/252,pd.Series(2*p,I)
W=lambda s,p=.5:s.astype(float)*p
G={
"Replis S&P (RSI 2 < 10), même sous la moyenne 200 j, 50 %":lambda f:poche(W(etat(rs2<10,S>ma(S,5))),r('SPY'),f),
"idem, seulement si marché en dents de scie":lambda f:poche(W(etat(rs2<10,S>ma(S,5)))*scie,r('SPY'),f),
"Bas de bande (2 écarts types sous la moyenne 20 j), 50 %":lambda f:poche(W(etat(bas<-2,bas>0)),r('SPY'),f),
"idem, seulement si marché en dents de scie":lambda f:poche(W(etat(bas<-2,bas>0))*scie,r('SPY'),f),
"QQQ : achat bas du jour, vente haut du jour (IBS 0,2/0,8), 50 %":lambda f:poche(W(etat(ibsQ<.2,ibsQ>.8)),r('QQQ'),f),
"idem, seulement si marché en dents de scie ":lambda f:poche(W(etat(ibsQ<.2,ibsQ>.8))*scie,r('QQQ'),f),
"3 baisses de suite du S&P, tenu jusqu'à une hausse, 50 %":lambda f:poche(W(etat(baisse3,S.diff()>0)),r('SPY'),f),
"Vente des rebonds sous la moyenne 200 j (RSI 2 > 90), 30 %":lambda f:(lambda g:(-(W(etat((rs2>90)&~s200,S<ma(S,5)),.3).shift(1).fillna(0)*r('SPY'))-W(etat((rs2>90)&~s200,S<ma(S,5)),.3).diff().abs().fillna(0)*f,W(etat((rs2>90)&~s200,S<ma(S,5)),.3)))(0),
"Achat fort et bas du mouvement : bande, achat ET vente, dents de scie, 50 %":lambda f:(lambda w:(w.shift(1).fillna(0)*(r('SPY')-bil.fillna(0))-w.abs().shift(1).fillna(0)*.025/252-w.diff().abs().fillna(0)*f,w.abs()))((W(etat(bas<-2,bas>0))-W(etat(bas>2,bas<0)))*scie),
"Fin de panique : S&P 20 jours quand l'alerte VIX s'éteint, 50 %":lambda f:poche(W(duree_(fin_al,20)),r('SPY'),f),
"Secteurs : achat des 3 plus faibles, vente des 3 plus forts, 30 % + 30 %":lambda f:neutre(.3,f),
}
D={}
for n,g in list(G.items()):
    k=n if n not in D else n+' (2)'; D[k]=tuple(JJ((bon[0]+x[0].reindex(bon[0].index).fillna(0),bon[1]+.5*x[1].reindex(bon[1].index).fillna(0))) for x in (g(5e-4),g(1e-3)))
# levier : retour plus rapide, ou moins de faux signaux
def tendance_(nom,upS,upQ):
    U2={"SPY":vu(upS),"QQQ":vu(upQ)}; F_=lambda a,j:float(U2[a].at[j])*max(0.,1-.5*sum(not x.at[j] for x in (h,e))); return JJ(res(Bx(nom,x2,.25,taux=F_),GI(.2)))
q50=ma(Q,50); v=lambda x,a:tuple([x,x])
D["Levier repris dès la moyenne 50 j si +5 % en 20 jours"]=(tendance_('v50',s200|((S>m50)&(S.pct_change(20)>.05)),q200|((Q>q50)&(Q.pct_change(20)>.05))),)*2
ban=lambda x:etat(x>1.02*ma(x,200),x<.98*ma(x,200))>0
D["Moyenne 200 j avec marge de 2 % (moins de faux signaux)"]=(tendance_('ban',ban(S),ban(Q)),)*2
D["VIXY seulement si le S&P est sous sa moyenne 50 j"]=(JJ(vixy=VX.where(S<m50,0)),)*2
D["VIXY vendu dès 3 jours de baisse du VIX"]=(JJ(vixy=VX.where(~vu((C['^VIX'].diff()<0).rolling(3).sum()==3),0)),)*2
z_=dt.zone.reindex(i).fillna(0); zr=vu(jouer(depuis='2000',b=bon,zexpo=ZR,det=True)[1].zone.rolling(63).sum()<0); D["Zone de moitié quand elle perd depuis 3 mois"]=(JJ(zexpo=ZR*(1-.5*zr.reindex(i).shift(1).fillna(False).astype(float))),)*2
A_=(2011,2015,2016); tr=S.index.to_period('Q'); ef=pd.Series({p_:abs(S[tr==p_].iloc[-1]/S[tr==p_].iloc[0]-1)/S[tr==p_].pct_change().abs().sum() for p_ in tr.unique() if p_.year>=2000}); mous=ef[[p_ for p_ in ef.index if p_.year<=2010]].nsmallest(15).index
P=(('2011','2026'),('2011','2018'),('2019','2026')); r_=[m(ref[a:b]) for a,b in P]; yr=Yr(ref['2011':])
print(f"\nEN LIGNE {r_[0][0]:+.1%} perte {r_[0][2]:.1%} | 2011 {yr[2011]:+.0%} 2015 {yr[2015]:+.0%} 2016 {yr[2016]:+.0%}")
for n,(x,x2_) in D.items():
    q=[m(x[a:b]) for a,b in P]; d_=100*(Yr(x['2011':])-yr); a=d_[list(A_)].mean(); b=d_.drop(list(A_)).mean(); g=[100*(q[k][0]-r_[k][0]) for k in range(3)]; dp=100*(q[0][2]-r_[0][2]); g2=100*(m(x2_['2011':])[0]-r_[0][0]); t0=(x-ref); hp=100*np.mean([t0[t0.index.to_period('Q')==p_].sum() for p_ in mous])
    ok='<<< RETENUE' if a>=2 and b>=0 and g[1]>=0 and g[2]>=0 and dp>=-.5 and g2>0 else ''
    print(f"{n:76s} dents de scie {a:+.1f} ({d_[2011]:+.0f} {d_[2015]:+.0f} {d_[2016]:+.0f}) autres {b:+.1f} | {q[0][0]:+.1%} ({g[0]:+.1f} ; {g[1]:+.1f} {g[2]:+.1f}) perte {q[0][2]:.1%} | frais x2 {g2:+.1f} | 2000-10 {hp:+.1f}/trim {ok}")
