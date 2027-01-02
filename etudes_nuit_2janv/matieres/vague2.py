from commun import *
import re,glob
from vague1 import seuil,M02,M03,M04,M06,M08,M10,M11,M13,M15,M18,M21
D="/tmp/nuit/agents/matieres/data/"; p=poche
c=(2*42*P["RB=F"]+42*P["HO=F"]-3*P["CL=F"])/3; ELAN=sg(c-c.shift(63))
HORS=["5019.T","5020.T","5021.T","010950.KS","096770.KS","6505.TW","TOP.BK","MOH.AT","ELPE.AT","NESTE.HE","PKN.WA","ALD.AX","VEA.AX"]
def rend(T):
    q=prix(T); x=q.pct_change(fill_method=None); return x.where(x.abs()<.5).where(q.notna()&q.shift(1).notna())
FO=rend(HORS+["IXC","EQT","RRC","CNX","AR"])
def V01(f): return p(RAFF-X.XLE,ELAN,f,**PA)
def V02(f): return p(FO[HORS].mean(axis=1)-FO.IXC,ELAN.shift(1),f,cout=1e-3,pret=.01)
def ceinture():
    r={}
    for f in sorted(glob.glob(D+"prev/StatesCooling_*.txt")):
        t=open(f).read(); h=re.search(r"Region\|(.*)",t)
        if not h: continue
        j=[pd.Timestamp(x) for x in h[1].split("|")[:7]]; d=pd.Timestamp(f[-12:-4])
        v=[[float(a) for a in re.search(rf"^{e}\|(.*)",t,re.M)[1].split("|")[:7]] for e in ("IA","IL","IN","MN","NE")]
        if j[0]==d and np.min(v)>-90: r[d]=pd.Series(np.mean(v,axis=0),j)
    s={}
    for d in r:
        v=d-pd.Timedelta(days=1)
        if v in r: a,b=r[d].align(r[v],join="inner"); s[d]=(a-b).sum()
    s=pd.Series(s); s=s.groupby(I[np.minimum(I.searchsorted(s.index),len(I)-1)]).sum(); print("révisions ceinture de maïs",len(s),s.std())
    return s
def V03(f):
    s=CEINT; sd=s.rolling(252,min_periods=40).std(); z=seuil(s,sd).reindex(I).fillna(0); z=z.where(pd.Series(I.month.isin([6,7,8]),I),0)
    return panier2([p(E[k],z,f,cible=.15,**CE) for k in ("CORN","SOYB")])
def panier2(g): return pd.concat(g,axis=1).fillna(0).mean(axis=1)        # cible déjà fixée à 15 %, pas de remise à l'échelle
def V04(f): return p(X.FCG-X.XLE,seuil(S.prev_rev,S.prev_rev.rolling(252,min_periods=120).std()),f,**PA)
def V05(f): return p(FO[["EQT","RRC","CNX","AR"]].mean(axis=1)-X.XLE,-sg(S.gaz_residu4),f,**PA)
def V06(f): return panier([g(f) for g in (M02,M03,M04,M06,M08,M10,M11,M13,M15,M18,M21)])
def pluie(n):
    L=open(D+n).read().split("-END HEADER-")[1].strip().splitlines(); x=pd.read_csv(io.StringIO("\n".join(L))); x.index=pd.to_datetime(x.YEAR.astype(str)+x.DOY.astype(str).str.zfill(3),format="%Y%j")
    s=x.PRECTOTCORR.where(x.PRECTOTCORR>-90).ffill(limit=5); q=s.rolling(90).sum(); n=pd.concat([pd.Series(q.reindex(q.index-pd.DateOffset(years=k)).to_numpy(),q.index) for k in range(1,11)],axis=1).mean(axis=1)
    z=(q/n-1).dropna(); z.index=z.index+pd.Timedelta(days=5); return z.reindex(z.index.union(I)).ffill().reindex(I)
def cafe():
    b=brut(["KC=F"]); v=b["Volume"]["KC=F"].reindex(I); r=prix(["KC=F"])["KC=F"].pct_change(fill_method=None); rat=(v/v.shift(1).replace(0,1)); n=0
    for m in pd.period_range("2005-01",I[-1],freq="M"):
        if m.month in (3,5,7,9,12):
            k=np.where((I>=m.start_time)&(I<=m.end_time))[0]
            if len(k)>10: j=k[np.nanargmax(rat.iloc[k].fillna(0))]; r.iloc[max(0,j-1):j+2]=0.; n+=1
    print("échéances café retirées",n,"plus gros mouvements restants",r["2011":].abs().nlargest(4).round(3).to_dict()); return r
def V07(f): return panier([p(CAFE,-sg(PC),f,cout=3e-4,pret=.01),p(E.CANE,-sg(PS),f,**CE)])
def V08(f): return p(E.USO,DEM,f,**EN)
def V09(f): return p(E.USO,PRO,f,**EN)
def V10(f): return p(E.GLD,TON,f,cout=1e-4,pret=.01)
if __name__=="__main__":
    import pickle
    CEINT=ceinture(); PC,PS,CAFE=pluie("np_cafe.csv"),pluie("np_sucre.csv"),cafe()
    H=pickle.load(open(D+"hebdo.pkl","rb")); e=lambda k:pd.Series({pd.Timestamp(a):b for a,b in H[k][2] if b is not None},dtype=float).sort_index()
    def cal(s,r): s=s.dropna(); s.index=s.index+pd.Timedelta(days=r); return s.reindex(s.index.union(I)).ffill().reindex(I)
    q=(e("PET.WGFUPUS2.W")+e("PET.WDIUPUS2.W")).rolling(4).mean().dropna(); n=pd.concat([pd.Series(q.reindex(q.index-pd.Timedelta(days=365.25*k),method="nearest",tolerance=pd.Timedelta(days=4)).to_numpy(),q.index) for k in range(1,6)],axis=1).mean(axis=1)
    DEM=sg(cal(q/n-1,6)); o=e("PET.WCRFPUS2.W"); g=np.log(o).diff(13); PRO=-sg(cal(g-g.rolling(104).mean(),6))
    t=pd.read_excel(D+"gld_t2.bin",sheet_name=1); t=pd.Series(pd.to_numeric(t["Tonnes of Gold"],errors="coerce").to_numpy(),pd.to_datetime(t.iloc[:,0],format="%d-%b-%Y")).dropna(); print("GLD tonnes",t.index[0],t.index[-1],len(t))
    TON=sg(cal(t.diff(20),1))
    for k,n in {"V01":"élan de la marge, raffineurs US-XLE","V02":"élan de la marge, raffineurs hors US-IXC","V03":"canicule prévue, maïs et soja","V04":"révision météo, FCG-XLE","V05":"équilibre gazier, producteurs-XLE","V06":"panier de toutes les règles de suite","V07":"pluie au Brésil, café et sucre","V08":"demande de carburants, USO","V09":"production US, USO","V10":"tonnes de GLD, or"}.items():
        try: juger(f"{k} {n}",globals()[k])
        except Exception as x: print(k,"ERREUR",repr(x))
