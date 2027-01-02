from outils import *
import re,html
FX=["FXE","FXY","FXB","FXF","FXC","FXA"]
Pfx=px(FX); Xfx=Pfx.pct_change(fill_method=None)
SPY=px(["SPY"]).SPY; xS=SPY.pct_change(fill_method=None)
ex=lambda x: x-CASH
S10=dict(cible=.10)
def fx(sig,f): return panier([poche(ex(Xfx[c]),sig[c] if isinstance(sig,pd.DataFrame) else sig,f) for c in FX])

# 1
m=mtd(SPY); s1=fige(np.sign(m),4)
juger("F01 change fin de mois, sens des actions US",lambda f: fx(s1,f))
# 2
idx=px(["^STOXX50E","^N225","^FTSE","^SSMI","^GSPTSE","^AXJO","^GSPC"]); mi=mtd(idx)
rel=mi[["^STOXX50E","^N225","^FTSE","^SSMI","^GSPTSE","^AXJO"]].sub(mi["^GSPC"],axis=0); rel.columns=FX
sg=-np.sign(rel.shift(1)); s2=sg.apply(lambda c: fige(c,4))
juger("F02 change fin de mois, actions relatives",lambda f: fx(s2,f))
# 3
f1=(RESTE==1).to_numpy(); pos2=s2.shift(1)[f1].fillna(0)                  # position tenue à R-1
s3=-pos2.reindex(I).ffill(limit=2).fillna(0)          # R-1, S-1, S-2 -> investi S-1..S-3
juger("F03 retour du change, 3 premières séances",lambda f: fx(s3,f))
# 4
s4=fige(np.sign(m)*(m.abs()>.03),4)
juger("F04 change fin de mois, gain US > 3 %",lambda f: fx(s4,f))
# 5
SJ=SPY/Pfx.FXY; finq=FIN&M.isin([3,6,9,12]); bq=SJ.where(finq).ffill().shift(1)
s5=fige(np.sign(SJ/bq-1),6)*M.isin([3,6,9,12])
juger("F05 yen fin de trimestre, caisses japonaises",lambda f: poche(ex(Xfx.FXY),s5,f,**S10))
# 6
p6=((M.isin([3,9])&(RESTE<=10)).astype(float)-(M.isin([4,10])&(RANG<=15)).astype(float))
juger("F06 yen exercice japonais",lambda f: poche(ex(Xfx.FXY),demain(p6),f,**S10))
# 7
md=M*100+J
p7={"FXF":((md>=310)&(md<=430)),"FXE":(M==5),"FXY":((md>=615)&(md<=705))|((md>=1125)&(md<=1210))}
juger("F07 devises, saison des dividendes",lambda f: moy([poche(ex(Xfx[c]),-demain(p.astype(float)),f,cible=.10*3**.5) for c,p in p7.items()]))
# 8, 9 Banque de Norvège
t=open('nbd.html',encoding='utf8').read(); t=re.sub(r'(?s)<(script|style).*?</\1>',' ',t); x=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
x=x[x.find('Jan Feb Mar'):x.find('*Explanation')].replace('* Se annotasjon','').replace('× Lukk','').replace('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec','')
n=[int(v) for v in re.findall(r'-?\d+',x)]; A={}; i=0
while i<len(n):
    y=n[i]; i+=1; k=0
    while i<len(n) and k<12 and not (2000<=n[i]<=2026 and n[i]==y-1): A[pd.Period(f"{y}-{k+1:02d}")]=n[i]; i+=1; k+=1
