"""Stratégies jamais testées ici (31 déc. 2026). Règles prises dans la littérature, fixées AVANT de voir les résultats, aucun réglage.
Chaque poche s'ajoute à la version en ligne, à crédit (BIL + 2,5 %), en prenant la marge (50 %, 75 % pour un ETF x3) à la zone et au soir.
RETENUE si : +1 point/an au moins sur l'ensemble et un gain sur CHACUNE des deux moitiés (2011-18, 2019-26), perte max pas pire de plus d'1 point, et encore un gain avec frais doublés.
"""
import sys,io as _io; sys.path.insert(0,'/tmp/etudes2'); _o=sys.stdout; sys.stdout=_io.StringIO()
from booster3 import *
sys.stdout=_o
D,F_='2011-01-03','2026-12-28'
T=["TLT","EWJ","EWG","EWU","EWA","EWC","EWH","EWZ","EWY","EWT","EWW","EWS","EWP","EWQ","EWI","EWL","EWD","INDA","MCHI","BTAL","MNA","^PUT","TAIL","SLV","USMV"]
d=yf.download(T,start="2009-01-01",auto_adjust=True,progress=False); X=d["Close"].reindex(I); XO=d["Open"].reindex(I); RX=X.pct_change(fill_method=None)
r=lambda t:(RX[t] if t in RX else R[t]).fillna(0)
num=pd.Series(range(len(I)),I); per=pd.Series(I,I).groupby(I.to_period('M')); rang=per.cumcount(); reste=per.transform('size')-1-rang; mois=I.to_period('M')
mtd=lambda P:P/P.groupby(mois).transform('first').where(False,1)  # inutile, gardé simple ci-dessous
deb_m=lambda P:P.shift(1).groupby(mois).transform('first'); perf_m=lambda P:P/deb_m(P)-1
FOMC="""2011: 0126 0315 0427 0622 0809 0921 1102 1213|2012: 0125 0313 0425 0620 0801 0913 1024 1212|2013: 0130 0320 0501 0619 0731 0918 1030 1218|2014: 0129 0319 0430 0618 0730 0917 1029 1217
2015: 0128 0318 0429 0617 0729 0917 1028 1216|2016: 0127 0316 0427 0615 0727 0921 1102 1214|2017: 0201 0315 0503 0614 0726 0920 1101 1213|2018: 0131 0321 0502 0613 0801 0926 1108 1219
2019: 0130 0320 0501 0619 0731 0918 1030 1211|2020: 0129 0429 0610 0729 0916 1105 1216|2021: 0127 0317 0428 0616 0728 0922 1103 1215|2022: 0126 0316 0504 0615 0727 0921 1102 1214
2023: 0201 0322 0503 0614 0726 0920 1101 1213|2024: 0131 0320 0501 0612 0731 0918 1107 1218|2025: 0129 0319 0507 0618 0730 0917 1029 1210|2026: 0128 0318 0429 0617 0729 0916 1028 1209"""
fomc=pd.DatetimeIndex([f"{l.split(':')[0].strip()}{x}" for b in FOMC.split('\n') for l in b.split('|') for x in l.split(':')[1].split()]); assert all(j in I for j in fomc if j<=I[-1])
demain=lambda s:s.shift(-1).fillna(False).astype(bool)      # signal connu d'avance (calendrier) : détenir demain
est=pd.Series(I.isin(fomc),I)
ferie=pd.Series([any((a+pd.Timedelta(days=k)).weekday()<5 for k in range(1,(b-a).days)) for a,b in zip(I[:-1],I[1:])]+[False],I)       # séance suivie d'un jour férié en semaine
spy,tlt=r("SPY"),r("TLT"); W=lambda c,p=.5:c.astype(float)*p
fm=(reste<=4)&(reste>=1)            # détenu les 4 dernières séances du mois
ecart=perf_m(C.SPY)-perf_m(X.TLT); sg=ecart.where(reste==4).groupby(mois).ffill()
lundi=pd.Series(I.weekday==0,I)&(C.SPY.pct_change()<0)
V_=C["^VIX"]; pic=(V_>1.2*V_.rolling(10).mean()); pic5=pic.rolling(5).max().fillna(0).astype(bool)&s200
def top(noms,px,n,look,p,plus_faible=False,sem=False):
    M_=sum(px[noms].pct_change(k,fill_method=None) for k in look)/len(look); fin=(reste==0) if not sem else pd.Series(I.isocalendar().week.values,I)!=pd.Series(I.isocalendar().week.values,I).shift(-1)
    rk=M_.rank(axis=1,ascending=plus_faible,method='first'); w=((rk<=n)&((M_>0)|plus_faible)).astype(float)/n*p; return w[fin.fillna(True).to_numpy().astype(bool)].reindex(I).ffill().fillna(0)
