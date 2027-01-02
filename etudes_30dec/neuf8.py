"""Cinquième série (2 janv. 2027). Règles écrites AVANT les résultats, mêmes critères que neuf4.py.
AO. Vendre des options quand le marché est calme (indices de la CBOE, frais d'exécution compris dans leurs règles) : condor de fer, papillon de fer, combo, puts hebdomadaires, puts sur petites valeurs, calls sur Nasdaq. Part d'actions retirée avec le passé (bêta 1 an). Allumé si VIX < VIX 3 mois ; variante VIX < 16.
AP. Panier automatique : chaque 1er janvier, garder parmi TOUTES les idées testées aujourd'hui celles qui ont eu un Sharpe > 0,3 sur tout leur passé (5 ans au moins), à parts égales, panier ramené à 5 % d'agitation. Choix fait sans connaître la suite : c'est la seule façon honnête de profiter d'un grand nombre d'essais. Variante sans les idées proches de ce qui est déjà en place (fin de mois, rééquilibrage)."""
import sys,io as _io,pickle,os
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf7 import *
sys.stdout=_o
def cb(s): d=pd.read_csv(f'/tmp/fut/cboe_{s}.csv'); d.index=pd.to_datetime(d.iloc[:,0],format='%m/%d/%Y'); y=pd.to_numeric(d.iloc[:,-1],errors='coerce').dropna(); return y.reindex(y.index.union(I)).ffill(limit=3).reindex(I).pct_change(fill_method=None)
def regles5():
    L={}; s=(R.SPY-cash).fillna(0)
    def nu(t): y=cb(t)-cash; b=(y.rolling(252,min_periods=120).cov(s)/s.rolling(252,min_periods=120).var()).shift(1).clip(-.5,1.5); return (y-b*s).where(b.notna())
    for t,n in (('CNDR','condor de fer'),('BFLY','papillon de fer'),('CMBO','combo put et call'),('WPUT','puts hebdomadaires'),('PUTR','puts sur petites valeurs'),('BXN','calls sur Nasdaq')):
        if os.path.getsize(f'/tmp/fut/cboe_{t}.csv')<5000: print('pas de données',t); continue
        y=nu(t); L[f'AO. {n}, hors stress']=lambda f,y=y:pf(y,1-stress,f,cap=1.5,roul=0.,pret=.01,cout=5*F1); L[f'AO. {n}, VIX < 16']=lambda f,y=y:pf(y,calme,f,cap=1.5,roul=0.,pret=.01,cout=5*F1)
    return L
if __name__=="__main__":
    print('référence',[f"{u[0]:+.1%} {u[2]:.1%}" for u in B1]); L=regles5(); cq=calme.shift(1).fillna(0)
    for n,h in L.items(): g=h(1); juge1(n,g,h(2)); a=g['2011':]; print(f"{'':60s}marché calme : {a[cq['2011':]>0].mean()*25200:+.1f} pt/an, agité {a[cq['2011':]==0].mean()*25200:+.1f} ; 2016 {100*a['2016'].sum():+.1f}")
    BB_,tout={},{}
    for R_ in (neuf.regles,regles2,regles3,regles4,lambda:L):
        for n,h in R_().items():
            try: tout[n]=(h(1).fillna(0),h(2).fillna(0))
            except Exception as e: print('sauté',n,type(e).__name__)
    pickle.dump(tout,open('/tmp/etudes2/tout.pkl','wb')); faux=('U.','AN.','N.'); print(len(tout),'idées en mémoire')
    def auto(garde,seuil=.3,mini=1260,f=0):
        G1=pd.DataFrame({n:v[0] for n,v in tout.items() if garde(n)}); Gf=pd.DataFrame({n:v[f] for n,v in tout.items() if garde(n)}); o=pd.Series(0.,I); nb={}
        for an in range(2008,2027):
            p=G1[:f'{an-1}-12-31']; act=p.ne(0).cumsum()>0; n=act.sum(); S_=p.where(act).mean()/p.where(act).std()*252**.5; ch=[k for k in G1 if n[k]>=mini and S_[k]>seuil]; nb[an]=len(ch)
            if not ch: continue
            b=Gf[ch].mean(axis=1); v=b[:f'{an-1}-12-31'].tail(504).std()*252**.5; o[str(an)]=b[str(an)]*min(.05/v,6)
        return o,nb,ch
    prets=('B.','X.','E.','A. réé','A. PANIER des 5')
    for nom,ga in (('toutes, même les fausses',lambda n:True),('sans les 3 fausses (prix non négociables)',lambda n:not n.startswith(faux)),('sans les fausses ni les proches de l existant',lambda n:not n.startswith(faux) and not (n.startswith(('X.','E. ré','E. PAN','A. réé','A. PANIER des','B. fin','B. PANIER fin'))))):
        for se in (.3,.5): o,nb,ch=auto(ga,se); o2,_,_=auto(ga,se,f=1); juge1(f'AP. panier automatique, {nom}, S > {se}',o,o2); print('     retenues par an',nb,'| marché calme %+.1f'%(o['2011':][cq['2011':]>0].mean()*25200),'2016 %+.1f'%(100*o['2016'].sum())); 
    print('choix 2026 du dernier panier :',ch)
