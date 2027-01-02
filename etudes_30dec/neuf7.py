"""Quatrième série (2 janv. 2027, « je suis sûr que t'en as encore d'autres »). Priorité à ce qui peut gagner quand le marché est calme, le point faible du robot. Règles et critères écrits AVANT les résultats, mêmes critères et même référence que neuf4.py (robot + Canada).
AA. Secteurs, cycle dans le mois (Quantpedia, août 2026) : momentum 12 mois le 1er jour, inverse les 2e et 3e, momentum de J-10 à J-5 avant la fin du mois ; même règle sur 18 pays.
AB. Jour de paie : S&P acheté du 15 au 16 du mois. AC. Or acheté le vendredi, vendu lundi et mardi. AD. Usure des ETF à levier : vendre à découvert les deux sens à la fois (TQQQ/SQQQ, SOXL/SOXS, YINN/YANG, NUGT/DUST, BOIL/KOLD, SPXL/SPXS), remis à égalité chaque semaine, emprunt des titres 6 %/an par jambe.
AE. Devises croisées qui reviennent (AUDNZD, EURGBP, NOKSEK, AUDCAD, z 60 j au-delà de 2). AF. Paires d'ETF qui reviennent (11 paires). AG. Élan croisé actions-obligations (Pitkäjärvi et al., 2020), 6 pays. AH. Condor de fer S&P (^CNDR), toujours et si VIX < VIX 3 mois ; vente de calls couverte (^BXM) contre S&P.
AI. Obligations catastrophe (SHRIX), CLO AAA (JAAA) contre bons du Trésor ; prêts aux PME (BIZD) et oléoducs (AMLP), tendance 12 mois. AJ. Asie, acheté la nuit et vendu le jour (Corée, Taïwan, Japon, Australie : ETF locaux, 2 pb par ordre). AK. Momentum US (MTUM) coupé si le S&P perd sur 2 ans.
AL. Retour à la moyenne dans le calme : S&P et Nasdaq, acheté après 3 baisses de suite, vendu après 3 hausses, seulement si VIX < 16. AM. Extrêmes de 5 jours sur 9 secteurs contre S&P, seulement si VIX < 16. AN. Écart secteurs à l'ouverture, refermé dans la journée."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf6 import *
sys.stdout=_o
Q=pd.read_pickle('/tmp/fut/neuf7.pkl'); Q=Q[Q.index.dayofweek<5]; qc=Q['Close'].reindex(Q.index.union(I)).ffill(limit=3).reindex(I); q=qc.pct_change(fill_method=None); q=q.where(q.abs()<.6); AS=pd.read_pickle('/tmp/fut/asie.pkl')
calme=pd.Series(np.where(VX.ffill().reindex(I)<16,1.,0.),I); jour=pd.Series(I.day,I); suiv=jour.shift(-1).fillna(1); dow=pd.Series(I.dayofweek,I).shift(-1).fillna(0); lun=pd.Series(pd.Series(I.isocalendar().week.to_numpy(),I)!=pd.Series(I.isocalendar().week.to_numpy(),I).shift(-1),I)
def regles4():
    L={}; s=R.SPY-cash; XS=Rt[SC]; XP=Rt[PY]
    def cycle(X,k,f,c=1):
        mo_=(1+X.fillna(0)).cumprod(); mo_=(mo_/mo_.shift(252)-1).where(X.notna()); rk=mo_.rank(axis=1); n=mo_.notna().sum(axis=1); w0=((rk.gt(n-k,axis=0)).astype(float)-(rk.le(k)).astype(float)).where(n>=2*k+2,0)/k
        rs,rg=reste.shift(-1),rang.shift(-1); sg=pd.Series(np.where(rg==1,1.,np.where(rg.isin([2,3]),-1.,np.where((rs>=5)&(rs<=10),1.,0.))),I); w=w0.mul(sg,axis=0); dw=w.diff().abs().sum(axis=1); g=(w.shift(1)*X.fillna(0)).sum(axis=1)-dw*c*F1*f; return panier([g.where(g.ne(0).cumsum()>0)])
    L['AA. secteurs, cycle dans le mois']=lambda f:cycle(XS,3,f); L['AA. pays, cycle dans le mois']=lambda f:cycle(XP,4,f,2)
    L['AB. jour de paie, S&P du 15 au 16']=lambda f:pf(s,((suiv>=16)&(jour<16)).astype(float),f); L['AC. or : vendredi acheté, lundi et mardi vendu']=lambda f:pf(R.GLD-cash,pd.Series(np.where(dow==4,1.,np.where(dow.isin([0,1]),-.5,0.)),I),f)
    def usure(a,b,f):   # vente à découvert des deux jambes, 0,5 chacune, laissées dériver une semaine
        ra,rb=q[a].fillna(0).to_numpy(),q[b].fillna(0).to_numpy(); ok=(q[a].notna()&q[b].notna()).to_numpy(); wa=wb=-.5; o=np.zeros(len(I)); z=lun.to_numpy()
        for t in range(len(I)):
            if not ok[t]: wa=wb=-.5; continue
            o[t]=wa*ra[t]+wb*rb[t]+2*.5*0-(abs(wa)+abs(wb))*.06/252*f+(abs(wa)+abs(wb))*cash.to_numpy()[t]; wa*=1+ra[t]; wb*=1+rb[t]
            if z[t]: o[t]-=(abs(wa+.5)+abs(wb+.5))*3*F1*f; wa=wb=-.5
        return pd.Series(o,I).where(pd.Series(ok,I))
    U=(('TQQQ','SQQQ'),('SOXL','SOXS'),('YINN','YANG'),('NUGT','DUST'),('BOIL','KOLD'),('SPXL','SPXS')); Uz={}
    def us_(a,b,f): return Uz.setdefault((a,b,f),usure(a,b,f))
    def dim(y,cible=.05,cap=.5): v=y.rolling(126,min_periods=60).std()*252**.5; return (men((cible/v.replace(0,np.nan)).clip(upper=cap)).shift(1)*y.fillna(0)).fillna(0)
    L['AD. PANIER usure des ETF à levier, 6 paires']=lambda f:panier([dim(us_(a,b,f)) for a,b in U]); L['AD. usure TQQQ et SQQQ']=lambda f:dim(us_('TQQQ','SQQQ',f)); L['AD. usure TQQQ et SQQQ, marché calme seulement']=lambda f:dim(us_('TQQQ','SQQQ',f))*calme.shift(1).fillna(0)
    def band(e,y,f,z0=2.,c=2,**k): lz=(e-e.rolling(60).mean())/e.rolling(60).std(); o=np.zeros(len(I)); p=0; a=lz.fillna(0).to_numpy()
    def bande(e,y,f,z0=2.,c=2.,**k):
        lz=((e-e.rolling(60).mean())/e.rolling(60).std()).fillna(0).to_numpy(); o=np.zeros(len(I)); p=0.
        for t,x in enumerate(lz):
            if p==0 and abs(x)>z0: p=-np.sign(x)
            elif p and x*p>=0: p=0.
            o[t]=p
        return pf(y,pd.Series(o,I),f,cout=c*F1,**k)
    CR=['AUDNZD=X','EURGBP=X','NOKSEK=X','AUDCAD=X']; L['AE. devises croisées, retour à la moyenne']=lambda f:panier([bande(np.log(qc[c]),q[c].where(q[c].abs()<.05),f,roul=0.) for c in CR])
    px={**{t:Rt[t] for t in Rt},**{t:q[t] for t in ('XOP','KBE','KRE','GDXJ','SMH','IYR','BNO')},'GDX':rk.GDX,'VNQ':r.VNQ,'SLV':rc.SLV}
    PA=(('EWA','EWC'),('EWG','EWQ'),('EWT','EWY'),('XLE','XOP'),('KBE','KRE'),('GDX','GDXJ'),('XLK','SMH'),('VNQ','IYR'),('GLD','SLV'),('USO','BNO'),('EWH','FXI'))
    L['AF. 11 paires d ETF, retour à la moyenne']=lambda f:panier([bande((np.log1p(px[a].fillna(0))-np.log1p(px[b].fillna(0))).cumsum(),(px[a]-px[b]).where(px[a].notna()&px[b].notna()),f,c=3,roul=0.,pret=.01) for a,b in PA])
    IX={'CA':'^GSPTSE','AU':'^AXJO','DE':'^GDAXI','JP':'^N225','GB':'^FTSE'}; EQ_={**{p:rn[t] for p,t in IX.items()},'US':R.SPY}; c12=lambda y:y.fillna(0).rolling(252,min_periods=240).sum()
    def xts(f):
        o=[]
        for p in EQ_: a=c12(EQ_[p]-CT[p]/25200); b=c12(L10[p]); o.append(pf(EQ_[p],men(((a>0)&(b>0)).astype(float)-((a<0)&(b<0)).astype(float)),f,cout=2*F1)); o.append(pf(L10[p],men(((b>0)&(a<0)).astype(float)-((b<0)&(a>0)).astype(float)),f))
        return panier(o)
    L['AG. élan croisé actions et obligations, 6 pays']=xts
    L['AH. condor de fer S&P, toujours']=lambda f:pf(x['^CNDR'],un,f,cap=2,roul=0.,cout=3*F1); L['AH. condor de fer S&P, si VIX < VIX 3 mois']=lambda f:pf(x['^CNDR'],1-stress,f,cap=2,roul=0.,cout=3*F1); L['AH. calls vendus : BXM contre 0,6 S&P']=lambda f:pf(x['^BXM']-.6*s,un,f,cap=2,roul=0.,pret=.005)
    L['AI. obligations catastrophe (SHRIX)']=lambda f:pf(q.SHRIX-cash,un,f,cap=.5,roul=0.,pret=.01); L['AI. CLO AAA (JAAA)']=lambda f:pf(q.JAAA-cash,un,f,cap=.5,roul=0.,pret=0.); t12=lambda y:men((y.rolling(252,min_periods=240).sum()>0).astype(float)); L['AI. prêts aux PME (BIZD), tendance']=lambda f:pf(q.BIZD-cash,t12(q.BIZD-cash),f,roul=0.,pret=.01); L['AI. oléoducs (AMLP), tendance']=lambda f:pf(q.AMLP-cash,t12(q.AMLP-cash),f,roul=0.,pret=.01)
    def nj(t,f,sens=(1,-1),c=2):
        o_,c_=AS['Open'][t],AS['Close'][t]; ok=(o_>0)&(c_>0); o_,c_=o_[ok],c_[ok]; n=(o_/c_.shift(1)-1); j=(c_/o_-1); n,j=n.where(n.abs()<.12,0),j.where(j.abs()<.12,0); g=sens[0]*n+sens[1]*j-(2*abs(sens[0]-sens[1]))*c*F1*f; v=g.rolling(63,min_periods=40).std()*252**.5; g=(g*(.05/v).clip(upper=2).shift(2)).fillna(0); return g.reindex(g.index.union(I)).cumsum().ffill().reindex(I).diff().fillna(0)
    TA=('069500.KS','0050.TW','1306.T','STW.AX'); L['AJ. PANIER Asie, nuit achetée et jour vendu']=lambda f:panier([nj(t,f) for t in TA]); L['AJ. PANIER Asie, nuit achetée seulement']=lambda f:panier([nj(t,f,(1,0)) for t in TA]); L['AJ. Corée, nuit achetée et jour vendu']=lambda f:nj('069500.KS',f)
    deux=(R.SPY.fillna(0).rolling(504).sum()>0).astype(float); L['AK. momentum US (MTUM) coupé si S&P en perte sur 2 ans']=lambda f:pf(rn.MTUM-R.SPY,men(deux),f,cap=2,roul=0.,pret=.01)
    def trois(y): a=(y<0).astype(float).rolling(3).sum()==3; b=(y>0).astype(float).rolling(3).sum()==3; return a.astype(float)-b.astype(float)
    L['AL. S&P, 3 baisses de suite puis rebond, VIX < 16']=lambda f:pf(s,trois(R.SPY)*calme,f); L['AL. Nasdaq, même règle']=lambda f:pf(R.QQQ-cash,trois(R.QQQ)*calme,f)
    def ext(f): h=XS.sub(R.SPY,axis=0).rolling(5).sum(); rkk=h.rank(axis=1); w=((rkk<=2).astype(float)-(rkk>7).astype(float))/2; w=w.mul(calme,axis=0); g=(w.shift(1)*XS.fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1)*F1*f-w.shift(1).abs().sum(axis=1)/2*.01/252*f; return panier([g.where(g.ne(0).cumsum()>0)])
    L['AM. 2 secteurs les plus battus en 5 jours contre les 2 plus forts, VIX < 16']=ext
    def ouv(f): gp=(Op[SC]/Cl[SC].shift(1)-1).sub(Op.SPY/Cl.SPY.shift(1)-1,axis=0); rkk=gp.rank(axis=1); w=((rkk<=2).astype(float)-(rkk>7).astype(float))/2; j=Cl[SC]/Op[SC]-1; g=(w*j.fillna(0)).sum(axis=1)-w.abs().sum(axis=1)*2*2*F1*f; return panier([g])
    L['AN. secteurs en écart à l ouverture, refermé le soir']=ouv
    return L
if __name__=="__main__":
    print('référence',[f"{u[0]:+.1%} {u[2]:.1%}" for u in B1]); L=regles4(); print(len(L),'règles'); cq=calme.shift(1).fillna(0)
    for n,h in L.items():
        try:
            g=h(1); juge1(n,g,h(2)); a=g['2011':]; print(f"{'':60s}marché calme : {a[cq['2011':]>0].mean()*25200:+.1f} pt/an, agité {a[cq['2011':]==0].mean()*25200:+.1f} ; 2016 {100*a['2016'].sum():+.1f}")
        except Exception as e: print(n,'ERREUR',type(e).__name__,str(e)[:200])
