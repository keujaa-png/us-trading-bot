"""Jamais testé (2 janv. 2027, question de Jack) : autres pays, autres taux, autres primes. Règles et critères écrits AVANT les résultats, aucune retouche ensuite.
Référence : robot IBKR actuel (x1, Trésor 2 ans plafonné à 8 % d'agitation, bascule pays). Chaque idée : 5 % d'agitation par an (vol 63 j), signal à la clôture t, gain à partir de t+1.
RETENUE si +1 pt/an, gain sur 2011-18 et 2019-26, perte max pas pire de 0,5 pt, gain avec frais doublés, Sharpe seul > 0,2 sur chaque moitié, au moins 8 ans de données. Le PANIER est jugé en premier ; un pays isolé qui passe sans son panier = suspect.
A. Momentum des taux courts (règle exacte du ZT : signe moyen sur 9 et 12 mois, revu en fin de mois) : Canada 2 ans, Australie 3 ans, Allemagne 2 ans, Japon 2 ans, Royaume-Uni 5 ans.
B. Même règle sur les 10 ans (même 5 pays). C. Pente 2-10 ans, tendance 12 mois (US et panier). D. Portage et momentum entre pays (10 ans, 2 meilleurs contre 2 moins bons sur 6).
E. Rééquilibrage des fonds à l'étranger : formule US inchangée, indice local contre 10 ans local. F. Primes d'actions US contre S&P. G. Devises émergentes. H. Courbe du VIX. I. Calendrier (début de mois, semaine des options, cycle Fed). J. Nuit contre jour. K. Secteurs forts contre faibles."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from monde2 import *
from stag2 import poc2,ex_,fi
import science3 as S3
sys.stdout=_o
pays=(r36.shift(1)*g1).fillna(0); BB=base_ib-g2+poc2(ex_,fi,None,.08)+g0+pays; Z0=add(BB,fut); P=(('2011','2026'),('2011','2018'),('2019','2026')); B1=[m(Z0[a:b]) for a,b in P]
NF=pd.read_pickle('/tmp/fut/neuf.pkl'); NF=NF[NF.index.dayofweek<5]; NF=NF.reindex(NF.index.union(I)).ffill(limit=3).reindex(I); rn=NF.pct_change(fill_method=None); rn=rn.where(rn.abs()<.4); EE=pd.read_pickle('/tmp/fut/etf.pkl')
TO={}
def taux():
    o=S3.lire(); T={10:{'CA':o['Canada'],'AU':o['Australie'],'DE':o['Allemagne'],'JP':o['Japon'],'GB':o['Royaume-Uni']}}; c={}
    t=open(S3.D_+'ca.csv',encoding='utf-8-sig').read(); i=t.index('"OBSERVATIONS"'); k=pd.read_csv(_io.StringIO(t[i:].split('\n',1)[1]),index_col=0); k.index=pd.to_datetime(k.index); c['CA']=(S3.num(k[[x for x in k.columns if '2YR' in x][0]]),2)
    L_=open(S3.D_+'au.csv',encoding='utf-8-sig',errors='replace').read().split('\n'); import re; r_=[x.split(',') for x in L_ if re.match(r'\d{2}-\w{3}-\d{4}',x) and x.count(',')>=4]; c['AU']=(S3.num(pd.Series([x[2] for x in r_],pd.to_datetime([x[0] for x in r_],format='%d-%b-%Y'))),3)
    k=pd.read_csv(S3.D_+'de2.csv',skiprows=9,header=None,encoding='utf-8-sig'); k=k[k[0].astype(str).str.match(r'\d{4}-')]; c['DE']=(S3.num(pd.Series(k[1].to_numpy(),pd.to_datetime(k[0]))),2)
    k=pd.read_csv(S3.D_+'jp.csv',skiprows=1); k.index=pd.to_datetime(k['Date'],errors='coerce'); c['JP']=(S3.num(k['2Y'][k.index.notna()]),2); k=pd.read_csv(S3.D_+'uk5.csv'); c['GB']=(S3.num(pd.Series(k.iloc[:,1].to_numpy(),pd.to_datetime(k.iloc[:,0],format='%d %b %Y'))),5)
    return T[10],c
T10,TC=taux(); cc={'CA':'CA','AU':'AU','DE':'EZ','JP':'JP','GB':'GB'}
def court(p): z=pd.read_csv(f'/tmp/fut/IR3TIB01{cc.get(p,p)}M156N.csv',index_col=0,parse_dates=True).iloc[:,0]; z=pd.to_numeric(z,errors='coerce').dropna(); z.index=z.index+pd.DateOffset(months=1); return z
def futo(y,n,p):    # gain d'un contrat : variation de taux x sensibilité + portage (taux long - taux court), ramené au calendrier de New York
    b=S3.oblig(y,n); k=court(p).reindex(b.index.union(court(p).index)).ffill().reindex(b.index); gap=b.index.to_series().diff().dt.days.clip(upper=7); r_=(b+(y.shift(1)-k).fillna(0)/100*gap/365).fillna(0); e=(1+r_).cumprod(); d=e.index[0]; e=e.reindex(e.index.union(I)).ffill().reindex(I); return e.pct_change(fill_method=None).where(pd.Series(I>=d,I))
US10=pd.to_numeric(pd.read_csv('/tmp/fut/long_DGS10.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').dropna(); US2=pd.to_numeric(pd.read_csv('/tmp/macro/DGS2.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').dropna(); cc['US']='US'
L10={p:futo(y,10,p) for p,y in {**T10,'US':US10}.items()}; LC={p:futo(y,n,p) for p,(y,n) in {**TC,'US':(US2,2)}.items()}; Y10=pd.DataFrame({p:y.reindex(y.index.union(I)).ffill().reindex(I) for p,y in {**T10,'US':US10}.items()}); CT=pd.DataFrame({p:court(p).reindex(court(p).index.union(I)).ffill().reindex(I) for p in Y10})
def men(s): return s.where(fi.to_numpy()).ffill().fillna(0)
def mo912(r_): e=(1+r_.fillna(0)).cumprod(); ok=r_.notna().cumsum()>252; return men(((np.sign(e/e.shift(189)-1)+np.sign(e/e.shift(252)-1))/2).where(ok))
def pf(y,sig,f=1,cible=.05,cap=4.,cout=F1,roul=.0008,pret=0.,lag=1):   # contrats : pas d'intérêts, 4 roulements par an ; pret = coût d'emprunt des ETF
    v=y.rolling(63,min_periods=40).std()*252**.5; u=(sig.astype(float)*(cible/v.replace(0,np.nan)).clip(upper=cap)).where(y.notna()).fillna(0).to_numpy(); h=np.zeros(len(u)); p=0.
    for t in range(len(u)):
        if np.sign(u[t])!=np.sign(p) or (p and abs(u[t]/p-1)>.25): p=u[t]
        h[t]=p
    w=pd.Series(h,I); return (w.shift(lag)*y.fillna(0)-w.diff().abs()*cout*f-w.shift(lag).abs()*(roul+pret)/252*f).fillna(0)
def panier(gs,cible=.05):    # panier ramené à 5 % d'agitation avec le passé seulement
    g=pd.concat(gs,axis=1).fillna(0).mean(axis=1); v=g.rolling(252,min_periods=120).std()*252**.5; k=(cible/v.replace(0,np.nan)).clip(upper=4); k=men(k).shift(1).fillna(0); return g*k
def reeq_l(a,b):   # même formule que science.py, sur un pays
    r1,r2=a.fillna(0).to_numpy(),b.fillna(0).to_numpy(); o=np.zeros(len(I))
    for dl in DEL:
        w=.6
        for t in range(len(I)):
            w=w*(1+r1[t])/(w*(1+r1[t])+(1-w)*(1+r2[t])); d_=w-.6; o[t]+=d_/len(DEL)
            if abs(d_)>dl: w=.6
    s1=pd.Series(o,I); f_=fin.to_numpy(); w=.6; c_=[]
    for t in range(len(I)):
        w=w*(1+r1[t])/(w*(1+r1[t])+(1-w)*(1+r2[t])); c_.append(w-.6)
        if f_[t]: w=.6
    s2=pd.Series(c_,I); p=pd.Series(0.,I); der=(reste<=5); p[der]=-np.sign(s2.shift(1))[der]; pr=(rang==1); p[pr]=np.sign(s2.shift(4))[pr]; return (((-s1.shift(1)/.015).fillna(0)+p.fillna(0))/2).clip(-3,3)
ON={t:(EE['Open'][t]/EE['Close'][t].shift(1)-1).reindex(I) for t in ('GLD','SLV','TLT','USO','SPY')}; DJ={t:(EE['Close'][t]/EE['Open'][t]-1).reindex(I) for t in ON}
def regles():
    L={}; N5=['CA','AU','DE','JP','GB']
    L['A. PANIER taux courts, 5 pays, momentum 9-12 mois']=lambda f:panier([pf(LC[p],mo912(LC[p]),f) for p in N5])
    for p in N5: L[f'A. taux courts {p}']=lambda f,p=p:pf(LC[p],mo912(LC[p]),f)
    L['B. PANIER 10 ans, 5 pays, momentum 9-12 mois']=lambda f:panier([pf(L10[p],mo912(L10[p]),f) for p in N5])
    def pente(p): k=(L10[p].rolling(63).std()/LC[p].rolling(63).std()).shift(1); return LC[p]*k.clip(1,12)-L10[p]
    L['C. Pente 2-10 ans US, tendance 12 mois']=lambda f:pf(pente('US'),men(np.sign(pente('US').rolling(252).sum())),f,cout=3*F1)
    L['C. PANIER pente 2-10 ans, 6 pays, tendance 12 mois']=lambda f:panier([pf(pente(p),men(np.sign(pente(p).rolling(252).sum())),f,cout=3*F1) for p in N5+['US']])
    X=pd.DataFrame(L10)
    def croise(sc,f):
        sc=sc.where(X.notna()); rk=sc.rank(axis=1); n=sc.notna().sum(axis=1); w=((rk.gt(n-2,axis=0)).astype(float)-(rk.le(2)).astype(float)).where(n>=5,0)/2; w=w.where(pd.Series(fi.to_numpy(),I),np.nan).ffill().fillna(0); g=(w.shift(1)*X.fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1)*F1*f; return panier([g.where(g.ne(0).cumsum()>0)])-0
    L['D. Obligations : fort portage contre faible portage']=lambda f:croise(Y10-CT,f); L['D. Obligations : momentum 12 mois entre pays']=lambda f:croise(X.rolling(252).sum(),f)
    PA={'CA':'^GSPTSE','AU':'^AXJO','DE':'^GDAXI','GB':'^FTSE','JP':'^N225'}
    def eq(p,f,k=.5): a=rn[PA[p]]; b=L10[p]; w=reeq_l(a,b)*k; return (w*(a.fillna(0)-b.fillna(0))-w.diff().abs().fillna(0)*2*F1*f).where(a.notna()&b.notna(),0)
    EQ={}
    def eqc(p,f): return EQ.setdefault((p,f),eq(p,f))
    L['E. PANIER rééquilibrage des fonds, 5 pays']=lambda f:panier([eqc(p,f) for p in N5])
    for p in N5: L[f'E. rééquilibrage {p}']=lambda f,p=p:panier([eqc(p,f)])
    s=R.SPY-cash; Fz=lambda t,b='SPY':(rn[t]-rn[b]).where(rn[t].notna()&rn[b].notna()); kw=dict(pret=.01,roul=0.)
    L['F. PANIER momentum, qualité, valeur, rachats contre S&P']=lambda f:panier([pf(Fz(t),un,f,cap=2,**kw) for t in ('MTUM','QUAL','VLUE','PKW')])
    L['F. Momentum (MTUM) contre S&P']=lambda f:pf(Fz('MTUM'),un,f,cap=2,**kw); L['F. Momentum (SPMO) contre S&P']=lambda f:pf(Fz('SPMO'),un,f,cap=2,**kw); L['F. Qualité (QUAL) contre S&P']=lambda f:pf(Fz('QUAL'),un,f,cap=2,**kw); L['F. Trésorerie (COWZ) contre S&P']=lambda f:pf(Fz('COWZ'),un,f,cap=2,**kw)
    L['F. Calmes (SPLV) contre nerveuses (SPHB), tendance 12 mois']=lambda f:pf(Fz('SPLV','SPHB'),men(np.sign(Fz('SPLV','SPHB').rolling(252).sum())),f,**kw); L['F. Valeur contre croissance (RPV, RPG), tendance 12 mois']=lambda f:pf(Fz('RPV','RPG'),men(np.sign(Fz('RPV','RPG').rolling(252).sum())),f,**kw)
    tr={'MXN':('MXN=X','IR3TIB01MXM156N'),'ZAR':('ZAR=X','IR3TIB01ZAM156N'),'BRL':('BRL=X','IRSTCI01BRM156N'),'PLN':('PLN=X','IR3TIB01PLM156N'),'KRW':('KRW=X','IR3TIB01KRM156N')}; us=CT['US']
    def em(k): a,b=tr[k]; z=pd.to_numeric(pd.read_csv(f'/tmp/fut/{b}.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').dropna(); z.index=z.index+pd.DateOffset(months=1); z=z.reindex(z.index.union(I)).ffill().reindex(I); return (-rn[a]).clip(-.08,.08)+(z-us).shift(1)/100/252
    L['G. PANIER devises émergentes, toujours']=lambda f:panier([pf(em(k),un,f,cout=3*F1) for k in tr]); L['G. PANIER devises émergentes, hors stress du VIX']=lambda f:panier([pf(em(k),1-stress,f,cout=3*F1) for k in tr]); L['G. PANIER devises émergentes, tendance 12 mois']=lambda f:panier([pf(em(k),men(np.sign(em(k).rolling(252).sum())),f,cout=3*F1) for k in tr]); L['G. Peso mexicain, hors stress du VIX']=lambda f:pf(em('MXN'),1-stress,f,cout=3*F1)
    cv=(2*rn['VIXM']-rn['VIXY']-cash).where(rn['VIXM'].notna()); L['H. Courbe du VIX : lointain contre proche, hors stress']=lambda f:pf(cv,1-stress,f,cout=5*F1,pret=.04); L['H. Courbe du VIX : lointain contre proche, toujours']=lambda f:pf(cv,un,f,cout=5*F1,pret=.04)
    tom=((reste.shift(-1)==1)|(rang.shift(-1)<=3)).astype(float); L['I. Début de mois, S&P']=lambda f:pf(s,tom,f); L['I. Début de mois, émergents (EEM)']=lambda f:pf((R.EEM if 'EEM' in R else C['EEM'].pct_change(fill_method=None))-cash,tom,f)
    d1=pd.Series(I,I); v3=d1.map(lambda d:pd.Timestamp(d.year,d.month,1)+pd.offsets.WeekOfMonth(week=2,weekday=4) if not (pd.Timestamp(d.year,d.month,1).weekday()==4 and False) else d); sem=((v3-d1).dt.days.between(0,4)).astype(float).shift(-1).fillna(0); L['I. Semaine des options, S&P']=lambda f:pf(s,sem,f)
    if FOMC is not None:
        pos=np.searchsorted(I.to_numpy(),FOMC.to_numpy()); j=np.full(len(I),999)
        for q_ in pos[pos<len(I)]:
            for k in range(-1,40):
                if 0<=q_+k<len(I): j[q_+k]=k
        pair=pd.Series(np.isin(j,[-1,0,1,2,3,9,10,11,12,13,19,20,21,22,23,29,30,31,32,33]).astype(float),I).shift(-1).fillna(0); L['I. Semaines paires du cycle Fed, S&P']=lambda f:pf(s,pair,f)
    for t,n in (('GLD','or'),('SLV','argent'),('TLT','Trésor long'),('USO','pétrole')):
        def nuit(f,t=t): y=ON[t].where(ON[t].abs()<.2); v=y.rolling(63,min_periods=40).std()*252**.5; w=(.05/v).clip(upper=3).shift(1); return (w*y-2*w*F1*f).fillna(0)
        L[f'J. {n} : la nuit seulement']=nuit
    def orj(f): y=(ON['GLD']-DJ['GLD']).where(ON['GLD'].abs()<.2); v=y.rolling(63,min_periods=40).std()*252**.5; w=(.05/v).clip(upper=3).shift(1); return (w*y-4*w*F1*f).fillna(0)
    L['J. or : acheté la nuit, vendu le jour']=orj
    SE=[t for t in ('XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY') if t in R]
    def sec(f): X_=R[SE]; sc=(1+X_.fillna(0)).cumprod(); sc=sc.shift(21)/sc.shift(252)-1; rk=sc.rank(axis=1); w=((rk>len(SE)-3).astype(float)-(rk<=3).astype(float))/3; w=w.where(pd.Series(fi.to_numpy(),I),np.nan).ffill().fillna(0); g=(w.shift(1)*X_.fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1)*F1*f-.01/252*f; return panier([g])
    L['K. 3 secteurs forts contre 3 faibles (12-1 mois)']=sec
    return L
try:
    from macro import FOMC as _F; FOMC=pd.DatetimeIndex(pd.to_datetime(_F))
except Exception as e: FOMC=None
def juge1(n,g,g2_,v=True):
    s=g['2011':]; a=s[s.ne(0).cumsum()>0]; z=add(BB+g,fut); q=[m(z[p:k]) for p,k in P]; d=[100*(q[k][0]-B1[k][0]) for k in range(3)]; S_=[sh(g[p:k][g[p:k].ne(0).cumsum()>0]) if g[p:k].abs().sum()>0 else float('nan') for p,k in P[1:]]; f2=100*(m(add(BB+g2_,fut)['2011':])[0]-B1[0][0]); av=g[:'2010']; av=av[av.ne(0).cumsum()>0]
    ok=d[0]>=1 and min(d[1:])>0 and 100*(q[0][2]-B1[0][2])>=-.5 and f2>0 and min(S_)>.2 and len(a)>2000
    if v: print(f"{n:58s} seule {a.mean()*25200:+.1f} S [{S_[0]:+.2f} {S_[1]:+.2f}] av.2011 {sh(av) if len(av)>250 else float('nan'):+.2f} corr {s.corr(Z0['2011':]):+.2f} | robot {q[0][0]:+.1%} ({d[0]:+.1f} ; {d[1]:+.1f} {d[2]:+.1f}) perte {q[0][2]:.1%} x2 {f2:+.1f} {'<<< RETENUE' if ok else ''}",flush=True)
    return ok,d,S_
if __name__=="__main__":
    print('référence',[f"{q[0]:+.1%} {q[2]:.1%} S {q[1]:.2f}" for q in B1],'| dates Fed',None if FOMC is None else len(FOMC)); L=regles(); print(len(L),'règles')
    for n,h in L.items():
        try: juge1(n,h(1),h(2))
        except Exception as e: print(n,'ERREUR',type(e).__name__,str(e)[:160])
