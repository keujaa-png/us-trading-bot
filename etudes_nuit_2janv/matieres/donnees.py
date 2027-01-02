"""Met toutes les données physiques au calendrier des séances, à leur date de publication (+ marge). Aucune stratégie ici."""
import sys; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
import re,pickle,glob,json,datetime as dt
D="/tmp/nuit/agents/matieres/data/"
S={}
def caler(s,retard):
    """s indexée par date de référence -> séances : valeur connue à la clôture de la 1re séance >= date + retard jours"""
    s=s.dropna().copy(); s.index=pd.DatetimeIndex(s.index)+pd.Timedelta(days=retard)
    s=s[~s.index.duplicated(keep="last")].sort_index()
    return s.reindex(s.index.union(I)).ffill(limit=None).reindex(I)
# --- EIA hebdo
H=pickle.load(open(D+"hebdo.pkl","rb"))
def eia(k):
    x=H[k][2]; s=pd.Series({pd.Timestamp(a):b for a,b in x if b is not None},dtype=float).sort_index(); return s
def norme5(s):
    """moyenne de la même semaine (364, 728... jours avant, au plus près) des 5 années précédentes, 1 au moins"""
    v=pd.concat([pd.Series(s.reindex(s.index-pd.Timedelta(days=365.25*k),method="nearest",tolerance=pd.Timedelta(days=4)).to_numpy(),s.index) for k in range(1,6)],axis=1)
    return v.mean(axis=1)
HEB={"gaz":"NG.NW2_EPG0_SWO_R48_BCF.W","brut":"PET.WCESTUS1.W","total":"PET.WTESTUS1.W","essence":"PET.WGTSTUS1.W","distillat":"PET.WDISTUS1.W","cushing":"PET.W_EPC0_SAX_YCUOK_MBBL.W","util":"PET.WPULEUS3.W","propane":"PET.WPRSTUS1.W","demande":"PET.WRPUPUS2.W","dem_dist":"PET.WDIUPUS2.W","dem_ess":"PET.WGFUPUS2.W","prod":"PET.WCRFPUS2.W"}
W={k:eia(v) for k,v in HEB.items() if v in H}
print({k:(str(v.index[0].date()),str(v.index[-1].date()),len(v)) for k,v in W.items()}, [k for k in HEB if HEB[k] not in H])
W["prodraff"]=(W["essence"]+W["distillat"]).dropna()
RET=lambda k:7 if k=="gaz" else 6
for k,s in W.items():
    n=norme5(s); ec=s/n-1
    S[k+"_ecart"]=caler(ec,RET(k)); S[k+"_d4"]=caler(ec-ec.shift(4),RET(k)); S[k+"_d1"]=caler(s.diff()-norme5(s.diff()),RET(k))
# --- météo observée
def obs(p):
    r=[]
    for y in range(1981,2027):
        L=open(f"{D}obs/{p}_{y}.txt").read().splitlines()
        h=next(l for l in L if l.startswith("Region|")).split("|")[1:]; c=next(l for l in L if l.startswith("CONUS|")).split("|")[1:]
        r.append(pd.Series([float(x) for x in c],pd.to_datetime(h)))
    s=pd.concat(r); s=s[~s.index.duplicated()]; return s.where(s>-90)
hg,cp=obs("UtilityGas.Heating"),obs("Population.Cooling"); hp=hg
O=pd.DataFrame({"h":hg,"c":cp}).asfreq("D"); print("obs",O.index[0],O.index[-1],O.isna().sum().to_dict())
O=O.ffill(limit=3)
def normale(s,n=10,lis=3):
    """moyenne des n années précédentes, même jour, lissée sur ±lis jours"""
    l=s.rolling(2*lis+1,center=True,min_periods=1).mean()
    v=pd.concat([pd.Series(l.reindex(s.index-pd.DateOffset(years=k)).to_numpy(),s.index) for k in range(1,n+1)],axis=1); return v.mean(axis=1)
O2=O.reindex(pd.date_range(O.index[0],"2027-01-15"))
O["nh"],O["nc"]=normale(O2.h).reindex(O.index),normale(O2.c).reindex(O.index)
NH,NC=normale(O2.h),normale(O2.c)
# semaine de stockage samedi..vendredi
sem=O[["h","c"]].rolling(7).sum(); g=W["gaz"]; dg=g.diff()
X=pd.DataFrame({"y":dg,"h":sem.h.reindex(g.index),"c":sem.c.reindex(g.index)}).dropna()
res=pd.Series(np.nan,X.index)
for i in range(52,len(X)):
    a=X.iloc[max(0,i-104):i]; M=np.c_[np.ones(len(a)),a.h,a.c]; b=np.linalg.lstsq(M,a.y,rcond=None)[0]; res.iloc[i]=X.y.iloc[i]-b@[1,X.h.iloc[i],X.c.iloc[i]]
