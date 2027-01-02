"""Troisième série jamais testée (2 janv. 2027). Règles et critères écrits AVANT les résultats, mêmes critères et même référence que neuf4.py (robot + Canada).
M. Clôture près du plus bas ou du plus haut du jour (IBS < 0,2 ou > 0,8), tenu une séance : 18 pays, 9 secteurs, 4 indices US. N. ETF d'Asie : excès pendant la séance de New York, repris à l'ouverture suivante (Levy et Lieberman).
O. Secteurs et pays, momentum 1 mois et 6 mois. P. Services publics contre S&P sur 4 semaines : Trésor ou S&P (Gayed). Q. Pétrole en baisse sur un mois : acheter le S&P (Driesprong). R. Cuivre/or en baisse sur 3 mois : acheter le Trésor long.
S. Actions en baisse sur un mois : acheter les obligations de 6 pays. T. Courbe 2-5-10 ans US, écart extrême (z 1 an au-delà de 1) qui se referme. U. Écarts de taux à 10 ans entre pays, retour à la moyenne (z 60 séances au-delà de 1,5).
V. Devises : retournement d'une semaine ; valeur (perdantes de 5 ans) ; dollar vendu en décembre et acheté en janvier. W. Or et Trésor long la veille de la Fed. X. Fin de mois sur le Trésor 5 ans (suite de neuf5, suspect). Y. Facteurs US : momentum des 6 ETF factoriels."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf4 import *; import nouvelles as NV_
sys.stdout=_o
OH=pd.read_pickle('/tmp/fut/ohlc.pkl').reindex(I); Op,Hi,Lo,Cl=(OH[k] for k in ('Open','High','Low','Close')); Rt=Cl.pct_change(fill_method=None); Rt=Rt.where(Rt.abs()<.4); IBS=((Cl-Lo)/(Hi-Lo).replace(0,np.nan))
PY=['EWJ','EWH','EWT','EWY','EWS','EWA','FXI','EWG','EWU','EWQ','EWC','EWW','EWZ','EWL','EWP','EWI','EWN','EWD']; SC=['XLB','XLE','XLF','XLI','XLK','XLP','XLU','XLV','XLY']; US_=['SPY','QQQ','IWM','DIA']
def regles3():
    L={}; s=R.SPY-cash
    def ibs(T,f,c):
        w=((IBS[T]<.2).astype(float)-(IBS[T]>.8).astype(float)).where(Rt[T].notna(),0); w=w.div(len(T)/2); g=(w.shift(1)*Rt[T].fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1)*c*F1*f-w.shift(1).clip(upper=0).abs().sum(axis=1)*.01/252*f; return panier([g.where(g.ne(0).cumsum()>0)])
    L['M. IBS, 18 pays']=lambda f:ibs(PY,f,2); L['M. IBS, 9 secteurs']=lambda f:ibs(SC,f,1); L['M. IBS, 4 indices US']=lambda f:ibs(US_,f,1)
    def asie(f):
        T=['EWJ','EWH','EWT','EWY','EWS','FXI']; j=(Cl[T]/Op[T]-1).sub(Cl.SPY/Op.SPY-1,axis=0)*0+(Cl[T]/Op[T]-1); sg=-np.sign(j).where(j.abs()>.005,0)/6; n=Op[T].shift(-1)/Cl[T]-1; n=n.where(n.abs()<.2); g=(sg*n.fillna(0)).sum(axis=1)-sg.abs().sum(axis=1)*4*F1*f; return panier([g.shift(1)])
    L['N. Asie : excès de la séance US, repris la nuit']=asie
    XS=Rt[SC]; XP=Rt[PY]
    for n,k in (('1 mois',21),('6 mois',126)): L[f'O. secteurs, momentum {n}']=lambda f,k=k:ls(XS,XS.rolling(k,min_periods=k-3).sum(),3,f); L[f'O. pays, momentum {n}']=lambda f,k=k:ls(XP,XP.rolling(k,min_periods=k-3).sum(),4,f,cout=2*F1)
    hebdo=pd.Series(pd.Series(I.isocalendar().week.to_numpy(),I)!=pd.Series(I.isocalendar().week.to_numpy(),I).shift(-1),I); sem_=lambda z:z.where(hebdo).ffill().fillna(0)
    ut=sem_(((Rt.XLU-Rt.SPY).rolling(20).sum()>0).astype(float)); L['P. Services publics forts : Trésor long, sinon S&P']=lambda f:pf(R.TLT-cash,ut,f)+pf(s,1-ut,f); L['P. Services publics forts : vendre le S&P, sinon l acheter']=lambda f:pf(s,1-2*ut,f)
    L['Q. pétrole en baisse sur un mois : S&P acheté, sinon vendu']=lambda f:pf(s,men(-np.sign(Rt.USO.rolling(21).sum())),f); L['R. cuivre/or en baisse sur 3 mois : Trésor long, sinon vendu']=lambda f:pf(R.TLT-cash,sem_(-np.sign((Rt.CPER-Rt.GLD).rolling(63).sum())),f)
    e1=men((R.SPY.fillna(0).rolling(21).sum()<0).astype(float)); L['S. actions en baisse sur un mois : obligations de 6 pays']=lambda f:panier([pf(L10[p],e1,f) for p in L10])
    Y5=pd.to_numeric(pd.read_csv('/tmp/stag/DGS5.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').dropna(); f5=futo(Y5,5,'US'); fly=f5-.5*(LC['US']*2.4+L10['US']*.55); lev_=(2*Y5-US2-US10).reindex(Y5.index.union(I)).ffill().reindex(I); z=(lev_-lev_.rolling(252).mean())/lev_.rolling(252).std(); L['T. courbe 2-5-10 ans US, écart extrême qui se referme']=lambda f:pf(fly,np.sign(z).where(z.abs()>1,0),f,cout=3*F1)
    pays_=list(L10)
    def ecarts(f):
        o=[]
        for i,a in enumerate(pays_):
            for b in pays_[i+1:]: e=(Y10[a]-Y10[b]); q=(e-e.rolling(60).mean())/e.rolling(60).std(); o.append(pf(L10[a]-L10[b],np.sign(q).where(q.abs()>1.5,0),f,cout=2*F1))
        return panier(o)
    L['U. écarts de taux à 10 ans entre 6 pays, retour à la moyenne']=ecarts
    FX=fx.copy(); L['V. devises : retournement d une semaine']=lambda f:panier([pf(FX[c],sem_(-np.sign(FX[c].rolling(5).sum())),f) for c in FX]); L['V. devises : perdantes de 5 ans contre gagnantes']=lambda f:ls(FX,FX.rolling(1260,min_periods=1200).sum(),2,f,pret=0.,sens=-1)
    dol=pd.Series(np.where(dem==12,1.,np.where(dem==1,-1.,0.)),I); L['V. dollar vendu en décembre, acheté en janvier']=lambda f:panier([pf(FX[c],dol,f) for c in FX])
    vf=pd.Series(I.isin(NV_.fomc),I).astype(float); jf=(vf.shift(-1).fillna(0)+vf.shift(-2).fillna(0)).clip(upper=1); L['W. or, veille et jour de Fed']=lambda f:pf(R.GLD-cash,jf,f); L['W. Trésor long, veille et jour de Fed']=lambda f:pf(R.TLT-cash,jf,f)
    iei=Rt.IEI.fillna(.5*(R.IEF.fillna(R.SHY)+R.SHY))-cash; fdm=(reste.shift(-1)<=5).astype(float); dbt=(rang.shift(-1)<=5).astype(float); L['X. Trésor 5 ans, fin de mois seulement']=lambda f:pf(iei*1.05,fdm,f); L['X. Trésor 5 ans, fin et début de mois']=lambda f:pf(iei*1.05,fdm-dbt,f)
    FA=rn[['MTUM','QUAL','USMV','VLUE','SIZE','SPHB']].sub(R.SPY,axis=0); L['Y. facteurs US, momentum 12 mois']=lambda f:ls(FA,FA.rolling(252,min_periods=240).sum(),2,f)
    return L
if __name__=="__main__":
    print('référence',[f"{q[0]:+.1%} {q[2]:.1%}" for q in B1]); L=regles3(); print(len(L),'règles')
    for n,h in L.items():
        try: juge1(n,h(1),h(2))
        except Exception as e: print(n,'ERREUR',type(e).__name__,str(e)[:160])
