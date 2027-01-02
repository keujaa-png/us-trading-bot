"""Deuxième série jamais testée (2 janv. 2027). Règles et critères écrits AVANT les résultats. Référence : robot actuel + Canada (taille 0,5, signal EWC et IEF, couverture ZN).
Mêmes critères que neuf.py : +1 pt/an, gain sur les deux moitiés, perte max pas pire de 0,5 pt, gain avec frais doublés, Sharpe seul > 0,2 sur chaque moitié, 8 ans de données. 5 % d'agitation par idée, sauf A (formule et taille de la règle des fonds de pension, sans rien changer).
A. Rééquilibrage des fonds entre d'autres classes : US contre reste du monde développé (EFA), émergents (EEM), crédit (LQD) contre Trésor, or contre S&P, immobilier contre Trésor.
B. Allongement des indices en fin de mois (5 dernières séances) ailleurs que sur le Trésor : entreprises (LQD), inflation (TIP), municipales (MUB), hypothécaires (MBB), émergents (EMB).
C. Matières premières entre elles (16 ETF) : momentum 12 mois, billets de loterie (MAX), même mois des années passées, retournement d'un mois.
D. Saisons : même mois des années passées (19 pays ; 9 secteurs), cycliques l'hiver et défensives l'été, petites valeurs de mi-décembre à mi-janvier, 5 pires pays de l'année en janvier.
E. Paires : mines d'or contre or, pétrolières contre pétrole, cuivre contre or, argent contre or (tendance 12 mois).
F. Fuite vers la qualité : Trésor long puis or quand VIX > VIX 3 mois. G. Jours de chiffres : inflation et emploi, S&P et Trésor long.
H. Flux des ETF à levier : après une séance de plus de 2 %, pari inverse jusqu'à l'ouverture (SOXX, XBI, FXI, GDX, KRE). I. Crédit en retard sur les actions d'un jour (HYG, LQD, EMB).
J. Tendance diversifiée maison (24 marchés, 1, 3 et 12 mois). K. Obligations de 6 pays : 4 signaux de « 70 ans de données » (pente, tendance, actions et matières premières en baisse). L. Pays perdants sur 5 ans contre gagnants."""
import sys,io as _io,re
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf import *
sys.stdout=_o
CA_=pd.read_pickle('/tmp/etudes2/canada.pkl'); BB=BB+CA_['g']; Z0=add(BB,fut); B1=[m(Z0[a:b]) for a,b in P]; neuf.BB,neuf.Z0,neuf.B1=BB,Z0,B1
LV=pd.read_pickle('/tmp/fut/lev.pkl'); O_,K_=LV['Open'].reindex(I),LV['Close'].reindex(I); rk=K_.pct_change(fill_method=None); rk=rk.where(rk.abs()<.4); M_=pd.read_pickle('/tmp/fut/monde.pkl').reindex(I); rm=M_.pct_change(fill_method=None); rm=rm.where(rm.abs()<.4); CO=pd.read_pickle('/tmp/macro/commos2.pkl').reindex(I); rc=CO.drop(columns=['GSG','DBA']).pct_change(fill_method=None); rc=rc.where(rc.abs()<.5)
vint=[pd.Timestamp(x) for x in re.findall(r'value="(20\d\d-\d\d-\d\d)"',open('/tmp/fut/alf.html').read())]; vint=sorted({x for x in vint if x.day>=5 and x<=I[-1]}); cpi=pd.Series(I.isin(vint),I).astype(float); nfp=pd.Series((I.weekday==4)&(I.day<=7),I).astype(float)
EW=pd.Series(fi.to_numpy(),I)
def ls(X,sc,k,f,cout=F1,pret=.01,net=True,sens=1):     # k meilleurs contre k moins bons, revu en fin de mois
    sc=(sc*sens).where(X.notna()); a=sc.rank(axis=1); n=sc.notna().sum(axis=1); w=(a.gt(n-k,axis=0).astype(float)-a.le(k).astype(float)).where(n>=2*k+2,0)/k; w=w.where(EW,np.nan).ffill().fillna(0); g=(w.shift(1)*X.fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1)*cout*f-w.shift(1).abs().sum(axis=1)/2*pret/252*f; return panier([g.where(g.ne(0).cumsum()>0)])