pays=[t for t in T if t.startswith('EW') or t in('INDA','MCHI')]; sect=[s for s in bs.OFFENSIVE if s.startswith('XL')]
def ls3():                         # vendre à découvert TQQQ et SQQQ à parts égales, remis à égalité chaque mois ; location 3 %/an chacun, produit de la vente rémunéré à 0
    w=pd.DataFrame(0.,I,["TQQQ","SQQQ"]); q=yf.download("SQQQ",start="2010-02-11",auto_adjust=True,progress=False,multi_level_index=False).Close.reindex(I).pct_change(fill_method=None).fillna(0); t=R.TQQQ.fillna(0); a=b=.125; out=[]
    for j in I:
        g=-(a*t[j]+b*q[j]); a*=1+t[j]; b*=1+q[j]; tot=1+g; a/=tot; b/=tot; f=0
        if reste[j]==0: f=(abs(a-.125)+abs(b-.125)); a=b=.125
        out.append((g-.03/252*.25,f))
    o=pd.DataFrame(out,I); return o[0].where(I>='2010-03-01',0),o[1]
def poche(w,rr,frais=5e-4,credit=True):
    if isinstance(w,pd.DataFrame): q=w.shift(1).fillna(0); g=(q*rr[w.columns].fillna(0)).sum(axis=1); n=q.sum(axis=1); t=w.diff().abs().sum(axis=1)
    else: q=w.shift(1).fillna(0); g=q*rr; n=q; t=w.diff().abs().fillna(0)
    return g-(n*(bil.fillna(0)+.025/252) if credit else 0)-t*frais,(w.sum(axis=1) if isinstance(w,pd.DataFrame) else w)
RR=pd.concat([R,RX[[c for c in RX if c not in R]]],axis=1); RR=RR.loc[:,~RR.columns.duplicated()]; PX=pd.concat([C,X[[c for c in X if c not in C]]],axis=1)
nuit_or=pd.Series(.5,I); gnuit=lambda f:(.5*(O.GLD/C.GLD.shift(1)-1).clip(-.1,.1).fillna(0)-.5*2*f-.5*(bil.fillna(0)+.025/252),nuit_or)
S_={
"Rééquilibrage de fin de mois : le perdant (S&P ou TLT), 4 séances":lambda f:(lambda a,b:(a[0]+b[0],a[1]+b[1]))(poche(W(demain(fm)&(sg<0)),spy,f),poche(W(demain(fm)&(sg>0)),tlt,f)),
"Obligations longues, 5 dernières séances du mois":lambda f:poche(W(demain(reste<=4)),tlt,f),
"Veille et jour de la Fed, S&P":lambda f:poche(W(demain(est)|est.shift(-2).fillna(False).astype(bool)),spy,f),
"Veille de jour férié, S&P":lambda f:poche(W(demain(ferie)),spy,f),
"Lundi en baisse : S&P jusqu'à mardi soir":lambda f:poche(W(lundi),spy,f),
"Pic du VIX en tendance haussière : S&P 5 jours":lambda f:poche(W(pic5),spy,f),
"3 pays les plus forts (6 et 12 mois), 25 %":lambda f:poche(top(pays,PX,3,(126,252),.25),RR,f),
"Rebond : 2 secteurs les plus faibles de la semaine, 30 %":lambda f:poche(top(sect,PX,2,(5,),.30,True,True),RR,f),
"Or la nuit seulement, 50 %":gnuit,
"Vendre TQQQ et SQQQ à la fois, 12,5 % chacun":lambda f:(lambda o:(o[0]-o[1]*f,pd.Series(.40,I)))(ls3()),
"Vente de puts S&P (indice PUT), 25 %":lambda f:poche(W(X["^PUT"].notna(),.25),r("^PUT"),f),
"Anti-bêta BTAL, 15 % permanent":lambda f:poche(W(X.BTAL.notna(),.15),r("BTAL"),f),
"Anti-bêta BTAL, 30 % si S&P sous sa moyenne 200 j":lambda f:poche(W(X.BTAL.notna()&~s200,.30),r("BTAL"),f),
"Arbitrage de fusions (MNA), 20 %":lambda f:poche(W(X.MNA.notna(),.20),r("MNA"),f),
}
JP=lambda p:jouer(b=((bon[0]+p[0].reindex(bon[0].index).fillna(0)),(bon[1]+.5*p[1].reindex(bon[1].index).fillna(0))),zexpo=ZR)
P=((D,F_),('2011','2018'),('2019','2026')); mr=[m(ref[a:b]) for a,b in P]; print('EN LIGNE',f"{mr[0][0]:+.1%} perte {mr[0][2]:.1%} S {mr[0][1]:.2f}")
if __name__=="__main__":
  for n,g in S_.items():
    p=g(5e-4); x=JP(p); x2=JP(g(1e-3)); q=[m(x[a:b]) for a,b in P]; q2=m(x2[D:F_]); s=p[0][D:F_]; h=[s[a:b].mean()*25200 for a,b in P]; t=s.mean()/s.std()*len(s)**.5; G=[100*(q[k][0]-mr[k][0]) for k in range(3)]; dp=100*(q[0][2]-mr[0][2])
    ok='<<< RETENUE' if G[0]>=1 and G[1]>0 and G[2]>0 and dp>=-1 and q2[0]>mr[0][0] else ''
    print(f"{n:66s} seule {h[0]:+5.1f} pt/an (t {t:+.1f}) [{h[1]:+.1f} {h[2]:+.1f}] | avec : {q[0][0]:+.1%} ({G[0]:+.1f}) perte {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} moitiés {G[1]:+.1f} {G[2]:+.1f} frais x2 {100*(q2[0]-mr[0][0]):+.1f} {ok}")
