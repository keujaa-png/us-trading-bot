from outils import *
import csv,io,pickle
U=prix_m("USDJPY"); G=jours_gotobi(); r=rend(U); an=JP.year; A,B=bornes(); F=finance(A,B); F=np.where(np.isnan(F),0,F)
print("financement moyen par gotobi, pb :",{f"{i}-{j}":round(1e4*F[G&(an>=i)&(an<=j)].mean(),2) for i,j in PER})
RES={}
print("== TEMOINS"); juger("yen T0 temoin gotobi original, risque 5%, 1 pb, sans financement",idee(r,G)); perpb("gotobi comptant",np.where(G,r,np.nan),an); perpb("autres jours comptant",np.where(~G,r,np.nan),an)
RES["T0b"],_=regle("T0b temoin gotobi, 1,4 pb, financement, risque 3%",r,G,.28,1.4e-4,fin=F); perpb("autres jours, financement compris",np.where(~G,r+F,np.nan),an)
RES["T0c"],_=regle("T0c temoin gotobi, 1,4 pb, SANS financement, risque 3%",r,G,.28,1.4e-4)
# ---------- conditions
def diff(nom,c,pre=""):
    """écart condition vraie - fausse par période, sur les gotobi (financement compris)"""
    y=r+F; o=[]
    for i,j in PER+((2011,2026),):
        q=G&(an>=i)&(an<=j)&~np.isnan(y)&~np.isnan(c.astype(float)); u=y[q&(c==1)]; v=y[q&(c==0)]
        if len(u)>8 and len(v)>8: e=u.mean()-v.mean(); s=(u.var()/len(u)+v.var()/len(v))**.5; o.append(f"{i}-{str(j)[2:]} vraie {1e4*u.mean():+.1f} (n {len(u)}) fausse {1e4*v.mean():+.1f} (n {len(v)}) ecart {1e4*e:+.1f} t {e/s:+.1f}")
        else: o.append(f"{i}-{str(j)[2:]} vraie n {len(u)} fausse n {len(v)}")
    print("   "+nom+"\n      "+"\n      ".join(o),flush=True)
# E1
b=pd.read_csv(Y+"data/balance.csv",encoding="shift_jis",skiprows=3,header=None,names=["m","x","i"],usecols=[0,1,2],encoding_errors="ignore") if False else None
L=[x for x in csv.reader(io.open(Y+"data/balance.csv",encoding="shift_jis",errors="ignore")) if len(x)>=3 and x[0][:2] in("19","20")]
bal=pd.Series([float(x[1])-float(x[2]) for x in L],pd.to_datetime([x[0].strip()+"/01" for x in L])); bal=bal[[float(x[1])>0 for x in L]]; s12=bal.rolling(12).sum(); print("solde 12 mois, 1000 Md yens",(s12[s12.index.month==12]/1e9).round(1)["2000":].to_dict())
deg=(s12<s12.shift(12)).astype(float).where(s12.shift(12).notna()); deg.index=deg.index+pd.DateOffset(months=2); ME=JP.to_period("M").to_timestamp(); E1=deg.reindex(ME).to_numpy()
# E2
p955=pd.Series(U.p(a(JP,"09:55",TK)),JP).ffill(); E2=(p955>p955.rolling(200).mean()).astype(float).where(p955.rolling(200).mean().notna()).shift(1).to_numpy()
# E3
jgb=pd.read_csv(Y+"data/jgb.csv",skiprows=1,index_col=0,na_values="-"); jgb.index=pd.to_datetime(jgb.index,format="%Y/%m/%d",errors="coerce"); j2=pd.to_numeric(jgb["2Y"],errors="coerce"); j2=j2[j2.index.notna()].dropna(); u2=pd.to_numeric(pd.read_csv(Y+"data/dgs2.csv",index_col=0,parse_dates=True).iloc[:,0],errors="coerce").dropna()
jj=pd.date_range("2000-06-01","2026-12-31"); e2=(u2.reindex(jj).ffill()-j2.reindex(jj).ffill()); E3n=e2.reindex(JP-pd.Timedelta(days=2)).to_numpy(); E3=np.where(np.isnan(E3n),np.nan,(E3n<2).astype(float))
# E4 : 15h veille ouvrée -> 0h
vp=pd.DatetimeIndex(np.r_[JP[:1],JP[:-1]]); av=U.r(a(vp,"15:00",TK),A); E4=np.where(np.isnan(av),np.nan,(av<=0).astype(float))
# E5
g3=jours_gotobi((10,20),True); E5=np.where(G,g3.astype(float),np.nan)
for nom,c,p in (("E1 deficit commercial",E1,.14),("E2 yen en baisse",E2,.14),("E3 ecart de taux < 2 pts",E3,.2),("E4 pas encore achete",E4,.14),("E5 grands jours",E5,.14)):
    print("== "+nom); diff(nom,c); RES[nom[:2]],_=regle(nom,r,G&(c==1),p,1.4e-4,fin=F)
# E6 couvert
e=prix_m("EURUSD").r(A,B); d=pd.DataFrame(dict(u=r,e=e),JP)[~lun]; cv=d.u.rolling(70,min_periods=40).cov(d.e); be=(-(cv/d.e.rolling(70,min_periods=40).var())).clip(0,1).shift(1).reindex(JP).ffill().to_numpy(); be=np.where(np.isnan(e),0,np.nan_to_num(be))
Fe=-np.nan_to_num(pd.Series(1.0,JP).to_numpy())*0  # financement EURUSD ignoré (faible, signe défavorable ou favorable selon les années)
h=r+be*np.nan_to_num(e); print("== E6 couvert, beta moyen",pd.Series(be,JP).groupby(JP.year).mean().round(2).to_dict()); print("   agitation de la fenetre, pb : nu %.1f, couvert %.1f"%(1e4*np.nanstd(r[~lun]),1e4*np.nanstd(h[~lun])))
RES["E6"],_=regle("E6 gotobi couvert par EURUSD",h,G,.28,1.4e-4+.6e-4*be,fin=F)
pickle.dump(dict(r=r,G=G,F=F,E1=E1,E2=E2,E3=E3,E3n=E3n,E4=E4,E5=E5,av=av,h=h,be=be,e=e),open(Y+"data/A.pkl","wb")); pd.DataFrame({k:v(1) for k,v in RES.items()}).to_pickle(Y+"data/resA.pkl")
