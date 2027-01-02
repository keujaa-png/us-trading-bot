"""Repasser en cash à certains moments ? (question de Jack, 2 janv. 2027). Règles écrites AVANT les résultats. Tout le robot (actuel + Canada) est coupé (0) ou réduit de moitié quand le signal, connu la veille au soir, est allumé ; le cash rapporte les bons du Trésor. Coût de sortie et de retour : 0,15 % du capital par passage (positions de 3 à 4 fois le capital en brut).
Un arrêt ne vaut le coup que s'il bat un robot simplement plus petit en permanence : comparaison à PERTE MAX ÉGALE. RETENUE si, à perte max égale à la référence, le gain annuel monte d'au moins 1 pt, sur les deux moitiés aussi."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *; import nouvelles as NV_
sys.stdout=_o
Z=Z0.reindex(I).fillna(0); bil=cash.reindex(I).fillna(0); sp=(1+R.SPY.fillna(0)).cumprod(); qq=(1+R.QQQ.fillna(0)).cumprod(); v=VX.ffill(); v3=V3.ffill(); e=(1+Z['2007':]).cumprod().reindex(I).fillna(1.); dd=e/e.cummax()-1
def etat(on,off):     # allumé à `on`, éteint à `off`
    o=np.zeros(len(I)); s=0
    for t,(a,b) in enumerate(zip(on.fillna(False).to_numpy(),off.fillna(False).to_numpy())):
        if s and b: s=0
        elif not s and a: s=1
        o[t]=s
    return pd.Series(o,I)
def apres(c,n): return (c.fillna(False).astype(float).rolling(n).max()>0).astype(float)
fe=pd.Series(I.isin(NV_.fomc),I).astype(float)
RG={'VIX > 25':v>25,'VIX > 30':v>30,'VIX > 40':v>40,'VIX > VIX 3 mois':v>v3,'VIX < 13 (marché endormi)':v<13,'VIX a bondi de 50 % en 5 séances, pause de 10 jours':apres(v/v.shift(5)-1>.5,10),
 'S&P sous sa moyenne 200 j':sp<sp.rolling(200).mean(),'S&P sous sa moyenne 50 j':sp<sp.rolling(50).mean(),'Nasdaq sous sa moyenne 200 j':qq<qq.rolling(200).mean(),'S&P à -10 % de son plus haut d un an':sp/sp.rolling(252).max()-1<-.1,'S&P a perdu 5 % en 10 jours, pause de 10 jours':apres(sp/sp.shift(10)-1<-.05,10),
 'robot à -5 % de son plus haut, retour à -2 %':etat(dd<-.05,dd>-.02),'robot à -5 %, pause de 21 jours':apres(dd<-.05,21)*1.,'robot à -8 %, pause de 21 jours':apres(dd<-.08,21),'robot à -10 %, pause de 21 jours':apres(dd<-.10,21),'robot sous sa moyenne 50 j':e<e.rolling(50).mean(),'robot sous sa moyenne 100 j':e<e.rolling(100).mean(),'mois perdant, pause le mois suivant':(Z.rolling(21).sum()<0),
 'robot très agité (21 j au double de l habitude)':Z.rolling(21).std()>2*Z.rolling(252).std(),'robot a gagné plus de 15 % en un mois':Z.rolling(21).sum()>.15,'robot a gagné plus de 10 % en 10 jours, pause de 10 jours':apres(Z.rolling(10).sum()>.10,10),
 'veille et jour de Fed':(fe.shift(-1).fillna(0)+fe)>0,'veille du chiffre d inflation':cpi.shift(-1).fillna(0)>0,'septembre':dem==9,'mai à octobre':dem.isin([5,6,7,8,9,10]),'courbe des taux inversée (2-10 ans)':pd.Series((US10-US2).reindex((US10-US2).index.union(I)).ffill().reindex(I),I)<0,'VIX > 30 ET S&P sous 200 j':(v>30)&(sp<sp.rolling(200).mean()),'taux à 2 ans très agités (21 j au double de l an passé)':(lambda y:y.rolling(21).std()>2*y.rolling(252).std())(LC['US'].fillna(0))}
def jeu(s,k): w=1-(1-k)*s.astype(float).shift(1).fillna(0); return w*Z+(1-w)*bil-w.diff().abs().fillna(0)*.0015/(1-k if k<1 else 1)*(1-k)
def egal(z,but):
    lo,hi=.3,2.5
    for _ in range(35): k=(lo+hi)/2; lo,hi=(lo,k) if m(z*k+(1-k)*bil.reindex(z.index))[2]<but else (k,hi)
    return lo
r0=[m(Z[a:b]) for a,b in P]; print('référence',[f"{q[0]:+.1%} perte {q[2]:.1%}" for q in r0]); ok=0
for n,s in RG.items():
    s=pd.Series(s,I).astype(float).fillna(0)
    for k,l in ((0.,'tout en cash'),(.5,'moitié')):
        z=jeu(s,k); q=[m(z[a:b]) for a,b in P]; x=egal(z['2011':],r0[0][2]); zz=z*x+(1-x)*bil; g=[100*(m(zz[a:b])[0]-r0[i][0]) for i,(a,b) in enumerate(P)]; bon=g[0]>=1 and min(g[1:])>0; ok+=bon
        print(f"{n:58s} {l:12s} allumé {100*s['2011':].mean():3.0f} % | {q[0][0]:+.1%} ({100*(q[0][0]-r0[0][0]):+.1f}) perte {q[0][2]:.1%} S {q[0][1]:.2f} | 2007-10 perte {m(z['2007':'2010'])[2]:.1%} | à perte égale {g[0]:+.1f} ({g[1]:+.1f} {g[2]:+.1f}) {'<<< RETENUE' if bon else ''}",flush=True)
print('retenues',ok); s=Z['2011':]; h=pd.Series({n:pd.Series(c,I).astype(float).shift(1).fillna(0)['2011':].mul(s).sum()/max(pd.Series(c,I).astype(float).shift(1).fillna(0)['2011':].sum(),1)*25200 for n,c in RG.items()}).round(0); print('gain du robot, rythme annuel, les jours où le signal est allumé (moyenne générale %.0f)'%(s.mean()*25200)); print(h.to_string())
print('temps passé par Dual Momentum sans levier actions : à part')