A=pd.Series(A).sort_index(); A[pd.Period("2021-11")]=-1700               # annonce initiale supposée, révisée à 0 le 18 nov.
A.to_csv('norges.csv'); assert len(A)==12*27+1, len(A)
flux=-pd.Series(A.reindex(pd.PeriodIndex(I,freq="M")).to_numpy(),I)      # + = achats de couronnes
ns=fred("DEXSDUS")/fred("DEXNOUS"); xn=ns.pct_change(fill_method=None)   # couronnes suédoises par couronne norvégienne
juger("F08 Banque de Norvège, sens",lambda f: poche(xn,demain(np.sign(flux)),f))
Ad=A.diff(); dflux=-pd.Series(Ad.reindex(pd.PeriodIndex(I,freq="M")).to_numpy(),I).fillna(0)
juger("F09 Banque de Norvège, changement",lambda f: poche(xn,demain(np.sign(dflux)),f))
# 10
C={"AU":("STW.AX","IAF.AX"),"UK":("ISF.L","IGLT.L"),"EU":("EXW1.DE","EXX6.DE"),"CH":("CSSMI.SW","CSBGC0.SW")}
P10=px([a for c in C.values() for a in c]); X10=P10.pct_change(fill_method=None); m10=mtd(P10)
def f10(f):
    g=[]
    for a,b in C.values():
        s=fige(np.sign(m10[a]-m10[b]),6); g+=[poche(ex(X10[a]),-s,f,cout=3e-4),poche(ex(X10[b]),s,f,cout=3e-4)]
    return panier(g)
