from outils import *
from juge import brut, panier
def t(z): z=z.dropna(); return f"{1e4*z.mean():+6.1f} (t {z.mean()/z.std()*len(z)**.5:+.1f}, n {len(z)})"
PER=(("99-2010",None,"2010"),("2011-18","2011","2018"),("2019-22","2019","2022"),("2023-26","2023",None))
def ligne(nom,x): print(f"      {nom:40s}"," | ".join(f"{k} {t(x[a_:b_])}" for k,a_,b_ in PER if len(x[a_:b_])>3),flush=True)
# ---- 23 course au cash hors US
H="/tmp/nuit/agents/bourses/hist/"; PA_="Europe/Paris"
def dd(s): return pd.Timestamp(s)
PL={"GRXEUR":("^GDAXI",PA_,"09:00","17:30",1.5e-4,lambda j:np.full(len(j),2)),
    "FRXEUR":("^FCHI",PA_,"09:00","17:30",1.5e-4,lambda j:np.where(j<dd("2014-10-06"),3,2)),
    "UKXGBP":("^FTSE","Europe/London","08:00","16:30",1.5e-4,lambda j:np.where(j<dd("2014-10-06"),3,2)),
    "JPXJPY":("^N225","Asia/Tokyo","09:00","15:00",2e-4,lambda j:np.where(j<dd("2019-07-16"),3,2)),
    "AUXAUD":("^AXJO","Australia/Sydney","10:00","16:00",2e-4,lambda j:np.where(j<dd("2016-03-07"),3,2)),
    "HKXHKD":("^HSI","Asia/Hong_Kong","09:30","16:00",2.5e-4,lambda j:np.full(len(j),2))}
IDX=brut([v[0] for v in PL.values()]+["^STOXX50E"])["Close"]
def serie_(p):
    f=H+p+".pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    sp=__import__("importlib.util",fromlist=["x"]); s=sp.spec_from_file_location("bb","/tmp/nuit/agents/bourses/src/base.py"); m=sp.module_from_spec(s); s.loader.exec_module(m); return m.en_utc(m.brut_hist(p))
def a_(j,hm,tz,plus=0):
    h,m=map(int,hm.split(":")); return (pd.DatetimeIndex(j).normalize()+pd.Timedelta(hours=h,minutes=m+plus)).tz_localize(tz,ambiguous="NaT",nonexistent="NaT")
def attrib(x):
    x=x.dropna(); i=I.searchsorted(x.index,"left"); k=i<len(I); return x[k].groupby(I[i[k]]).sum().reindex(I).fillna(0)
def places(dec=0,montrer=True):
    L1,L2=[],[]
    for p,(tk,tz,ho,hc,c,kf) in PL.items():
        y=IDX[tk].dropna(); y=y[y.index.dayofweek<5]
        if p=="GRXEUR": e=IDX["^STOXX50E"].reindex(y.index).ffill(); r=y.pct_change(); rr=e.pct_change(); z=(y.index>=dd("2020-06-15"))&(y.index<=dd("2023-12-01")); cc=r.where(~z,rr)
        else: cc=y.pct_change()
        j=y.index; cc=cc-CASH.reindex(j).ffill().fillna(0); u=M(serie_(p)); se=pd.Series(u.r(a_(j,ho,tz,1),a_(j,hc,tz)),j); se=se.where(se.abs()<.2)
        m=j.to_period("M"); rest=pd.Series(1,j)[::-1].groupby(m[::-1]).cumsum()[::-1]-1; der=m[-1]; k=pd.Series(kf(j),j)+dec; v=(rest==k)&(m!=der); l=v.shift(1,fill_value=False)
        et=lambda x:x.rolling(63,min_periods=40).std().shift(1)*252**.5
        w=(.025/(et(cc)*.096**.5)).clip(upper=1.)
        gs=-se.where(v); gl=cc.where(l); g=gs.fillna(gl); 
        if montrer: ligne(p+" vente séance (brut)",gs.dropna()); ligne(p+" achat jusqu'au lendemain (brut)",gl.dropna())
        for f,L in ((1,L1),(2,L2)): L.append(attrib((w*(g-c*f)).where(g.notna()&w.notna())))
    return sum(L1),sum(L2)
if __name__=="__main__":
    x1,x2=places(); juger("rdv23 course au cash, 6 places etrangeres",lambda f:x1 if f==1 else x2); GAINS["rdv23"]=x1
    # ---- 24
    spa=prix(["SPY"]).SPY.pct_change(fill_method=None)-CASH; mo=pd.Series(I.to_period("M"),I); un=pd.Series(1,I); rg=un.groupby(mo.to_numpy()).cumsum(); rs=(un[::-1].groupby(mo[::-1].to_numpy()).cumsum()[::-1]-1).where(I<"2026-12-01")
    k=pd.Series(np.where(I<dd("2017-09-05"),3,np.where(I<dd("2024-05-28"),2,1)),I); pos=pd.Series(0.,I); pos[(rs>=k+1)&(rs<=k+5)]=-1; pos[(rs<=k)|(rg<=3)]=1
    v=spa.rolling(63,min_periods=40).std().shift(1)*252**.5; w=(.05/v).clip(upper=2).fillna(0); p_=pos*w
    juger("rdv24 course au cash, calendrier de l'article",lambda f:p_*spa.fillna(0)-p_.diff().abs().fillna(0)*1e-4*f); GAINS["rdv24"]=p_*spa.fillna(0)-p_.diff().abs().fillna(0)*1e-4
    ligne("séances vendues (gain brut du vendeur)",-spa[pos<0]); ligne("séances achetées",spa[pos>0]); ligne("toutes",spa)
    # ---- 25
    sp=prix(["SPY"]).SPY.reindex(J); c=sp[V3]; sg=np.sign(c.pct_change()); L=pd.DatetimeIndex([J[jj[x]+1] for x in V3 if jj[x]+1<len(J)]); sg=pd.Series(sg.to_numpy()[:len(L)],L).reindex(J)
    y=R(SP,T("09:31"),T("11:00")); go("rdv25 assignations du lundi",(sg*y).where(sg.notna()&sg.ne(0)),y,.048,FS)
    # ---- 26
    G1,B1=pd.read_pickle(ICI+"data/vague1.pkl"); 
    import json
    nb={"rdv01":2,"rdv06":2,"rdv13":2}
    def tout(f):
        # frais x2 : on retire une deuxième fois les frais de chaque règle = taille x frais ; approchés par les jours joués
        L=[]
        for n,g in G1.items():
            g=g.reindex(I).fillna(0)
            if f==2:
                F=(FN if "Nasdaq" in n else FS).reindex(I).ffill().fillna(0); ta=1.5; g=g-g.ne(0)*F*nb.get(n[:5],1)*ta
            L.append(g)
        return panier(L)
    juger("rdv26 les 21 regles ensemble, sans tri",tout)
    pd.to_pickle(GAINS,ICI+"data/vague2.pkl")
