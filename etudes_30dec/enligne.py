"""Stratégies trouvées en ligne et jamais testées ici (2 janv. 2027). Règles des articles, fixées AVANT les résultats, aucun réglage. Référence = version en ligne (zone au VWAP, VIXY filtré à 50 j).
RETENUE si : +1 point/an au moins, gain sur 2011-18 ET 2019-26, perte max pas pire de plus de 0,5 point, et encore un gain avec frais doublés."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from pertes2 import *
sys.stdout=_o
SPDR=["XLB","XLC","XLE","XLF","XLI","XLK","XLP","XLRE","XLU","XLV","XLY","XBI","XHB","XME","XOP","XPH","XRT","XSD","XTL","XTN","XAR","XES","XHE","XHS","XSW","KRE","KBE","KCE","KIE","XNTK","XITK"]
AUT=["LQD","UUP","FXY","SVXY","VNQ","DBC","EFA","EEM","IWM","TLT","USO","SLV"]
dd0=yf.download(SPDR+AUT,start="2005-01-01",auto_adjust=True,progress=False); CX=dd0["Close"].reindex(I); OX=dd0["Open"].reindex(I); RXX=CX.pct_change(fill_method=None); cash=bil.fillna(0); CR=.025/252
def tendance_ind(fr):
    """A Century of Profitable Industry Trends : entrée au-dessus de min(Donchian 20, Keltner 20), stop suiveur = max(Donchian 40, Keltner 40), taille 1,5 %/agitation/N, 200 % max. Longueurs et largeur (k=2) : mon choix, l'article gratuit ne les donne pas."""
    P_=CX[SPDR]; da=P_.diff().abs(); up=np.minimum(P_.rolling(20).max(),P_.ewm(span=20,min_periods=20).mean()+2.8*da.rolling(20).mean()); lo=np.maximum(P_.rolling(40).min(),P_.ewm(span=40,min_periods=40).mean()-2.8*da.rolling(40).mean())
    pv,uv,lv=P_.to_numpy(),up.shift(1).to_numpy(),lo.to_numpy(); pos=np.zeros(pv.shape); st=np.full(pv.shape[1],np.nan); on=np.zeros(pv.shape[1],bool)
    for a in range(1,len(pv)):
        x=pv[a]; sort=on&(x<=st); on&=~sort; entre=~on&~sort&(x>=uv[a]); st=np.where(entre,lv[a],np.where(on,np.fmax(st,lv[a]),np.nan)); on|=entre; pos[a]=on
    w=pd.DataFrame(pos,I,SPDR)*(.015/RXX[SPDR].rolling(14).std()).clip(upper=3); w=w.div(P_.notna().sum(axis=1).clip(lower=1),axis=0).fillna(0); w=w.mul((2/w.sum(axis=1)).clip(upper=1),axis=0)
    q=w.shift(1).fillna(0); return (q*RXX[SPDR].fillna(0)).sum(axis=1)-q.sum(axis=1)*cash-w.diff().abs().sum(axis=1).fillna(0)*fr,w.sum(axis=1)      # gain au-delà du cash
def mens(s): m_=pd.Series(I.to_period('M')!=pd.Series(I.to_period('M')).shift(-1).to_numpy(),I); return s.where(m_).ffill().fillna(0)
def em_us(fr): x=(CX.EEM/S); s=mens(np.sign(sum(np.sign(x/x.shift(n)-1) for n in (126,189,252)))*.3); q=s.shift(1).fillna(0); return q*(RXX.EEM.fillna(0)-R.SPY)-.6*(q!=0)*.005/252-s.diff().abs().fillna(0)*2*fr,(2*s.abs())
def deux_ans(fr): x=C.SHY/(1+cash).cumprod(); s=mens((np.sign(x/x.shift(189)-1)+np.sign(x/x.shift(252)-1))/2*3); q=s.shift(1).fillna(0); return q*(R.SHY.fillna(0)-cash)-s.diff().abs().fillna(0)*fr/5,0*s
def nuit_sect(fr):
    sec=[x for x in SPDR if x.startswith('XL')]; n=(OX[sec]/CX[sec].shift(1)-1); n=n.where(n.abs()<.2,0); sel=(n>0).astype(float); sel=sel.div(sel.sum(axis=1).clip(lower=1),axis=0)*.5; q=sel.shift(1).fillna(0); return (q*n.fillna(0)).sum(axis=1)-2*q.sum(axis=1)*fr*.4-q.sum(axis=1)*CR,sel.sum(axis=1)