def memois(X,mini=5):     # gain moyen du mois prochain sur les années passées
    p=pd.Series(I.to_period('M'),I); mm=(1+X.fillna(0)).groupby(p.to_numpy()).prod()-1; mm=mm.where(X.notna().groupby(p.to_numpy()).sum()>10); o=pd.DataFrame(np.nan,index=mm.index,columns=mm.columns)
    for i,q_ in enumerate(mm.index):
        nx=(q_+1).month; h=mm.iloc[:i+1]; h=h[h.index.month==nx]; o.loc[q_]=h.mean().where(h.notna().sum()>=mini)
    o=o.sub(o.mean(axis=1),axis=0); z=o.reindex(p.to_numpy()); z.index=I; return z
def regles2():
    L={}; s=R.SPY-cash; ief=R.IEF.fillna(R.SHY)
    def re_(a,b,f,k=.5): w=reeq_l(a,b)*k; return (w*(a.fillna(0)-b.fillna(0))-w.diff().abs().fillna(0)*2*F1*f).where(a.notna()&b.notna(),0).fillna(0)
    dv=rk.EFA; A={'US contre développés (EFA)':(R.SPY,rk.EFA),'US contre émergents (EEM)':(R.SPY,rk.EEM),'crédit contre Trésor (LQD)':(rk.LQD,ief*1.1),'S&P contre or':(R.SPY,R.GLD),'immobilier contre Trésor (VNQ)':(r.VNQ,ief)}
    for n,(a,b) in A.items(): L['A. rééquilibrage '+n]=lambda f,a=a,b=b:re_(a,b,f)
    L['A. PANIER des 5 rééquilibrages, taille 0,1 chacun']=lambda f:sum(re_(a,b,f,.1) for a,b in A.values())
    fdm=(reste.shift(-1)<=5).astype(float)
    B={'entreprises (LQD)':'LQD','inflation (TIP)':'TIP','municipales (MUB)':'MUB','hypothécaires (MBB)':'MBB','émergents (EMB)':'EMB'}
    for n,t in B.items(): L['B. fin de mois '+n]=lambda f,t=t:pf(rk[t]-cash,fdm,f,cap=2,roul=0.,pret=.0)
    L['B. PANIER fin de mois des 5']=lambda f:panier([pf(rk[t]-cash,fdm,f,cap=2,roul=0.) for t in B.values()])
    L['C. matières : momentum 12 mois']=lambda f:ls(rc,rc.rolling(252,min_periods=240).sum(),4,f,cout=3*F1); L['C. matières : vendre les billets de loterie (MAX 1 mois)']=lambda f:ls(rc,rc.rolling(21).max(),4,f,cout=3*F1,sens=-1); L['C. matières : même mois des années passées']=lambda f:ls(rc,memois(rc,4),4,f,cout=3*F1); L['C. matières : retournement d un mois']=lambda f:ls(rc,rc.rolling(21).sum(),4,f,cout=3*F1,sens=-1)
    py=rm.drop(columns=['EEM','EFA','SPY','INDA']); SE=[t for t in ('XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY') if t in R]; XS=R[SE]
    L['D. pays : même mois des années passées']=lambda f:ls(py,memois(py),4,f,cout=2*F1); L['D. secteurs : même mois des années passées']=lambda f:ls(XS,memois(XS),2,f)
    cy=(R[['XLB','XLI','XLK','XLY']].mean(axis=1)-R[['XLP','XLU','XLV']].mean(axis=1)) if all(t in R for t in ('XLB','XLI','XLK','XLY','XLP','XLU','XLV')) else None
    if cy is not None: L['D. cycliques l hiver, défensives l été']=lambda f:pf(cy,pd.Series(np.where(dem.isin([11,12,1,2,3,4]),1.,-1.),I),f,cap=1.5,roul=0.,pret=.01)
    jan=pd.Series(((I.month==12)&(I.day>=15))|((I.month==1)&(I.day<=15)),I).astype(float); L['D. petites valeurs (IWC) contre S&P, mi-déc. à mi-janv.']=lambda f:pf(rk.IWC-R.SPY,jan,f,cap=1.5,roul=0.,pret=.02)
    def pires5(f): sc=py.rolling(240,min_periods=200).sum().where(pd.Series((I.month==12)&(I.day>=18)&(I.day<=24),I)).ffill(limit=35); w=(sc.rank(axis=1)<=5).astype(float)/5; w=w.where(pd.Series(((I.month==12)&(I.day>=20))|(I.month==1),I),0); g=(w.shift(1)*py.fillna(0)).sum(axis=1)-w.shift(1).sum(axis=1)*rm.EFA.fillna(0)-w.diff().abs().sum(axis=1)*3*F1*f; return g.fillna(0)*.5
    L['D. 5 pires pays de l année, contre EFA, en janvier']=pires5
    t12=lambda y:men(np.sign(y.rolling(252,min_periods=240).sum())); kw=dict(cap=2,roul=0.,pret=.01,cout=3*F1)
    for n,y in (('mines d or contre or',rk.GDX-1.8*R.GLD),('pétrolières contre pétrole',rk.XLE-.6*rc.USO),('cuivre contre or',rc.CPER-R.GLD),('argent contre or',rc.SLV-1.5*R.GLD)): L[f'E. {n}, tendance 12 mois']=lambda f,y=y:pf(y,t12(y),f,**kw)
    L['F. Trésor long quand VIX > VIX 3 mois']=lambda f:pf(R.TLT-cash,stress,f); L['F. Or quand VIX > VIX 3 mois']=lambda f:pf(R.GLD-cash,stress,f)
    for n,j in (('inflation',cpi),('emploi',nfp)):
        L[f'G. S&P le jour du chiffre de l {n}']=lambda f,j=j:pf(s,j.shift(-1).fillna(0),f); L[f'G. Trésor long le jour du chiffre de l {n}']=lambda f,j=j:pf(R.TLT-cash,j.shift(-1).fillna(0),f)
    def lev(t,f): y=O_[t].shift(-1)/K_[t]-1; x_=rk[t]; sg=-np.sign(x_).where(x_.abs()>.02,0); v=x_.rolling(63,min_periods=40).std()*252**.5; w=sg*(.15/v).clip(upper=1); return (w*y-w.abs()*4*F1*f).shift(1).fillna(0)
    L['H. PANIER inverse après 2 %, ETF à levier']=lambda f:sum(lev(t,f) for t in ('SOXX','XBI','FXI','GDX','KRE'))/2; L['H. semi-conducteurs (SOXX) seuls']=lambda f:lev('SOXX',f)
    for n,t,b in (('HYG','HYG',.4),('LQD','LQD',.1),('EMB','EMB',.3)): L[f'I. crédit {n} suit le S&P de la veille']=lambda f,t=t,b=b:pf(rk[t]-cash-b*s,np.sign(R.SPY).where(R.SPY.abs()>.005,0),f,cap=1.5,roul=0.,pret=.01,cout=2*F1)
    TR={'SPY':s,'EFA':rk.EFA-cash,'EEM':rk.EEM-cash,'QQQ':R.QQQ-cash,'IWM':rk.IWM-cash,'TLT':R.TLT-cash,'IEF':ief-cash,**{'o'+p_:L10[p_] for p_ in ('CA','AU','DE','JP','GB')},**{c:fx[c] for c in fx},'GLD':R.GLD-cash,'SLV':rc.SLV-cash,'USO':rc.USO-cash,'UNG':rc.UNG-cash,'CPER':rc.CPER-cash,'CORN':rc.CORN-cash}
    def tend(f): return panier([pf(y,sum(np.sign(y.rolling(n,min_periods=n-5).sum()) for n in (21,63,252)).fillna(0)/3,f,cout=2*F1) for y in TR.values()])
    L['J. tendance diversifiée, 24 marchés']=tend
    X=pd.DataFrame(L10); pen=(Y10-CT); pz=np.sign(pen-pen.rolling(1260,min_periods=500).mean()); eqs=-np.sign(R.SPY.fillna(0).rolling(252).sum()); cm=-np.sign(rc.mean(axis=1).fillna(0).rolling(252).sum())
    def sept(f): return panier([pf(X[p_],men((pz[p_].fillna(0)+np.sign(X[p_].rolling(252,min_periods=240).sum()).fillna(0)+eqs.fillna(0)+cm.fillna(0))/4),f) for p_ in X])
    L['K. obligations de 6 pays, 4 signaux']=sept; L['L. pays : perdants de 5 ans contre gagnants']=lambda f:ls(py,py.rolling(1260,min_periods=1200).sum(),5,f,cout=2*F1,sens=-1)
    return L
if __name__=="__main__":
    print('référence avec Canada',[f"{q[0]:+.1%} {q[2]:.1%} S {q[1]:.2f}" for q in B1],'| chiffres d inflation',int(cpi['2011':].sum()),'emploi',int(nfp['2011':].sum())); L=regles2(); print(len(L),'règles')
    for n,h in L.items():
        try: juge1(n,h(1),h(2))
        except Exception as e: print(n,'ERREUR',type(e).__name__,str(e)[:160])
