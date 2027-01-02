from outils import *
ex=lambda x: x-CASH
S10=dict(cible=.10)
def beta(a,b,n): return (a.rolling(n,min_periods=60).cov(b)/b.rolling(n,min_periods=60).var()).shift(1)
xS=xr(["SPY"]).SPY; md=M*100+J
# G1
FX=["FXE","FXY","FXB","FXF","FXC","FXA"]; Pfx=px(FX); Xfx=Pfx.pct_change(fill_method=None); mf=mtd(Pfx)
juger("G01 réserves de change, poids fixes",lambda f: panier([poche(ex(Xfx[c]),fige(-np.sign(mf[c]),6),f) for c in FX]))
# G2
L=["GLD","DBC","VNQ","EFA","EEM","IWM","HYG"]; PL=px(L); XL=PL.pct_change(fill_method=None); z=mtd(PL)/XL.rolling(63).std()
s=-np.sign(z.sub(z.median(axis=1),axis=0))
juger("G02 multi-actifs à poids fixes",lambda f: panier([poche(ex(XL[c]),fige(s[c],6),f,cout=2e-4) for c in L]))
# G3
L21="XLB XLE XLF XLI XLK XLP XLU XLV XLY SMH IBB IYT IYR IGV OIH XHB XRT KRE XME GDX".split(); P21=px(L21); X21=P21.pct_change(fill_method=None)
V3=[]
for a in range(1999,2027):
    for m in (3,6,9,12):
        v=pd.Timestamp(a,m,1); v+=pd.Timedelta(days=(4-v.dayofweek)%7+14)
        if v<=I[-1]: V3.append(I.searchsorted(v,side="right")-1)
y3=pd.Series(np.nan,I); p3=pd.Series(0.,I)
for a,b in zip(V3,V3[1:]):
    r=(P21.iloc[b-5]/P21.iloc[a]-1).dropna()
    if len(r)<12: continue
    bas,haut=r.nsmallest(5).index,r.nlargest(5).index
    y3.iloc[a+1:b+1]=(X21[bas].mean(axis=1)-X21[haut].mean(axis=1)).iloc[a+1:b+1]; p3.iloc[b-4:b+1]=1
juger("G03 indices équipondérés, 3e vendredi",lambda f: poche(y3,demain(p3),f,cout=3e-4,pret=.01,**S10))
# G4
L4=["PCEF","PFF","AMLP","BIZD","IWC","GDXJ"]; X4=xr(L4); p4=(((M==12)&(RESTE<=8))|(M==1)).astype(float)
res={c: ex(X4[c])-beta(X4[c],xS,126)*ex(xS) for c in L4}
juger("G04 actifs des particuliers, rebond de janvier",lambda f: moy([poche(res[c],demain(p4),f,cible=.10*6**.5,cout=5e-4,pret=.01) for c in L4]))
# G5
ce=xr(["NVG","NEA","NAD","NZF","MYI","VKQ","NXP","IQI","MQY","VMO"]).mean(axis=1); mub=xr(["MUB"]).MUB
y5=ex(ce)-beta(ce,mub,252)*ex(mub); S5=y5.rolling(63).sum(); z5=(S5/S5.rolling(252,min_periods=126).std()).to_numpy()
h=np.zeros(len(I)); e=0.
for t in range(len(I)):
    if z5[t]<-1: e=1.
    elif not z5[t]<=0: e=0.
    h[t]=e
s5=pd.Series(h,I); print("G5 part du temps investi depuis 2011 :",round(s5["2011":].mean(),2))
juger("G05 fonds fermés municipaux après la panique",lambda f: poche(y5,s5,f,cout=1e-3,pret=.01))
# G6
B=xr(["LQD","IEF"]); y6=ex(B.LQD)-beta(B.LQD,B.IEF,126)*ex(B.IEF); p6=(M.isin([1,5])&(RANG<=10)).astype(float)
for a in range(1999,2027):
    v=pd.Timestamp(a,9,1); v+=pd.Timedelta(days=(0-v.dayofweek)%7+1); k=I.searchsorted(v); p6.iloc[k:k+10]=1
juger("G06 vagues d'émissions d'entreprises",lambda f: poche(y6,-demain(p6),f,cout=2e-4,pret=.01,**S10))
# G7
X7=xr(["EWY","EPI","EWU","EZA","EEM","EFA"]); R_=pd.Series(0.,I); pos={c:R_.copy() for c in ("EWY","EPI","EWU","EZA")}
pos["EWY"]+=-((M==12)&(RESTE<=10)&(RESTE>=4)).astype(float)+(((M==12)&(RESTE<=2))|((M==1)&(RANG<=10))).astype(float)
pos["EPI"]+=-((M==3)&(RESTE<=10)).astype(float)+((M==4)&(RANG<=15)).astype(float)
pos["EZA"]+=-((M==2)&(RESTE<=10)).astype(float)+((M==3)&(RANG<=15)).astype(float)
for a in range(1999,2027):
    k=I.searchsorted(pd.Timestamp(a,4,5),side="right"); pos["EWU"].iloc[k-10:k]=-1; pos["EWU"].iloc[k:k+15]=1
ref={"EWY":"EEM","EPI":"EEM","EZA":"EEM","EWU":"EFA"}
juger("G07 fins d'année fiscale étrangères",lambda f: moy([poche(X7[c]-X7[ref[c]],demain(pos[c]),f,cible=.20,cout=3e-4,pret=.01) for c in pos]))
# G8
ief=B.IEF; r5=ief.rolling(5).sum(); n5=ief.rolling(63).std().shift(5)*5**.5; d8=np.sign(r5)*(r5.abs()>1.5*n5)
s8=d8.where(d8!=0).ffill(limit=4).fillna(0)
juger("G08 convexité des prêts immobiliers",lambda f: poche(ex(ief),s8,f))
# G9
X9=xr(["IITB.MI","MTD.PA"])
juger("G09 fin de mois Italie et zone euro",lambda f: panier([poche(ex(X9[c]),DERNIERES(5),f,cout=2e-4) for c in X9]))
