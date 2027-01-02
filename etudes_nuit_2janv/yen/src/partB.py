from outils import *
import csv,io
U=prix_m("USDJPY"); G=jours_gotobi(); r=rend(U); an=JP.year; A,B=bornes(); F=np.nan_to_num(finance(A,B)); SJ2=pd.Series(range(len(JP)),JP); RES={}
mm=JP.to_period("M"); rang=pd.Series(1,JP).groupby(np.asarray(mm.astype(str))).cumsum().to_numpy(); reste=pd.Series(1,JP)[::-1].groupby(np.asarray(mm.astype(str))[::-1]).cumsum()[::-1].to_numpy()
# calendrier japonais : 2001-01-08 est le départ, donc janvier 2001 tronqué
def an24(nom,g):
    for i,j in ((2001,2023),(2024,2026)): print("      %s %d-%d %+.1f pb (t %.1f, n %d)"%((nom,i,j)+tpb((r+F)[g&(an>=i)&(an<=j)])))
g=(rang<=2)&~G; print("== N1"); RES["N1"],_=regle("N1 NISA debut de mois",r,g,.09,1.4e-4,fin=F); an24("N1",g)
for k in (1,2,3): an24("  (detail) jour ouvre %d"%k,(rang==k)&~G)
g=(JP.month==1)&(rang<=10)&~G; print("== N2"); RES["N2"],_=regle("N2 NISA janvier",r,g,.03,1.4e-4,fin=F); an24("N2",g)
# N3
L=list(csv.reader(io.open(Y+"data/monthb1.csv",encoding="shift_jis",errors="ignore"))); t=[];y=None
MOIS=dict(Jan=1,Feb=2,Mar=3,Apr=4,May=5,Jun=6,Jul=7,Aug=8,Sep=9,Oct=10,Nov=11,Dec=12)
for x in L:
    if len(x)>50:
        if x[0][:4].isdigit(): y=int(x[0][:4])
        k=x[2].strip()[:3]
        if y and k in MOIS:
            if k=="Jan" and t and t[-1][0].month==12 and not x[0][:4].isdigit(): y=t[-1][0].year+1
            try: t.append((pd.Timestamp(y,MOIS[k],1),float(x[50].replace(",",""))))
            except ValueError: pass
T=pd.Series(dict(t)); print("== N3 toshin, achats nets mensuels moyens (100 M yens)",T.groupby(T.index.year).mean().round(0).to_dict(),len(T)); assert T.index.is_monotonic_increasing
T.to_pickle(Y+"data/toshin.pkl"); T2=T.copy(); T2.index=T2.index+pd.DateOffset(months=2); c=(T2.reindex(mm.to_timestamp())>=5000).to_numpy(); print("   part des mois actifs",pd.Series(c,JP).groupby(an).mean().round(2).to_dict())
RES["N3"],_=regle("N3 fonds toshin forts, hors gotobi",r,c&~G,.3,1.4e-4,fin=F)
q=~G&(an>=2005); print("   hors gotobi : mois forts %.1f (t %.1f n %d), mois faibles %.1f (t %.1f n %d)"%(tpb((r+F)[q&c])+tpb((r+F)[q&~c])))
# positions de plusieurs jours, marquées à 9h55
p955=a(JP,"09:55",TK); nx=pd.DatetimeIndex(np.r_[JP[1:],JP[-1:]]); rj=U.r(p955,a(nx,"09:55",TK)); rj[-1]=np.nan; Fj=np.nan_to_num(finance(p955,a(nx,"09:55",TK)))   # de ce jour ouvré au suivant
def multi(nom,seg,p):
    """seg : liste (i0,i1,sens) indices JP ; gains quotidiens du jour k -> k+1, attribués au jour k+1"""
    s=np.zeros(len(JP)); co=np.zeros(len(JP)); ev=[]
    for i0,i1,se in seg:
        if i1<=i0 or i1>=len(JP): continue
        s[i0:i1]=se; co[i1-1]+=1.9e-4; x=se*(np.nan_to_num(rj[i0:i1])+Fj[i0:i1]); ev.append((JP[i0].year,x.sum(),se))
    w=taille(pd.Series(rj,JP),p,.03); w=w.shift(1)
    f=lambda k: attribuer((w*(s*(np.nan_to_num(rj)+Fj)-co*k)).fillna(0).to_numpy(),nx)
    juger("yen "+nom,f); e=np.array([x for _,x,_ in ev]); ye=np.array([x for x,_,_ in ev]); perpb("brut par episode (financement compris)",e,ye); return f,ev
ip=lambda d: int(JP.searchsorted(pd.Timestamp(d)))          # premier jour ouvré >= d
print("== N4"); seg=[]
for y in range(2001,2027):
    for m in (3,9):
        i1=np.flatnonzero((JP.year==y)&(JP.month==m)); i2=np.flatnonzero((JP.year==y)&(JP.month==m+1))
        if len(i1)>12: k=i1[-1]; seg.append((k-10,k-2,-1))
        if len(i2)>10: seg.append((i2[0],i2[9],1))
RES["N4"],ev=multi("N4 fin d'exercice",seg,.14); perpb("  vente avant cloture",np.array([x for _,x,s in ev if s<0]),np.array([y for y,_,s in ev if s<0])); perpb("  achat debut d'exercice",np.array([x for _,x,s in ev if s>0]),np.array([y for y,_,s in ev if s>0]))
print("== N5"); seg=[]
for y in range(2001,2027): seg+=[(ip(f"{y}-06-20"),ip(f"{y}-07-05"),1),(ip(f"{y}-12-01"),ip(f"{y}-12-10"),1)]
RES["N5"],_=multi("N5 dividendes verses aux etrangers",seg,.07)
print("== N6"); seg=[]
for y in range(2001,2027):
    for m in (2,5,8,11): i=ip(f"{y}-{m:02d}-15"); seg.append((i,i+3,-1))
RES["N6"],ev=multi("N6 coupons du Tresor US",seg,.05)
# N7
gap=np.r_[(JP[1:]-JP[:-1]).days,0]; g=gap>=4; print("== N7 veilles de fermeture >= 3 jours hors week-end simple, par an",round(g.sum()/26,1),"part gotobi",round(G[g].mean(),2))
RES["N7"],_=regle("N7 veille de long conge",r,g,.055,1.4e-4,fin=F); an24("N7 hors gotobi",g&~G); perpb("  hors gotobi",np.where(g&~G,r+F,np.nan),an); perpb("  gotobi seulement",np.where(g&G,r+F,np.nan),an)
# N9
ec=ecart(JP); W=JP.dayofweek==2; r9=U.r(a(JP,"09:55",TK,0,1),a(JP,"16:55",NY)); g=W&(ec>.01); print("== N9"); RES["N9"],_=regle("N9 swap du mercredi",r9,g,.2,1.4e-4,m=pd.Series(r9,JP).where(~np.isnan(r9)).ffill().to_numpy()); perpb("  autres jours, meme ecart",np.where(~W&(ec>.01)&(JP.dayofweek!=4),r9,np.nan),an)
pd.DataFrame({k:v(1) for k,v in RES.items()}).to_pickle(Y+"data/resB.pkl")
