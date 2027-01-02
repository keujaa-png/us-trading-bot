from outils import *
import holidays
U=prix_m("USDJPY"); G=jours_gotobi(); an=JP.year; A,B=bornes(); RES={}
# ---- N8
s=pd.read_pickle(D+"USDJPY_long.pkl"); t=ns64(s.index); c=s.to_numpy(float); MN=60*10**9
j=np.searchsorted(t,t-60*MN,"right")-1; ok=(j>=0)&(t-t[np.clip(j,0,None)]<=65*MN); ch=np.where(ok,c/c[np.clip(j,0,None)]-1,0)
c5=np.r_[c[:1],c[:-1]]; bon=np.abs(c/c5-1)<.03                                   # minute aberrante > 3 % : ignorée
hit=np.flatnonzero((ch<=-.01)&bon); T=[];lib=0
for h in hit:
    if t[h]<lib: continue
    T.append(h); lib=t[h]+(24*60+1)*MN
E0=pd.DatetimeIndex(t[T]+2*MN,tz="UTC"); pe=U.p(E0); xt=t[T]+(24*60+2)*MN; kx=np.clip(np.searchsorted(t,xt,"left"),0,len(t)-1); px=c[kx]; X0=pd.DatetimeIndex(t[kx],tz="UTC"); g=px/pe-1; f=np.nan_to_num(finance(E0,X0)); ye=E0.year.to_numpy()
print("== N8 episodes",len(T),pd.Series(ye).value_counts().sort_index().to_dict()); perpb("brut par episode",g+f,ye)
d1=pd.Series(U.r(a(JP,"09:55",TK),a(pd.DatetimeIndex(np.r_[JP[1:],JP[-1:]]),"09:55",TK)),JP); vj=d1.rolling(63,min_periods=40).std().shift(2); dj=E0.tz_convert(TK).tz_localize(None).normalize(); v=vj.reindex(vj.index.union(dj)).ffill().reindex(dj).to_numpy(); w=np.clip(.03/(v*252**.5*.03**.5),None,2)
xd=X0.tz_convert(NY).tz_localize(None).normalize(); fn=lambda k: attribuer(np.nan_to_num(w*(g+f-1.4e-4*k)),xd); juger("yen N8 purge -1% en 60 min",fn); RES["N8"]=fn(1)
# interventions officielles connues, lecture descriptive
iv=pd.read_csv(Y+"data/interv_fred.csv",index_col=0,parse_dates=True).iloc[:,0]; iv=iv[(iv<0)&(iv.index>="2022")]; print("   ventes de dollars officielles depuis 2022 : variation de USDJPY apres 15h Tokyo du jour suivant, en % a 1, 5, 20 jours ouvres")
p15=pd.Series(U.p(a(pd.bdate_range("2022-01-03","2026-12-24"),"15:00",TK)),pd.bdate_range("2022-01-03","2026-12-24")).ffill()
for d in iv.index:
    i=p15.index.searchsorted(d)+1; print("     ",d.date(),int(iv[d]/10),"Md yens",*[f"{100*(p15.iloc[min(i+k,len(p15)-1)]/p15.iloc[i]-1):+.1f}" for k in (1,5,20)])
# ---- C1, R3 : croix
def croix(A_,B_):
    u=U.r(A_,B_); o=[]
    for p in ("AUDUSD","EURUSD","NZDUSD"): o.append((1+u)*(1+prix_m(p).r(A_,B_))-1)
    return np.array(o)
import warnings; warnings.filterwarnings("ignore")
K=croix(A,B); k=np.nanmean(K,0); k[np.isnan(K).sum(0)>1]=np.nan
print("== C1"); RES["C1"],_=regle("C1 gotobi panier de croix",k,G,.28,2e-4); perpb("  autres jours",np.where(~G,k,np.nan),an)
for n,z in zip(("AUDJPY","EURJPY","NZDJPY"),K): perpb("  "+n,np.where(G,z,np.nan),an)
# ---- C2
AU=holidays.Australia(subdiv="NSW",years=range(2000,2028)); WA=pd.DatetimeIndex([d for d in pd.bdate_range("2003-01-02","2026-12-24") if d.date() not in AU]); ga=np.zeros(len(WA),bool)
for per in pd.period_range("2003-01","2026-12",freq="M"):
    i=WA.searchsorted(pd.Timestamp(per.year,per.month,21),"right")-1; ga[max(i-2,0):i+1]=True
SY="Australia/Sydney"; x=prix_m("AUDUSD").r(a(WA,"09:00",SY,0,1),a(WA,"16:00",SY)); print("== C2"); RES["C2"],_=regle("C2 impot australien",x,ga,.14,1.2e-4,jours=WA,m=pd.Series(x,WA).ffill().to_numpy()); perpb("  autres jours",np.where(~ga,x,np.nan),WA.year)
# ---- R
A1,B1=a(JP,"09:55",TK,0,1),a(JP,"11:55",TK); u=U.r(A1,B1); mf=lambda z: pd.Series(z,JP).ffill().to_numpy()
print("== R1"); RES["R1"],_=regle("R1 retour 9h55-11h55 gotobi",u,G,.28,1.4e-4,sens=-1,m=mf(u)); perpb("  autres jours",np.where(~G,-u,np.nan),an)
eu,au=prix_m("EURUSD").r(A1,B1),prix_m("AUDUSD").r(A1,B1); z=(-u+eu+au)/3
print("== R2"); RES["R2"],_=regle("R2 retour du dollar, panier, tous les jours",z,~np.isnan(z),1,1.1e-4,m=mf(z))
for n,q in (("JPY",-u),("EUR",eu),("AUD",au)): perpb("  "+n,q,an); 
K=croix(A1,B1); k=np.nanmean(K,0); k[np.isnan(K).sum(0)>1]=np.nan
print("== R3"); RES["R3"],_=regle("R3 retour des croix gotobi",k,G,.28,2e-4,sens=-1,m=mf(k)); perpb("  autres jours",np.where(~G,-k,np.nan),an)
pd.DataFrame({k:(v(1) if callable(v) else v) for k,v in RES.items()}).to_pickle(Y+"data/resC.pkl")
