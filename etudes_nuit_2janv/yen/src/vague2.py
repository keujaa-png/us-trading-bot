from outils import *
import pickle
U=prix_m("USDJPY"); Z_=pickle.load(open(Y+"data/A.pkl","rb")); r,G,F=Z_["r"],Z_["G"],Z_["F"]; an=JP.year; RES={}
def diff(c):
    y=r+F
    for i,j in PER+((2011,2026),):
        q=G&(an>=i)&(an<=j)&~np.isnan(y)&~np.isnan(c); u=y[q&(c==1)]; v=y[q&(c==0)]
        if min(len(u),len(v))>8: e=u.mean()-v.mean(); s=(u.var()/len(u)+v.var()/len(v))**.5; print(f"      {i}-{str(j)[2:]} vraie {1e4*u.mean():+.1f} (n {len(u)}) fausse {1e4*v.mean():+.1f} (n {len(v)}) ecart {1e4*e:+.1f} t {e/s:+.1f}")
        else: print("     ",i,j,"n",len(u),len(v))
v=pd.Series(r,JP)[~lun].rolling(63,min_periods=40).std(); E7=pd.Series(np.where(v.rolling(252,min_periods=120).median().isna(),np.nan,(v<v.rolling(252,min_periods=120).median()).astype(float)),v.index).shift(1).reindex(JP).ffill(limit=3).to_numpy()
x=pd.to_numeric(pd.read_csv(Y+"data/DEXJPUS.csv",index_col=0,parse_dates=True).iloc[:,0],errors="coerce").dropna(); m5=x.rolling(1250).mean(); h=(x>m5).astype(float)[m5.notna()]; jj=pd.date_range("1999-01-01","2026-12-31"); E8=h.reindex(jj).ffill().reindex(JP-pd.Timedelta(days=2)).to_numpy(float)
for n,c in (("E7 gotobi marche calme",E7),("E8 gotobi yen historiquement faible",E8)): print("== "+n); diff(c); RES[n[:2]],_=regle(n,r,G&(c==1),.14,1.4e-4,fin=F)
ec=ecart(JP); J4=JP.dayofweek==3; z=U.r(a(JP,"07:15",TK,0,1),a(JP,"09:55",TK)); mz=pd.Series(z,JP).ffill().to_numpy(); print("== V1"); RES["V1"],_=regle("V1 jeudi apres le swap",z,J4&(ec>.01),.2,1.4e-4,sens=-1,m=mz); perpb("  autres jours",np.where(~J4&(ec>.01),-z,np.nan),an)
k=U.r(a(JP,"09:50",TK),a(JP,"09:55",TK)); sd=pd.Series(k,JP).rolling(63,min_periods=40).std().shift(1).to_numpy(); s=np.where(np.abs(k)>1.5*sd,-np.sign(k),0); z=U.r(a(JP,"09:55",TK,0,1),a(JP,"10:30",TK)); print("== V2, part des jours",round((s!=0).mean(),3)); RES["V2"],_=regle("V2 pic du fixing, contre",s*z,s!=0,.13,1.4e-4,m=pd.Series(z,JP).ffill().to_numpy()); perpb("  pics a la hausse",np.where(s<0,-z,np.nan),an); perpb("  pics a la baisse",np.where(s>0,z,np.nan),an)
pd.DataFrame({k:v(1) for k,v in RES.items()}).to_pickle(Y+"data/resV2.pkl")
