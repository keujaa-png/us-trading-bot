"""Classes d'actifs jamais regardées (2 janv. 2027). Règles écrites AVANT les résultats. Ajoutées à la version IBKR complète (+50,0 %/an, perte 13,1 %).
Taille commune : 5 % d'agitation annuelle (vol 63 j), plafonnée à 150 % du capital par jambe. Signal à la clôture t, gain de t à t+1. Frais F1 par changement + 1 %/an de prêt sur la taille (crédit IBKR ou emprunt de titres).
Tendance = rendement en excès du cash sur 63 séances > 0 (une seule durée, pas choisie). RETENUE si +1 pt/an, gain sur les deux moitiés, perte max pas pire de 0,5 pt, gain avec frais doublés, Sharpe seul > 0,2 sur chaque moitié (au moins 8 ans de données)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science4 import *
sys.stdout=_o
D=pd.read_pickle('/tmp/fut/classes.pkl'); D=D.reindex(D.index.union(I)).ffill(limit=3).reindex(I); r=D.pct_change(fill_method=None); r=r.where(r.abs()<.5)
x=r.sub(cash,axis=0); g0=reeq(.5)+CA(.6)+AU(.6); N0=add(base_ib+g0,fut); P=(('2011','2026'),('2011','2018'),('2019','2026')); B=[m(N0[a:b]) for a,b in P]
def ser(d): return pd.Series(0.,I).add(sum(v*x[k].fillna(0) for k,v in d.items()),fill_value=0).where(pd.concat([x[k].notna() for k in d],axis=1).all(axis=1))
def poche(y,sig,f=1,cible=.05,cap=1.5,lag=1,jambes=1.,cout=F1):
    # taille revue seulement si le signal change ou si elle s'écarte de 25 % (corrigé après un premier passage : l'ancien seuil fixe de 5 % du capital bloquait l'entrée des actifs très agités)
    v=y.rolling(63,min_periods=40).std()*252**.5; u=(sig.astype(float)*(cible/v).clip(upper=cap)).where(y.notna()).fillna(0).to_numpy(); h=np.zeros(len(u)); p=0.
    for t in range(len(u)):
        if np.sign(u[t])!=np.sign(p) or (p and abs(u[t]/p-1)>.25): p=u[t]
        h[t]=p
    w=pd.Series(h,I)
    return (w.shift(lag)*y.fillna(0)-w.diff().abs()*cout*f*jambes-w.shift(lag).abs()*.01/252*f*jambes).fillna(0)
td=lambda y,n=63,ls=False:(lambda s:np.sign(s).where(s.notna(),0) if ls else (s>0).astype(float))(y.rolling(n).sum())
un=pd.Series(1.,I); mois=pd.Series(I.month,I); dem=mois.shift(-1).fillna(1).astype(int)     # mois de la séance suivante
VX,V3=C['^VIX'],C['^VIX3M']; stress=(VX>V3).astype(float)
fx=pd.DataFrame({'EUR':r['EURUSD=X'],'GBP':r['GBPUSD=X'],'AUD':r['AUDUSD=X'],'JPY':-r['JPY=X'],'CHF':-r['CHF=X'],'CAD':-r['CAD=X']}).clip(-.05,.05); pan=fx[['EUR','GBP','AUD','CAD','CHF','JPY']].mean(axis=1)
mo_=pd.Series(I.to_period('M'),I).to_numpy(); mtd=(1+R.SPY.fillna(0)).groupby(mo_).cumprod()-1; rs=pd.Series(1,I)[::-1].groupby(mo_[::-1]).cumsum()[::-1]
btc,eth=(lambda t:r[t]-cash)('BTC-USD'),(lambda t:r[t]-cash)('ETH-USD')
def regles():
    L={}
    for t,n in (('HYG','Crédit risqué (HYG)'),('EMB','Dette émergente en dollars (EMB)'),('EMLC','Dette émergente locale (EMLC)'),('BKLN','Prêts bancaires (BKLN)'),('PFF','Actions privilégiées (PFF)'),('CWB','Obligations convertibles (CWB)'),('ANGL','Anges déchus (ANGL)'),('MUB','Obligations municipales (MUB)'),('VNQ','Immobilier US (VNQ)'),('REM','Foncières de crédit (REM)'),('VNQI','Immobilier étranger (VNQI)'),('SLV','Argent (SLV)'),('PPLT','Platine (PPLT)'),('PALL','Palladium (PALL)'),('DBA','Agriculture (DBA)'),('URA','Uranium (URA)'),('KRBN','Droits carbone (KRBN)')): L[n+', tendance']=lambda f,t=t:poche(x[t],td(x[t]),f)
    be=ser({'TIP':1,'IEF':-.9}); mb=ser({'MBB':1,'IEF':-.6}); mu=ser({'MUB':1,'IEF':-.7}); re=ser({'VNQ':1,'SPY':-1}) if 'SPY' in x else (x.VNQ-(R.SPY-cash))
    L['Inflation : TIPS contre Trésor, tendance A/V']=lambda f:poche(be,td(be,63,True),f,jambes=2); L['Inflation : TIPS contre Trésor, janvier à avril']=lambda f:poche(be,dem.isin([1,2,3,4]).astype(float),f,jambes=2)
    L['Créances hypothécaires contre Trésor, portage']=lambda f:poche(mb,un,f,jambes=2); L['Municipales contre Trésor, janvier et juillet']=lambda f:poche(mu,dem.isin([1,7]).astype(float),f,jambes=2)
    L['Immobilier contre S&P, tendance A/V']=lambda f:poche(re,td(re,63,True),f,jambes=2)
    L['Fusions-acquisitions (MNA)']=lambda f:poche(x.MNA,un,f); L['Vente de puts S&P, toujours']=lambda f:poche(x['^PUT'],un,f); L['Vente de puts S&P, si VIX < VIX 3 mois']=lambda f:poche(x['^PUT'],1-stress,f)
    L['Fonds de tendance (AQMIX)']=lambda f:poche(x.AQMIX,un,f); L['Fonds de tendance (AMFAX)']=lambda f:poche(x.AMFAX,un,f); k=pd.concat([x.DBMF,x.KMLM,x.CTA],axis=1).mean(axis=1); L['Fonds de tendance (DBMF, KMLM, CTA)']=lambda f:poche(k,un,f)
    L['Actions défensives contre nerveuses (BTAL), stress']=lambda f:poche(x.BTAL,stress,f); L['BTAL, tendance']=lambda f:poche(x.BTAL,td(x.BTAL),f)
    L['Devises : couvertures de fin de mois (2 j)']=lambda f:poche(pan,pd.Series(np.where(rs.isin([3,2]),np.sign(mtd),0.),I),f,cout=1e-4); L['Yen et franc si VIX > VIX 3 mois']=lambda f:poche(fx[['JPY','CHF']].mean(axis=1),stress,f,cout=1e-4)
    L['Dette chinoise (CBON)']=lambda f:poche(x.CBON,un,f)
    for n,y in (('Bitcoin',btc),('Ether',eth)): L[n+', tendance']=lambda f,y=y:poche(y,td(y),f,lag=2,cout=.001)
    return L
def juge(n,g,g2_,v=True):
    s=g['2011':]; a=s[s.ne(0).cumsum()>0]; z=add(base_ib+g0+g,fut); q=[m(z[p:k]) for p,k in P]; d=[100*(q[k][0]-B[k][0]) for k in range(3)]; S_=[sh(g[p:k]) if g[p:k].abs().sum()>0 else float('nan') for p,k in P[1:]]; f2=100*(m(add(base_ib+g0+g2_,fut)['2011':])[0]-B[0][0]); av=g[:'2010']; av=av[av.ne(0).cumsum()>0]
    ok=d[0]>=1 and min(d[1:])>0 and 100*(q[0][2]-B[0][2])>=-.5 and f2>0 and min(S_)>.2 and len(a)>2000
    if v: print(f"{n:52s} seule {a.mean()*25200:+.1f} pt/an S [{S_[0]:+.2f} {S_[1]:+.2f}] avant 2011 {sh(av) if len(av)>250 else float('nan'):+.2f} corr {s.corr(N0['2011':]):+.2f} | robot {q[0][0]:+.1%} ({d[0]:+.1f} ; {d[1]:+.1f} {d[2]:+.1f}) perte {q[0][2]:.1%} S {q[0][1]:.2f} frais x2 {f2:+.1f} {'<<< RETENUE' if ok else ''}",flush=True)
    return ok,d,S_
if __name__=="__main__":
    print('référence',[f"{q[0]:+.1%} {q[2]:.1%} S {q[1]:.2f}" for q in B]); L=regles(); print(len(L),'règles')
    for n,h in L.items(): juge(n,h(1),h(2))
