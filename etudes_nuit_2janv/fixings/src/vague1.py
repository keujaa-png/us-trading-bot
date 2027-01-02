from outils import *
G="XAUUSD"; A_="XAGUSD"; T="WTIUSD"; B_="BCOUSD"; E_="EURUSD"
un=lambda j,s=1: np.full(len(j),float(s))
L=lambda h,plus=0,dj=0,j=LOJ: a(j,h,LO,dj,plus); N=lambda h,plus=0,dj=0,j=NYJ: a(j,h,NY,dj,plus)
F={}
# F01-F04 or à Londres
r=R_(G,L("14:00",1),L("15:10")); F["F01 or, vendre avant le fixing de 15h"]=regle(LOJ,un(LOJ,-1),r,r,COUT[G],1)
r2=R_(G,L("15:10",1),L("16:10")); F["F02 or, acheter après le fixing de 15h"]=regle(LOJ,un(LOJ),r2,r2,COUT[G],1)
x=-R_(G,L("09:30",1),L("10:40"))+R_(G,L("10:40",1),L("11:40")); F["F03 or, fixing du matin vendre puis acheter"]=regle(LOJ,un(LOJ),x,x,2*COUT[G],1)
F["F04 or, contre le déséquilibre du fixing de 15h"]=regle(LOJ,-seuil(R_(G,L("14:00"),L("15:10"))),R_(G,L("15:10",1),L("16:10")),r2,COUT[G],.3)
x=-R_(A_,L("11:00",1),L("12:10"))+R_(A_,L("12:10",1),L("13:10")); F["F05 argent, fixing de midi vendre puis acheter"]=regle(LOJ,un(LOJ),x,x,2*COUT[A_],1)
# F06 F07 F08
C=CNJ[CNJ>="2016-01-04"]; q=lambda h,plus=0,dj=0,j=C: a(j,h,CN,dj,plus)
x=R_(G,q("09:00",1),q("10:15"))+R_(G,q("13:30",1),q("14:15")); F["F06 or, acheter avant les benchmarks de Shanghai"]=regle(C,np.where(C>="2016-04-19",1,0),x,x,2*COUT[G],1)
x=R_(G,a(CNJ,"18:05",NY,-1,1),a(CNJ,"15:30",CN)); F["F07 or, acheter pendant l'Asie"]=regle(CNJ,un(CNJ),x,x,COUT[G],1)
K=jours(HL,HN); x=R_(G,a(K,"08:00",LO,0,1),a(K,"13:30",NY)); F["F08 or, vendre pendant Londres et COMEX"]=regle(K,un(K,-1),x,x,COUT[G],1)
# F09 F10 fin de mois
def fins(j):
    s=pd.Series(j,j); m=j.to_period("M"); d=s.groupby(m).max(); ok=d.index<pd.Period("2026-11","M"); return d[ok]
fl=fins(LOJ); est=LOJ.isin(fl); pf=pd.Series(mar(G).p(L("15:00")),LOJ).ffill(); fm=pf.reindex(fl.values); ref=pd.Series(fm.to_numpy(),fl.index+1).reindex(LOJ.to_period("M")).to_numpy(); mtd=pf.shift(1).to_numpy()/ref-1; sg=np.where(est,-np.sign(mtd),0)
x=R_(G,L("12:00",1),L("15:10")); F["F09 or, fixing de fin de mois contre le gain du mois"]=regle(LOJ,sg,x,x,COUT[G],.048)
nx=pd.DatetimeIndex(list(LOJ[1:])+[LOJ[-1]]); x=R_(G,L("15:10",1),a(nx,"15:00",LO)); F["F10 or, retour après le fixing de fin de mois"]=regle(LOJ,-sg,x,x,COUT[G],.048,nx)
# F11 F12 fêtes
DH=["2009-10-15","2010-11-03","2011-10-24","2012-11-11","2013-11-01","2014-10-21","2015-11-09","2016-10-28","2017-10-17","2018-11-05","2019-10-25","2020-11-13","2021-11-02","2022-10-22","2023-11-10","2024-10-29","2025-10-18","2026-11-06"]
AK=["2009-04-27","2010-05-16","2011-05-06","2012-04-24","2013-05-13","2014-05-02","2015-04-21","2016-05-09","2017-04-28","2018-04-18","2019-05-07","2020-04-26","2021-05-14","2022-05-03","2023-04-22","2024-05-10","2025-04-30","2026-04-19"]
ind=np.zeros(len(W));
for f_ in DH+AK:
    k=W.searchsorted(pd.Timestamp(f_)); ind[max(k-5,0):k]=1