print("regression gaz : écart-type variation",dg.std(),"écart-type résidu",res.std())
S["gaz_residu4"]=caler(res.rolling(4).mean(),7); S["gaz_residu1"]=caler(res,7)
x60=(O.h+O.c).rolling(60).sum()-(O.nh+O.nc).rolling(60).sum(); S["dj60"]=caler(x60,2)
# --- prévisions 7 jours (publiées à 10 h New York)
def prev(p):
    r={}
    for f in sorted(glob.glob(f"{D}prev/{p}_*.txt")):
        t=open(f).read()
        h,c=re.search(r"Region\|(.*)",t),re.search(r"CONUS\|(.*)",t)
        if not(h and c): continue
        j=[pd.Timestamp(x) for x in h[1].split("|")[:7]]; v=[float(x) for x in c[1].split("|")[:7]]
        if min(v)<-90: continue
        d=pd.Timestamp(f[-12:-4]); m=re.search(r"Issued \d+UTC (\d+)",t)
        if j[0]!=d: continue
        r[d]=pd.Series(v,j)
    return r
ph,pc=prev("UtilityGas.Heating"),prev("Population.Cooling"); print("prévisions valides",len(ph),len(pc))
jours=sorted(set(ph)&set(pc)); FC={d:ph[d]+pc[d] for d in jours}; n=NH+NC
ano={d:(FC[d]-n.reindex(FC[d].index)).sum() for d in jours}
rev={}
for d in jours:
    v=d-pd.Timedelta(days=1)
    if v in FC: a,b=FC[d].align(FC[v],join="inner"); rev[d]=(a-b).sum()
ano,rev=pd.Series(ano),pd.Series(rev)
S["prev_ano"]=ano.reindex(ano.index.union(I)).ffill(limit=3).reindex(I)
# révision cumulée depuis la séance précédente (le week-end compte)
S["prev_rev"]=rev.groupby(I[np.minimum(I.searchsorted(rev.index),len(I)-1)]).sum().reindex(I)
# erreur de prévision : contrôle de cohérence
e=pd.Series({d:(FC[d]-(O.h+O.c).reindex(FC[d].index)).sum() for d in jours}); print("prévu-observé 7 j : biais",e.mean(),"écart-type",e.std(),"| anomalie écart-type",ano.std(),"| corr prévu/observé anomalies",ano.corr(pd.Series({d:((O.h+O.c)-n).reindex(FC[d].index).sum() for d in jours})))
# --- LME
def lme(m):
    r=[]
    for y in range(2008,2027):
        t=re.sub(r"<[^>]*>"," ",open(f"{D}lme/{m}_{y}.html",encoding="utf8").read())
        for a,b,c,d in re.findall(r"(\d\d?\. \w+ \d{4})\s+([\d,.]+|-)\s+([\d,.]+|-)\s+([\d,.]+|-)",t): r.append((pd.to_datetime(a,format="%d. %B %Y"),*[float(q.replace(",","")) if q!="-" else np.nan for q in (b,c,d)]))
    x=pd.DataFrame(r,columns=["d","cash","m3","stock"]).set_index("d").sort_index(); return x[~x.index.duplicated()]
L={m:lme(m) for m in ("Cu","Al","Zn","Ni","Pb","Sn")}
for m,x in L.items():
    print(m,len(x),x.index[0].date(),x.index[-1].date(),x.iloc[-1].to_list(),"saut max stock",x.stock.pct_change().abs().max())
    x["stock"]=x.stock.where(x.stock>0); x["stock"]=x.stock.where((x.stock/x.stock.rolling(3,min_periods=1).median()-1).abs()<.3).ffill(); S["lme_"+m]=caler(x.stock,1); S["spread_"+m]=caler((x.cash-x.m3)/x.cash,1)
# --- sécheresse
from urllib.parse import quote
fips={"IA":19,"IL":17,"IN":18,"MN":27,"NE":31,"KS":20,"OK":40,"TX":48}
for k,c in fips.items():
    f=f"{D}dm_{k}.csv"
    if not os.path.exists(f): subprocess.run(["curl","-sL","-m","60","-o",f,f"https://usdmdataservices.unl.edu/api/StateStatistics/GetDSCI?aoi={c}&startdate=1/1/2000&enddate=1/1/2027&statisticsType=1"])
