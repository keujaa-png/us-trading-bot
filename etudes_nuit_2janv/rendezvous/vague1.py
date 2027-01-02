from outils import *
sel=lambda g,jours: g.where(est(jours))                                            # gain seulement les jours d'événement
plein=~COURT
clos=lambda m,A,pA=0: R(m,T(A,pA),T("15:59")).where(plein)
# 1 pic du 3e vendredi
na,nv=nuit(SP,"09:30"); js=clos(SP,"09:30"); g=na-js; go("rdv01 pic du 3e vendredi",sel(g,V3),g,.048,FS,2)
# 2 VIX
x=na; y=R(SP,T("09:31"),T("12:00")); go("rdv02 reglement du VIX, contre",sel(-np.sign(x)*y,VX),y,.048,FS)
# 3 grands soirs : mouvement de la veille 15h30-15h59, gain 16h01 -> 10h
x=clos(SP,"15:30").shift(1); a3,v3=nuit(SP,"10:00",plusA=1); G=[d for d in V3 if d.month%3==0]+[seance_le(nieme(m,4,4)) for m in MOIS if m.month==6]+[seance_le(nieme(m,4,2)) for m in MOIS if m.month==11 and m.year>=2026]+[d for d in DERN if d.month in (2,5,8,11)]
G=pd.DatetimeIndex(G); G=G[G<=J[-1]]; lend=pd.DatetimeIndex([J[jj[d]+1] for d in G if jj[d]+1<len(J)])
g=pd.Series(np.where(x<0,a3,v3),J).where(x.notna()&x.ne(0)&a3.notna()); go("rdv03 grands soirs de cloture, contre",sel(g,lend),a3,.036,FS)
# 4, 5 pensions
P=prix(["SPY","IEF"]); r=P.pct_change(fill_method=None).fillna(0); mo=I.to_period("M"); c=(1+r).groupby(mo).cumprod()-1; ec=(c.SPY-c.IEF); ecv=ec.shift(1).where(~pd.Series(mo,I).ne(pd.Series(mo,I).shift(1)),0).reindex(J); sig=-np.sign(ecv)*(ecv.abs()>.01)
y=clos(SP,"15:00"); g=(sig*y).where(sig.ne(0)); go("rdv04 pensions, derniere heure du mois",sel(g,DERN),y,.035,FS)
s1=-sig.shift(1); nn,nvv=nuit(SP,"15:59",plusA=1); nn,nvv=nn.where(plein),nvv.where(plein); g=pd.Series(np.where(s1>0,nn,nvv),J).where(s1.ne(0)&s1.notna()); go("rdv05 pensions, le lendemain",sel(g,PREM),nn,.035,FS)
# 6 premiere seance du mois
y=R(SP,T("09:30"),T("12:00")); g=na-y; go("rdv06 premiere seance du mois",sel(g,PREM),g,.048,FS,2)
# 7 accrochage
px=S(SP.p(T("15:00"))).where(J>="2010-11-15",S(SP.p(T("15:00")))); pas=np.where(px<3000,25.,50.); k=np.round(px/pas)*pas; d=k/px-1
w=J.dayofweek; ech=pd.Series((w==4)|((w==2)&(J>="2016-03-02"))|((w==0)&(J>="2016-08-22"))|((w==1)&(J>="2022-04-19"))|((w==3)&(J>="2022-05-12"))|(J.isin(DERN)&(J>="2014-07-01")),J)
y=clos(SP,"15:01"); g=(np.sign(d)*y).where(ech&(d.abs()<.0025)&d.ne(0)); g[J<"2010-11-15"]=np.nan; go("rdv07 accrochage aux prix ronds",g,y,.2,FS)
# 8 desequilibres
A=R(SP,T("15:45"),T("15:47")); B=R(SP,T("15:50"),T("15:52")); av=J<"2019-04-01"; ya,yb=clos(SP,"15:48"),clos(SP,"15:53")
g=pd.Series(np.where(av,(np.sign(A)*ya).where(A.abs()>ET(A)),(np.sign(B)*yb).where(B.abs()>ET(B))),J); vol=pd.Series(np.where(av,ya,yb),J); go("rdv08 desequilibres de cloture suivis",g.where(plein),vol,.3,FS)
# 9 rachats 10b-18
q=(J.month-1)%3; ouv=((q==0)&(J.day>=25))|(q==1)|((q==2)&(J.day<=14)); y=R(SP,T("10:00"),T("15:49")).where(plein); go("rdv09 rachats permis 9h35-15h50",y*np.where(ouv,1,-1),y,1,FS)
# 10, 11 Fed
CONF=pd.DatetimeIndex([d for d in FOMC if d>=pd.Timestamp("2013-03-01") and (d.year>=2019 or d.month in (3,6,9,12))])
x=R(SP,T("13:59"),T("14:29")); y=clos(SP,"14:31"); go("rdv10 Fed, conference contre",sel(-np.sign(x)*y,CONF),y,.025,FS)
x=R(SP,T("13:59"),T("15:59")).shift(1); y=clos(SP,"09:31"); L=pd.DatetimeIndex([J[jj[d]+1] for d in FOMC if d in jj.index and jj[d]+1<len(J)]); go("rdv11 Fed, le lendemain contre",sel(-np.sign(x)*y,L),y,.032,FS)
# 12 inflation, emploi
x=R(SP,T("08:29"),T("09:29")); y=R(SP,T("09:31"),T("12:00")); go("rdv12 inflation et emploi, contre a l'ouverture",sel((-np.sign(x)*y).where(x.abs()>ET(x)),CPI.union(NFP)),y,.06,FS)
# 13, 14 adjudications
m1=R(NQ,T("09:31"),T("12:59")); m2=clos(NQ,"13:02"); g=-m1+m2; go("rdv13 adjudications longues, avant/apres, Nasdaq",sel(g,ADJ),g,.13,FN,2)
x=R(NQ,T("12:59"),T("13:02")); y=clos(NQ,"13:03"); go("rdv14 reaction a l'adjudication suivie, Nasdaq",sel((np.sign(x)*y).where(x.abs()>ET(x)),ADJ),y,.05,FN)
# 15 appels de marge
cc=S(SP.p(T("15:59"))).where(plein,S(SP.p(T("12:59")))); cc[J<"2010-11-15"]=np.nan; cr=cc.pct_change(fill_method=None); sp=_adj if False else None
spa=prix(["SPY"]).SPY.pct_change(fill_method=None).reindex(J); bas=(spa< -ET(spa)).shift(1,fill_value=False); y=clos(SP,"11:00"); go("rdv15 appels de marge, achat a 11h",y.where(bas),y,.12,FS)
# 16 lundi
x=nuit(SP,"10:30")[0]; prem_sem=pd.Series(J.to_period("W"),J).ne(pd.Series(J.to_period("W"),J).shift(1)); y=clos(SP,"10:31"); go("rdv16 baisse du lundi achetee a 10h31",y.where(prem_sem&(x<0)),y,.09,FS)
# 17 long week-end
ecart=pd.Series(J,J).diff().dt.days; y=R(SP,T("09:31"),T("12:00")); go("rdv17 retour de long week-end, contre",(-np.sign(na)*y).where(ecart>=4),y,.03,FS)
# 18 impots
D18=[]
for an in range(2008,2027):
    for mm in (1,3,4,6,9,12):
        d=pd.Timestamp(an,mm,15); i=J.searchsorted(d)
        if d>J[0] and i<len(J): D18+= [J[i],J[i-1]]
