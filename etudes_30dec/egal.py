"""Plus de gain à perte max égale (31 déc. 2026). Règles écrites AVANT les résultats.
Chaque idée est ajoutée à la version en ligne, puis TOUT le robot est grossi ou réduit (crédit BIL + 2,5 %) jusqu'à retrouver exactement la perte max d'aujourd'hui (14,0 % sur 2011-26). On compare alors le gain.
RETENUE si, à perte max égale : +1 point/an au moins, gain sur CHACUNE des moitiés (2011-18, 2019-26), moyenne des 5 pires baisses pas pire, et perte max 2000-2010 pas pire de plus de 2 points."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from macro import *
sys.stdout=_o
TX=bil.reindex(i).fillna(0)
def echelle(x,k): return x*k-(k-1)*(TX.reindex(x.index)+(.025/252 if k>1 else 0))
def pires(x,n=5):
    e_=(1+x).cumprod(); dd=e_/e_.cummax().clip(lower=1)-1; z=dd.copy(); o=[]
    for _ in range(n):
        b_=z.idxmin(); o.append(z.min()); a_=e_[:b_].idxmax(); r2=dd[b_:][dd[b_:]>=-1e-9].index; z[a_:(r2[0] if len(r2) else dd.index[-1])]=0
    return np.array(o)
def egaliser(x,cible=None):
    c=cible or m(ref['2011':])[2]; a,b=.3,3.
    for _ in range(40):
        k=(a+b)/2
        if m(echelle(x['2011':],k))[2]<c: b=k
        else: a=k
    return a
# --- 1. suivi de tendance multi-marchés, hausse ET baisse (1, 3 et 12 mois), hors actions américaines : décidé le vendredi, en place à la clôture suivante
NOMS=["TLT","IEF","GLD","SLV","DBC","USO","UUP","FXE","FXY","EEM","EFA"]
d_=yf.download(NOMS+["UGL","UST","TYD","DBMF"],start="1999-01-01",auto_adjust=True,progress=False).Close.reindex(I); rx=d_.pct_change(fill_method=None)
def tendance(noms,vol=.10,brut=None):
    """rend (gain au-delà du cash, montant brut). vol : agitation visée de la poche ; brut : montant total maximum (part du capital)."""
    P_=d_[noms]; r=rx[noms]; ex=r.sub(R.BIL.fillna(0),axis=0); s=sum(np.sign(P_/P_.shift(k)-1) for k in (21,63,252))/3; sg=ex.rolling(60,min_periods=50).std()*252**.5; w=(s/sg).where(s.notna()&sg.notna(),0); n_=(w!=0).sum(axis=1).clip(lower=1); w=w.div(n_,axis=0)
    sw=pd.Series(I.isocalendar().week.to_numpy(dtype=float),I); ven=(sw!=sw.shift(-1)).astype(bool); port=pd.Series({j:(ex.loc[:j,noms].tail(60).fillna(0)@w.loc[j]).std()*252**.5 for j in I[ven.to_numpy()]}).reindex(I); w=w.where(ven.to_numpy()[:,None]*np.ones(w.shape,bool)>0).mul(vol/port.clip(lower=.02),axis=0)
    if brut: w=w.mul((brut/w.abs().sum(axis=1)).clip(upper=1.),axis=0)
    w=w.ffill().fillna(0).shift(1).fillna(0); q=w.shift(1).fillna(0); lo,sh=q.clip(lower=0),q.clip(upper=0); return (lo*ex.fillna(0)).sum(axis=1)-lo.sum(axis=1)*.025/252*(1 if brut else 0)+(sh*(r.fillna(0) if brut else ex.fillna(0))).sum(axis=1)-sh.abs().sum(axis=1)*(.005/252 if brut else 0)-w.diff().abs().sum(axis=1).fillna(0)*(5e-4 if brut else 2e-4),w.abs().sum(axis=1)
sans=["TLT","IEF","GLD","SLV","DBC","USO","UUP","FXE","FXY"]
def poser(g,marge=.5): return JJ((bon[0]+g[0].reindex(bon[0].index).fillna(0),bon[1]+marge*g[1].reindex(bon[1].index).fillna(0)))
if __name__=="__main__":
    D={}
    tA,tF,tT=tendance(sans,.10,.6),tendance(sans,.10),tendance(NOMS,.10)
    for n,t_ in (('Alpaca (ETF, 60 % max)',tA),('futures',tF),('futures, avec actions étrangères',tT)): s=t_[0]['2011':]; print(f"suivi de tendance seul, {n:36s} {s.mean()*25200:+.1f} pt/an, agitation {s.std()*25200**.5*10**.5*1/10**.5 if False else s.std()*252**.5:.1%}, S {s.mean()/s.std()*252**.5:.2f} [{s[:'2018'].mean()/s[:'2018'].std()*252**.5:.2f} ; {s['2019':].mean()/s['2019':].std()*252**.5:.2f}], corr robot {s.corr(ref['2011':]):+.2f}, montant {t_[1]['2011':].mean():.1f}x")
    D['1a. Suivi de tendance multi-marchés, ETF Alpaca (60 % max)']=poser(tA); D['1b. Suivi de tendance, futures IBKR, risque 10 %']=poser(tF,0); D['1c. idem avec actions étrangères']=poser(tT,0); tF2=tendance(sans,.15); D['1d. Suivi de tendance, futures IBKR, risque 15 %']=poser(tF2,0)
    # --- 2. réserve à levier : or x2 et obligations x2 dans les mêmes 20 %
    g2=(2*R.GLD-R.BIL-.0095/252-.01/252); i2=(2*R.IEF-R.BIL-.0095/252-.01/252); r0,m0=b0; D['2. Réserve doublée par ETF x2 (or, obligations)']=JJ((.8*r0+.1*g2.reindex(r0.index).fillna(0)+.1*i2.reindex(r0.index).fillna(0),m0*.8+.2))
    # --- 3. taille du robot selon son état
    def taille(k): k=k.reindex(ref.index).shift(1).fillna(1.); return ref*k-(k-1).clip(lower=0)*(TX+.025/252)-(k-1).clip(upper=0)*TX-k.diff().abs().fillna(0)*1.2*5e-4
    v60=ref.rolling(60).std()*252**.5; v20=ref.rolling(20).std()*252**.5; vm=v60.expanding(252).median()
    D['3a. Taille selon agitation du robot (20 j), de 0,5x à 1,5x']=taille((vm/v20).clip(.5,1.5).round(1)); D['3b. Taille selon agitation du robot (60 j), de 0,5x à 1,5x']=taille((vm/v60).clip(.5,1.5).round(1))
    e_=(1+ref).cumprod(); dd=e_/e_.cummax()-1; D['3c. 1,3x près du plus haut, 0,7x après -5 %']=taille(pd.Series(np.where(dd>-.05,1.3,.7),ref.index)); D['3d. Kelly partiel : taille selon gain/risque sur 1 an']=taille((ref.rolling(252).mean()/ref.rolling(252).var()/(ref.expanding(504).mean()/ref.expanding(504).var())).clip(.5,1.5).round(1))
    # --- 4. répartition entre les 4 stratégies
    for a,b,c in ((.8,1.,1.),(1.,1.,1.5),(.8,1.25,1.25)): D[f'4. Base {a:g}x, zone {b:g}x, soir {c:g}x']=JJ((a*bon[0]+(1-a)*R.BIL.reindex(bon[0].index).fillna(0),a*bon[1]),zexpo=(ZR*b),sexpo=c)
    # --- 5. zone sans limite de marge (futures Nasdaq)
    D['5a. Zone en futures : plus de limite de marge']=JJ((bon[0],bon[1]*0+.0)); D['5b. idem + suivi de tendance futures 10 %']=JJ((bon[0]+tF[0].reindex(bon[0].index).fillna(0),bon[1]*0))
    D['5c. idem + suivi de tendance futures 15 %']=JJ((bon[0]+tF2[0].reindex(bon[0].index).fillna(0),bon[1]*0))
    # --- 6. liquidité nette, moyenne des 6 fenêtres (1 à 6 mois)
    lq=pd.concat([oui(liq>=liq.shift(w),liq.shift(w)) for w in (21,42,63,84,105,126)],axis=1).mean(axis=1); D['6. Liquidité nette, moyenne de 6 fenêtres']=JJ(res(V('liqm',taux=lambda a,j:U(a,j)*max(0.,1-.5*sum(not x.at[j] for x in (h,e))-.5*(1-round(lq.at[j]*3)/3))),GI(.2)))
    P=(('2011','2026'),('2011','2018'),('2019','2026')); r_=[m(ref[a:b]) for a,b in P]; r5=pires(ref['2011':]).mean(); r00=m(ref['2000':'2010'])[2]; print(f"\nEN LIGNE {r_[0][0]:+.1%} perte {r_[0][2]:.1%} S {r_[0][1]:.2f}, moyenne des 5 pires {r5:.1%}, 2000-10 perte {r00:.0%}\n{'':64s} tel quel              | à perte max égale")
    for n,x in D.items():
        k=egaliser(x); z=echelle(x,k); q=[m(z[a:b]) for a,b in P]; g=[100*(q[t][0]-r_[t][0]) for t in range(3)]; p5=pires(z['2011':]).mean(); q0=m(x['2011':]); z0=m(z['2000':'2010'])[2]; ok='<<< RETENUE' if g[0]>=1 and g[1]>0 and g[2]>0 and p5>=r5-1e-4 and z0>=r00-.02 else ''
        print(f"{n:64s} {q0[0]:+.1%} p {q0[2]:.1%} S {q0[1]:.2f} | taille {k:.2f}x : {q[0][0]:+.1%} ({g[0]:+.1f}) moitiés {g[1]:+.1f} {g[2]:+.1f} | 5 pires {p5:.1%} | 2000-10 p {z0:.0%} {ok}")