x=R_(G,a(W,"09:00",BO,0,1),a(W,"17:00",BO)); F["F11 or, avant les fêtes indiennes"]=regle(W,ind,x,x,COUT[G],.04)
cny=np.zeros(len(CNJ))
for y in range(2010,2027):
    dd=[d for d,n in HC.items() if d.year==y and "Spring Festival" in str(n) or (d.year==y and "春节" in str(n))]; k=CNJ.searchsorted(pd.Timestamp(min(dd))); cny[k-10:k]=1
x=R_(G,a(CNJ,"09:00",CN,0,1),a(CNJ,"15:30",CN)); F["F12 or, avant le Nouvel An chinois"]=regle(CNJ,cny,x,x,COUT[G],.04)
# F13 F14 expiration des options COMEX
NB=jours(HN); ex=[]
for m in pd.period_range("2009-04","2026-10",freq="M"):
    z=[d for d in NB if d.to_period("M")==m]; d=z[-4]
    while d.dayofweek==4 or (NB[NB.get_loc(d)+1]-d).days>1 and d.dayofweek<4: d=NB[NB.get_loc(d)-1]
    ex.append(d)
ex=NB.isin(ex); n_=lambda h,plus=0,dj=0,j=NB: a(j,h,NY,dj,plus)
p0=mar(G).p(n_("10:30")); cib=np.round(p0/25)*25; ds=cib/p0-1; s=np.where(ex&(np.abs(ds)>1e-3),np.sign(ds),0); x=R_(G,n_("10:30",1),n_("13:30")); F["F13 or, aimant du prix rond à l'expiration"]=regle(NB,s,x,x,COUT[G],.048)
pv=pd.DatetimeIndex([NB[0]]+list(NB[:-1])); nv=pd.DatetimeIndex(list(NB[1:])+[NB[-1]]); av_=R_(G,a(pv,"13:30",NY,0,1),n_("13:30")); ap=R_(G,n_("13:30",1),a(nv,"13:30",NY)); w=taille(pd.Series(av_,NB).ffill(),.096)
F14_t=pd.Series(np.where(ex,-av_+ap,np.nan),NB).dropna()
def f14(k): return attribuer(np.where(ex&~np.isnan(av_),w.fillna(0)*(-np.nan_to_num(av_)-COUT[G]*k),0),NB)+attribuer(np.where(ex&~np.isnan(ap),w.fillna(0)*(np.nan_to_num(ap)-COUT[G]*k),0),nv)
f14.t=F14_t; f14.cout=2*COUT[G]; F["F14 or, avant puis après l'expiration"]=f14
# F15-F17 retour après le règlement
y=R_(T,N("14:30",1),N("16:30")); F["F15 WTI, retour après le règlement"]=regle(NYJ,-seuil(R_(T,N("13:30"),N("14:30"))),y,y,COUT[T],.3)
j=LOJ[~court(LOJ)]; y=R_(B_,L("19:30",1,0,j),L("21:30",0,0,j)); F["F16 Brent, retour après le règlement"]=regle(j,-seuil(R_(B_,L("18:30",0,0,j),L("19:30",0,0,j))),y,y,COUT[B_],.3)
yo=R_(G,N("13:30",1),N("15:30")); ya=R_(A_,N("13:25",1),N("15:25")); fo=regle(NYJ,-seuil(R_(G,N("12:30"),N("13:30"))),yo,yo,COUT[G],.3); fa=regle(NYJ,-seuil(R_(A_,N("12:25"),N("13:25"))),ya,ya,COUT[A_],.3)
f17=lambda k: (fo(k)+fa(k))/2
f17.t=pd.concat([fo.t,fa.t]).sort_index(); f17.cout=1.75e-4; F["F17 or et argent, retour après le règlement"]=f17
# F18 ETF à levier pétrole
def depuis(p,jj,h0,h1,tz):
    """mouvement du règlement de la veille à h1, sans la pause du soir en semaine"""
    X=mar(p); pr=pd.DatetimeIndex([jj[0]]+list(jj[:-1])); A0=a(pr,h0,tz); p0=X.p(A0); p1=X.p(a(jj,h1,tz)); brut_=np.log(p1/p0)
    f=a(pr,"17:00",NY); q=ns64(f.tz_convert("UTC")); i0=np.searchsorted(X.t,q,"left")-1; i1=np.clip(np.searchsorted(X.t,q,"left"),0,len(X.t)-1)
    q2=ns64(a(pr,"18:00",NY).tz_convert("UTC")); i1=np.clip(np.searchsorted(X.t,q2,"left"),0,len(X.t)-1); pause=np.log(X.c[i1]/X.c[i0]); sem=(jj-pr).days<=1
    return brut_-np.where(sem,pause,0)
