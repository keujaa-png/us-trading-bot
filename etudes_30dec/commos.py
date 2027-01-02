"""Matières premières en fin de cycle (2 janv. 2027, idée de Jack : elles montent avant l'inflation et les hausses de la Fed). Règles écrites AVANT les résultats.
Même jury que classes.py : 5 % d'agitation, ajoutées à la version IBKR complète ; RETENUE si +1 pt/an, gain sur 2011-18 ET 2019-26, perte max pas pire de 0,5 pt, gain avec frais doublés, Sharpe seul > 0,2 sur chaque moitié.
Macro décalée à sa vraie date de publication (CPI : 15 du mois suivant, chômage : 9 du mois suivant, taux : lendemain). Avant 2006 : indice GSCI au comptant (sans le coût du renouvellement des contrats), donc indicatif."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from classes import *
sys.stdout=_o
import yfinance as yf,os
K='/tmp/macro/commos.pkl'
if not os.path.exists(K): yf.download(["DBC","GSG","DBA","DBB","DBE","USO","CPER","XME","GLD","XLE","SPY","^SPGSCI","^GSPC"],start="1984-01-01",auto_adjust=True,progress=False)['Close'].to_pickle(K)
Z=pd.read_pickle(K); Z.index=pd.to_datetime(Z.index).tz_localize(None)
J=Z.index                                   # calendrier long (1984-)
def lire(s): x=pd.read_csv(f'/tmp/macro/{s}.csv',index_col=0,parse_dates=True).iloc[:,0]; return pd.to_numeric(x,errors='coerce').dropna()
def dater(x,f): x=x.copy(); x.index=f(x.index); x=x[~x.index.duplicated(keep='last')]; return x.reindex(x.index.union(J)).ffill().reindex(J)
men=lambda j:(lambda i:i+pd.DateOffset(months=1,days=j-1)); jour=lambda i:i+pd.tseries.offsets.BDay(1)
cpi=lire('CPIAUCSL'); inf=100*(cpi/cpi.shift(12)-1); ur=lire('UNRATE'); tcu=lire('TCU'); ff=lire('FEDFUNDS')
INF=dater(inf,men(15)); INF6=dater(inf-inf.shift(6),men(15)); URB=dater((ur<=ur.rolling(24).min()+.3).astype(float),men(9)); TC=dater((tcu>tcu.rolling(60).mean()).astype(float),men(18)); FF=dater(ff,men(2)); FF6=dater(ff-ff.shift(6),men(2))
T2=dater(lire('DGS2'),jour); T1=dater(lire('DGS1'),jour); T3=dater(lire('DGS3MO'),jour); CO=dater(lire('T10Y3M'),jour); BE=dater(lire('T5YIE'),jour)
b=lambda s:s.astype(float)
SIG={"Fed en train de monter (taux +0,1 pt en 6 mois)":b(FF6>.10),"Le marché attend des hausses (1 an > Fed + 0,25 pt)":b(T1-FF>.25),"Taux 2 ans en hausse sur 6 mois":b(T2>T2.shift(126)),"Inflation qui accélère (6 mois)":b(INF6>0),
 "Inflation > 2,5 % et qui accélère":b((INF>2.5)&(INF6>0)),"Chômage au plus bas ET inflation qui accélère":b((URB>0)&(INF6>0)),"Usines tournent fort (5 ans) ET inflation accélère":b((TC>0)&(INF6>0)),
 "Courbe des taux plate (0 à 1 pt)":b((CO>0)&(CO<1)),"Inflation attendue (5 ans) en hausse 3 mois":b(BE>BE.shift(63)),"Fed au-dessus de l'inflation (restrictive)":b(FF>INF)}
v3=(SIG["Le marché attend des hausses (1 an > Fed + 0,25 pt)"]+SIG["Inflation qui accélère (6 mois)"]+b(URB>0)); SIG["Fin de cycle : 2 signes sur 3 (marché, inflation, chômage)"]=b(v3>=2); SIG["Fin de cycle : 3 signes sur 3"]=b(v3>=3)
tx=dater(lire('DGS3MO'),jour)/25200
RZ=Z.pct_change(fill_method=None); RZ=RZ.where(RZ.abs()<.3)
ex=lambda t:RZ[t]-tx
ACT={"Panier (DBC)":ex('DBC'),"Pétrole (USO)":ex('USO'),"Métaux (DBB)":ex('DBB'),"Énergie contre S&P (XLE-SPY)":RZ.XLE-RZ.SPY}
ALL=pd.Series(1.,J); s0=lambda y:sh(y.dropna())
if __name__=="__main__":
    print('référence',[f"{q[0]:+.1%} {q[2]:.1%} S {q[1]:.2f}" for q in B]); g=ex('^SPGSCI')
    print('\n=== 1. GSCI au comptant 1984-2026 : gain annuel au-delà du cash, signal allumé / éteint, et nombre de périodes')
    for n,s in SIG.items():
        h=s.shift(1); on,off=g[h>0],g[h==0]; k=[(a,e) for a,e in (('1984','2005'),('2006','2018'),('2019','2026'))]; ep=int(((h>0)&(h.shift(1)==0)).sum())
        print(f"{n:58s} allumé {on.mean()*25200:+6.1f} ({(h>0).mean():.0%} du temps, {ep} périodes) éteint {off.mean()*25200:+6.1f} | allumé par époque "+' '.join(f"{g[a:e][h[a:e]>0].mean()*25200:+6.1f}" for a,e in k)+f" | S&P allumé {(RZ['^GSPC']-tx)[h>0].mean()*25200:+.1f}")
    print('\n=== 2. Produits réels, ajoutés au robot IBKR')
    for a,y in ACT.items():
        y=y.reindex(I); print('--',a,'acheter et garder 2011-26 : Sharpe',round(sh(y['2011':].dropna()),2)); juge('   toujours',poche(y,un),poche(y,un,2)); juge('   tendance 3 mois seule',poche(y,td(y)),poche(y,td(y),2))
        for n,s in SIG.items(): s=s.reindex(I).fillna(0); juge('   '+n[:49],poche(y,s),poche(y,s,2))
        for n in ("Fin de cycle : 2 signes sur 3 (marché, inflation, chômage)","Inflation qui accélère (6 mois)","Le marché attend des hausses (1 an > Fed + 0,25 pt)"): s=SIG[n].reindex(I).fillna(0)*td(y); juge('   ET tendance : '+n[:34],poche(y,s),poche(y,s,2))
    print('\n=== 3. Signaux aujourd\'hui'); print({n[:44]:int(s.iloc[-1]) for n,s in SIG.items()}); print('inflation',round(INF.iloc[-1],2),'sur 6 mois',round(INF6.iloc[-1],2),'| Fed',FF.iloc[-1],'| 1 an',T1.iloc[-1],'| courbe',CO.iloc[-1],'| dernier CPI',cpi.index[-1].date())