def vol_edge(fr): hv=R.SPY.rolling(10).std()*252**.5*100; s=((C["^VIX"]-hv>0)&(C["^VIX"]<C["^VIX3M"])).astype(float)*.2; q=s.shift(1).fillna(0); return q*(RXX.SVXY.fillna(0)-cash)-q*CR-s.diff().abs().fillna(0)*fr,2*s
def croise_(fr):
    U13=["SPY","QQQ","IWM","EFA","EEM","VNQ","TLT","IEF","LQD","GLD","DBC","UUP","FXY"]; P_=pd.concat([C[x] if x in ("SPY","QQQ","IEF","GLD") else CX[x] for x in U13],axis=1,keys=U13); R_=P_.pct_change(fill_method=None); mo=P_.pct_change(252,fill_method=None)
    z=lambda n:(R_.sub(R_.rolling(n).mean())/R_.rolling(n).std()).mean(axis=1).rolling(n).var(); fav=(z(20)<z(250)); W_=pd.DataFrame(0.,I,U13)
    fin=I.to_period('M')!=pd.Series(I.to_period('M')).shift(-1).to_numpy()
    for j in I[fin]:
        x=mo.loc[j].dropna()
        if len(x)>=10:
            W_.loc[j]=0; W_.loc[j,x.nlargest(4).index]=.1
            if fav.loc[j]: W_.loc[j,x.idxmin()]-=.1
    W_=W_.where(pd.Series(fin,I),np.nan,axis=0).ffill().fillna(0); q=W_.shift(1).fillna(0); return (q*R_.fillna(0)).sum(axis=1)-q.clip(lower=0).sum(axis=1)*(cash+CR)+q.clip(upper=0).sum(axis=1)*.005/252-W_.diff().abs().sum(axis=1).fillna(0)*fr,W_.abs().sum(axis=1)
G={"Tendance de 31 secteurs (Zarattini), en plus, 50 %":(tendance_ind,.5,.5),"Émergents contre US selon la tendance 6-12 mois, 30 %":(em_us,1,.5),"Momentum du Trésor 2 ans, futures x3":(deux_ans,1,0),
 "Secteurs la nuit, ceux qui montaient la nuit d'avant, 50 %":(nuit_sect,1,.5),"Volatility Edge : SVXY 20 % si prime de peur et VIX calme":(vol_edge,1,.5),"Momentum multi-actifs + vente du plus faible selon corrélation":(croise_,1,.5)}
def ligne(n,x,x2_):
    PP=(('2011','2026'),('2011','2018'),('2019','2026')); a=[m(REF[p:q]) for p,q in PP]; q_=[m(x[p:q]) for p,q in PP]; g=[100*(q_[k][0]-a[k][0]) for k in range(3)]; g2=100*(m(x2_['2011':])[0]-a[0][0]); k=egaliser(x,a[0][2]); z=m(echelle(x,k)['2011':])[0]
    print(f"{n:66s} {q_[0][0]:+.1%} ({g[0]:+.1f} ; {g[1]:+.1f} {g[2]:+.1f}) perte {q_[0][2]:.1%} S {q_[0][1]:.2f} | frais x2 {g2:+.1f} | à perte égale {z:+.1%} {'<<< RETENUE' if g[0]>=1 and g[1]>0 and g[2]>0 and g2>0 and 100*(q_[0][2]-a[0][2])>=-.5 else ''}",flush=True)
if __name__=="__main__":
    print(f"EN LIGNE {f(REF['2011':])}")
    for n,(fn,p,mg) in G.items():
        x=fn(5e-4); s=x[0]['2011':]; ok_=s[s!=0]; print(f"   seule : {s.mean()*25200:+.1f} pt/an au-delà du cash, S {s.mean()/s.std()*252**.5:.2f} [{s[:'2018'].mean()/s[:'2018'].std()*252**.5:.2f} ; {s['2019':].mean()/s['2019':].std()*252**.5:.2f}], corr robot {s.corr(REF['2011':]):+.2f}")
        ligne(n,*[J2(b=(bon[0]+p*y_[0].reindex(bon[0].index).fillna(0)-p*mg*2*CR*y_[1].shift(1).reindex(bon[0].index).fillna(0)*(fn is tendance_ind),bon[1]+p*mg*y_[1].reindex(bon[1].index).fillna(0))) for y_ in (x,fn(1e-3))])
    # secteurs tendance À LA PLACE de Dual Momentum (40 % du compte)
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3
    def dmr():
        w=pd.DataFrame(0.,I,list(bs.OFFENSIVE)+["IEF","BIL"]); fin=I.to_period('M')!=pd.Series(I.to_period('M')).shift(-1).to_numpy()
        for j in I[fin]:
            x=sc.loc[j]
            for a in x[bs.OFFENSIVE].dropna().nlargest(3).index: w.loc[j,a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"]+=1/3
        w=w.where(pd.Series(fin,I),np.nan,axis=0).ffill().fillna(0); return (w.shift(1).fillna(0)*R[w.columns].fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1).fillna(0)*5e-4
    dm=dmr()
    def rempl(fr): t_=tendance_ind(fr); return (bon[0]+.4*(t_[0]+cash-dm).reindex(bon[0].index).fillna(0),bon[1])
    ligne("Tendance de 31 secteurs À LA PLACE de Dual Momentum (40 %)",J2(b=rempl(5e-4)),J2(b=rempl(1e-3)))
    y_,dt=jouer(depuis='2000',b=bon,zexpo=ZR,vixy=vx50,det=True); so=dt.soir
    print("\nachat du soir, points par an :",{f"{a}-{b}":round(100*so[str(a):str(b)].sum()/(b-a+1),1) for a,b in ((2000,2006),(2007,2012),(2013,2020),(2021,2026))},"| par nuit tenue (pb)",{f"{a}-{b}":round(1e4*so[str(a):str(b)][so!=0].mean(),1) for a,b in ((2000,2006),(2007,2012),(2013,2020),(2021,2026))}); print({int(k):round(100*v,1) for k,v in so['2013':].groupby(so['2013':].index.year).sum().items()})