mv=depuis(T,NYJ,"14:30","14:00",NY); mb=depuis(B_,NYJ,"14:30","14:00",NY); mv=np.where(np.isnan(mv),mb,mv)
y=R_(T,N("14:00",1),N("14:30")); F["F18 WTI, suivre les ETF à levier avant le règlement"]=regle(NYJ,seuil(mv),y,y,COUT[T],.3)
# F19 ETF à levier argent
X=mar(A_); pl=pd.DatetimeIndex([LOJ[0]]+list(LOJ[:-1])); pn=pd.DatetimeIndex([NYJ[0]]+list(NYJ[:-1])); cut=pd.Timestamp("2019-01-07")
m1=pd.Series(X.p(L("11:30"))/X.p(a(pl,"12:00",LO))-1,LOJ); y1=pd.Series(R_(A_,L("11:30",1),L("12:00")),LOJ); m2=pd.Series(X.p(N("12:55"))/X.p(a(pn,"13:25",NY))-1,NYJ); y2=pd.Series(R_(A_,N("12:55",1),N("13:25")),NYJ)
m_=pd.concat([m1[:cut-pd.Timedelta(days=1)],m2[cut:]]); y_=pd.concat([y1[:cut-pd.Timedelta(days=1)],y2[cut:]]); F["F19 argent, suivre les ETF à levier avant leur valorisation"]=regle(m_.index,seuil(m_),y_,y_,COUT[A_],.3)
# F20 F21 roll et fin de mois pétrole
rg=pd.Series(1,NB).groupby(NB.to_period("M")).cumsum().reindex(NYJ).to_numpy().copy(); rg[NYJ<"2009-04-01"]=0
x=-R_(T,N("12:30",1),N("14:30"))+R_(T,N("14:30",1),N("16:30")); F["F20 WTI, roll des indices 5e-9e jour vendre puis acheter"]=regle(NYJ,((rg>=5)&(rg<=9)).astype(float),x,x,2*COUT[T],.24)
px=lambda jj: np.where(np.isnan(mar(T).p(a(jj,"14:30",NY))),np.nan,mar(T).p(a(jj,"14:30",NY)))
def mois(p):
    s=pd.Series(mar(p).p(N("14:30")),NYJ).ffill(limit=3); f_=fins(NYJ); rr=pd.Series(s.reindex(f_.values).to_numpy(),f_.index+1).reindex(NYJ.to_period("M")).to_numpy(); return s.shift(1).to_numpy()/rr-1
mt,mb=mois(T),mois(B_); mt=np.where(np.isnan(mt),mb,mt); fn=NYJ.isin(fins(NYJ)); x=R_(T,N("12:30",1),N("14:30")); F["F21 WTI, règlement de fin de mois contre le gain du mois"]=regle(NYJ,np.where(fn,-np.sign(mt),0),x,x,COUT[T],.048)
# F22-F24
y=R_(B_,L("16:30",1),L("18:30")); F["F22 Brent, retour après la fenêtre Platts de Londres"]=regle(LOJ,-seuil(R_(B_,L("15:30"),L("16:30"))),y,y,COUT[B_],.3)
s_=lambda h,plus=0: a(W,h,SG,0,plus); y=R_(B_,s_("16:30",1),s_("18:30")); F["F23 Brent, retour après la fenêtre Platts de Singapour"]=regle(W,-seuil(R_(B_,s_("15:30"),s_("16:30"))),y,y,COUT[B_],.3)
e=FRJ[FRJ>="2012-01-09"]; f_=lambda h,plus=0: a(e,h,FR,0,plus); y=R_(E_,f_("14:15",1),f_("15:15")); F["F24 EURUSD, retour après le fixing BCE"]=regle(e,-seuil(R_(E_,f_("13:15"),f_("14:15"))),y,y,COUT[E_],.3)
if __name__=="__main__":
    # contrôles de calendrier et de couverture AVANT les gains
    print("expirations 2024 :",[str(d.date()) for d in NB[ex] if d.year==2024]); print("CNY :",[str(CNJ[np.flatnonzero(cny)][i].date()) for i in range(9,len(np.flatnonzero(cny)),10)])
    for k,f in F.items(): t=f.t; print(k[:3],"trades par an",t.groupby(t.index.year).size().to_dict())
    if "--juge" in sys.argv:
        for k,f in F.items(): go(k,f)
        pickle.dump(RES,open("/tmp/nuit/agents/fixings/res1.pkl","wb"))