juger("F10 rééquilibrage 60/40 hors Amérique",f10)
# 11
W=px(["EFA","EEM"]); XW=W.pct_change(fill_method=None); mW=mtd(W)
juger("F11 rééquilibrage entre régions",lambda f: panier([poche(XW[c]-xS,fige(np.sign(m-mW[c]),6),f) for c in W]))
# 12
ewj=xr(["EWJ"]).EWJ; p12=(M.isin([3,9])&(RESTE<=7)&(RESTE>=3)).astype(float)-((M==7)&(J<=10)).astype(float)
juger("F12 fonds indiciels japonais",lambda f: poche(ewj-XW.EFA,demain(p12),f,cout=3e-4,pret=.01,**S10))
# 13
Q=xr(["USL","USO","UNL","UNG","USCI","GSG"])
juger("F13 changement d'échéance des indices",lambda f: panier([poche(Q[a]-Q[b],demain((RANG<=9).astype(float)),f,cout=3e-4,pret=.01) for a,b in (("USL","USO"),("UNL","UNG"),("USCI","GSG"))]))
# 14
K=["GLD","SLV","USO","UNG","CORN","WEAT","SOYB","CPER","CANE","DBB"]; PK=px(K); XK=PK.pct_change(fill_method=None)
fa=FIN&(M==12); YE=PK[fa.to_numpy()]; ra=YE.pct_change(fill_method=None); sa=-np.sign(ra.sub(ra.median(axis=1),axis=0))
s14=sa.reindex(I).ffill(limit=8).fillna(0)
juger("F14 repondération de janvier BCOM/GSCI",lambda f: moy([poche(ex(XK[c]),s14[c],f,cible=.10*10**.5,cout=3e-4,pret=.01) for c in K]))
# 15
s15=(xS.rolling(16).std()/xS.rolling(21).std()<.85).astype(float)
juger("F15 volatilité cible, gros jour sorti",lambda f: poche(ex(xS),s15,f,**S10))
# 16
B=xr(["MUB","IEF","TLT"]); p16=(((md>=601)&(md<=731))|(md>=1215)|(md<=131)).astype(float)-((md>=301)&(md<=415)).astype(float)
juger("F16 municipales, saison",lambda f: poche(ex(B.MUB)-.6*ex(B.IEF),demain(p16),f,cout=3e-4,pret=.01))
# 17
L17=["SPY","EFA","EEM","TLT","IEF","GLD","SLV","USO","DBA","FXE","FXY","HYG"]; P17=px(L17); X17=P17.pct_change(fill_method=None)
note=sum(np.sign(P17-P17.rolling(k).mean()) for k in (50,100,200))/3
s17=np.sign(note-note.shift(3)).fillna(0)
juger("F17 CTA, suite du flux",lambda f: panier([poche(ex(X17[c]),s17[c],f) for c in L17]))
# 18
L18=["SMH","GDX","UNG","XBI","XLF","IWM","QQQ","USO"]; X18=xr(L18)
s18=(-np.sign(X18)*(X18.abs()>2*X18.rolling(63).std().shift(1))).where(ANNEE>=2009,0).fillna(0)
juger("F18 ETF à levier, trop-plein du soir",lambda f: panier([poche(ex(X18[c]),s18[c],f,cout=2e-4) for c in L18]))
# 19
D=pd.read_pickle('dividendes.pkl'); deb=dict(AAPL=2012.6,GILD=2015.4,AVGO=2011,V=2008.6,MA=2006.5,CSCO=2011.2,ORCL=2009.3,AMGN=2011.6,KMI=2011.2,PM=2008.3,ABBV=2013,SBUX=2010.3,CMCSA=2008.2,MSFT=2003.9,COST=2004.4,QCOM=2003.2,LIN=1999,AMT=2012,DOW=1999,TGT=1999)
vrai=D[D.pay>="2021-07"][["t","pay","mds"]]; typ=D.assign(m=D.pay.dt.month,j=D.pay.dt.day)
typ=typ[typ.pay>="2021-07"].groupby(["t","m"]).agg(j=("j","median"),mds=("mds","mean"),n=("j","size")).reset_index(); typ=typ[typ.n>=3]
E_=[(r.t,pd.Timestamp(y,int(r.m),1)+pd.Timedelta(days=min(int(r.j),28 if r.m==2 else 30)-1),r.mds) for y in range(1999,2022) for r in typ.itertuples() if y+(r.m-1)/12>=deb.get(r.t,0)]
E_=pd.DataFrame(E_,columns=["t","pay","mds"]); E_=E_[E_.pay<"2021-07"]
V=pd.concat([E_,vrai]); k=I.searchsorted(V.pay); V=V[k<len(I)]; flow=V.groupby(I[k[k<len(I)]]).mds.sum().reindex(I).fillna(0)
flow.to_pickle('flow.pkl'); gros=(flow>=flow.rolling(250).quantile(.8))&(flow>0)
print("jours de gros versements par an :",gros["2011":].groupby(ANNEE["2011":]).sum().to_dict())
juger("F19 dividendes versés, gros jours",lambda f: poche(ex(xS),demain(gros),f,**S10))
# 20
CE=["NVG","NEA","NAD","NZF","MYI","VKQ","NXP","IQI","MQY","VMO"]; ce=xr(CE).mean(axis=1)
p20=(((M==12)&(RESTE<=8))|(M==1)).astype(float)
juger("F20 fonds fermés municipaux, rebond de janvier",lambda f: poche(ce-B.MUB,demain(p20),f,cout=1e-3,pret=.01,**S10))
# 21
L21="XLB XLE XLF XLI XLK XLP XLU XLV XLY SMH IBB IYT IYR IGV OIH XHB XRT KRE XME GDX".split(); P21=px(L21); X21=P21.pct_change(fill_method=None)
PE=P21[(FIN&(M==12)).to_numpy()]; PO=P21[(FIN&(M==10)).to_numpy()]; y21=pd.Series(np.nan,I)
for d in PO.index:
    a=PE[PE.index<d]
    if not len(a): continue
    r=(PO.loc[d]/a.iloc[-1]-1).dropna()
    if len(r)<12: continue
    pire=r.nsmallest(5).index; z=(ANNEE==d.year).to_numpy(); y21[z]=X21.loc[z,pire].mean(axis=1)-X21.loc[z,r.index].mean(axis=1)
juger("F21 ventes fiscales des fonds, novembre",lambda f: poche(y21,demain((M==11).astype(float)),f,cout=3e-4,pret=.01,**S10))
# 22
ewa=xr(["EWA"]).EWA; p22=((M==7)&(RANG<=15)).astype(float)-((M==6)&(RESTE<=10)).astype(float)
juger("F22 fin d'exercice australien",lambda f: poche(ewa-XW.EFA,demain(p22),f,cout=3e-4,pret=.01,**S10))
# 23
R=xr(["IJR","IWM"]); juger("F23 reconstitution du Russell",lambda f: poche(R.IJR-R.IWM,demain(M.isin([6,7]).astype(float)),f,pret=.01,**S10))
# 24
mq=(M-1)%3+1; ouv=((mq==1)&(J>=25))|(mq==2)|((mq==3)&(J<=14))
juger("F24 fenêtre des rachats d'actions",lambda f: poche(ex(xS),demain(ouv*2.-1),f))
# 25
H=xr(["ANGL","HYG"]); juger("F25 anges déchus contre haut rendement",lambda f: poche(H.ANGL-H.HYG,pd.Series(1.,I),f,cout=3e-4,pret=.01))