dm=pd.concat({k:pd.read_csv(f"{D}dm_{k}.csv").pipe(lambda x:pd.Series(x.DSCI.to_numpy(float),pd.to_datetime(x.MapDate.astype(str)))) for k in fips},axis=1).sort_index(); print("sécheresse",dm.shape,dm.index[-1])
S["dsci_mais"]=caler(dm[["IA","IL","IN","MN","NE"]].mean(axis=1),3); S["dsci_ble"]=caler(dm[["KS","OK","TX"]].mean(axis=1),3)
# --- Niño hebdo
r=[]
for l in open(D+"wksst.txt").read().splitlines():
    m=re.match(r"\s*(\d\d[A-Z]{3}\d{4})(.*)",l)
    if m:
        v=re.findall(r"-?\d+\.\d",m[2]); r.append((pd.to_datetime(m[1],format="%d%b%Y"),float(v[5])))
nn=pd.Series(dict(r)); print("nino",nn.index[-1],nn.tail(3).to_list()); S["nino"]=caler(nn.rolling(13).mean(),9)
# --- Chine : enquête officielle auprès des industriels (solde national OCDE/FRED, tiré du PMI NBS), connue en fin du mois ; datée 2 mois après le 1er du mois de référence
q=pd.read_csv(D+"f_CHNBSCICP02STSAM.csv",index_col=0,parse_dates=True).iloc[:,0]; print("Chine",q.index[-1],q.tail(3).to_list())
z=(q-q.rolling(12).mean()).dropna(); z.index=z.index+pd.offsets.MonthEnd(0); dern=z.index[-1]; z=caler(z,35); z[z.index>dern+pd.Timedelta(days=90)]=np.nan; S["pmi_chine"]=z
# --- WASDE
w=pd.read_csv(D+"wasde.csv",parse_dates=["date"]).dropna(subset=["stock","use"]); w["m"]=w.date.dt.to_period("M"); w=w.drop_duplicates(["m","c"])
for c in ("CORN","SOYB","WEAT"):
    x=w[w.c==c].set_index("date"); su=x.stock/x.use; rv=(su-(x.stock_av/x.use_av)).where(x.n.astype(str)=="4",0).fillna(0)
    S["wasde_rev_"+c]=caler(rv.round(5),1)
    mo=pd.Series(su.to_numpy(),x.m); v=pd.concat([pd.Series(mo.reindex(mo.index-12*k).to_numpy(),mo.index) for k in range(1,6)],axis=1)
    S["wasde_niv_"+c]=caler(pd.Series((mo/v.mean(axis=1)-1).to_numpy(),x.index),1)
jw=pd.DatetimeIndex(sorted(w[w.c=="CORN"].date.unique())); S["jour_wasde"]=pd.Series(I.isin(jw).astype(float),I)
S["pub_wasde"]=caler(pd.Series(range(len(jw)),jw,dtype=float),1)
# --- cultures
c=pd.read_csv(D+"cultures.csv",parse_dates=["date"])
for k in ("CORN","SOYB","WWHEAT","SWHEAT"):
    s=c[c.c==k].set_index("date")["ge"]; s=s[~s.index.duplicated()]
    p=pd.Series(s.reindex(s.index-pd.Timedelta(days=28),method="nearest",tolerance=pd.Timedelta(days=3)).to_numpy(),s.index)
    y=caler(s-p,1); q=caler(pd.Series(s.index.asi8.astype(float),s.index),1); age=(I.asi8-q.to_numpy())/8.64e13*(1 if s.index.dtype=="datetime64[ns]" else 1)
    u=pd.Series(pd.DatetimeIndex(s.index),s.index); q=pd.Series(pd.NaT,I); pos=s.index.searchsorted(I-pd.Timedelta(days=1),side="right")-1
    d=pd.Series([(I[i]-s.index[j]).days if j>=0 else 999 for i,j in enumerate(pos)],I)
    S["ge4_"+k]=y.where(d<=9,np.nan); S["ge_"+k]=caler(s,1).where(d<=9)
S=pd.DataFrame(S); S.to_pickle(D+"signaux.pkl"); print(S.loc["2010":].describe().T[["count","mean","std","min","max"]].to_string())