y=clos(SP,"09:31"); go("rdv18 jours d'impot, vendeur",sel(-y,pd.DatetimeIndex(D18)),y,.048,FS)
# 19 course au cash : vente J-k en séance puis achat clôture -> clôture
kk=pd.Series(np.where(J<"2017-09-05",3,np.where(J<"2024-05-28",2,1)),J); rest=(RESTE-1).where(J<"2026-12-01"); V19=J[(rest==kk).to_numpy()]; L19=pd.DatetimeIndex([J[jj[d]+1] for d in V19 if jj[d]+1<len(J)])
ncl=nuit(SP,"15:59",A="15:59")[0].where(plein); y=clos(SP,"09:31"); g=pd.Series(np.nan,J); g[est(V19)]=-y[est(V19)]; g2=ncl.where(est(L19)); g=g.fillna(g2); go("rdv19 course au cash de fin de mois",g,ncl,.096,FS)
# 20 marquage
y1=clos(NQ,"15:30"); a10,v10=nuit(NQ,"10:00",plusA=1); g=pd.Series(np.nan,J); g[est(DERN)]=y1[est(DERN)]; g=g.fillna(v10.where(est(PREM))); go("rdv20 marquage de fin de mois, Nasdaq",g,a10,.096,FN)
# 21 calls couverts
y=R(NQ,T("11:30"),T("13:30")).where(plein); go("rdv21 calls couverts 11h30-13h30, Nasdaq",sel(-y,V3),y,.048,FN)
pd.to_pickle((GAINS,BRUT),ICI+"data/vague1.pkl")
