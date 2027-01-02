import sys,os; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
import numpy as np, pandas as pd
D="/tmp/nuit/agents/seance/hist/"; NY="America/New_York"; PA="Europe/Paris"; LO="Europe/London"; TK="Asia/Tokyo"
ns64=lambda x: np.asarray(pd.DatetimeIndex(x).as_unit("ns").asi8)
def raw_hist(pair):
    import zipfile,glob
    L=[]
    for f in sorted(glob.glob(D+pair+"_20*.zip")):
        if os.path.getsize(f)<5000: continue
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        d=pd.read_csv(z.open(n),sep=";",header=None,names=["t","o","h","l","c","v"]); d.index=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); L.append(d[["o","h","l","c"]].astype("float64"))
    d=pd.concat(L).sort_index(); d=d[~d.index.duplicated()]
    a,b=d[:"2018-12-31"],d["2019-01-01":]
    ia=a.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
    ib=(b.index+pd.Timedelta(hours=5)).tz_localize(LO,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
    d=pd.concat([a.set_axis(ia),b.set_axis(ib)]); d=d[d.index.notna()]; d=d[~d.index.duplicated()].sort_index(); return d
def construire():
    n=pd.read_pickle("/home/claude/data/nq.pkl"); n.index=n.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC"); n=n[n.index.notna()]; n=n[~n.index.duplicated()].sort_index()
    h=raw_hist("NSXUSD")[:n.index[0]]
    k=pd.concat([h.assign(k=0,v=0.).rename(columns=dict(o="open",h="high",l="low",c="close")), n[["open","high","low","close"]].assign(k=pd.factorize(n.contract)[0]+1,v=n.volume)])
    k=k[~k.index.duplicated()].sort_index(); k.to_pickle(D+"NQ_long.pkl"); return k
class M:
    def __init__(s,c,k=None,stale=30):
        s.t=ns64(c.index); s.c=c.to_numpy(float); s.k=None if k is None else k.to_numpy(); s.st=stale*60*10**9
    def i(s,T):
        T=pd.DatetimeIndex(T); ok=T.notna(); q=ns64(T.tz_convert("UTC")) ; j=np.searchsorted(s.t,q,"left")-1
        bad=(~ok)|(j<0); j=np.where(bad,0,j); bad|=(q-s.t[j])>s.st; return j,bad
    def p(s,T):
        j,b=s.i(T); return np.where(b,np.nan,s.c[j])
    def r(s,A,B):
        """gain de A à B ; NaN si prix absent ou contrat différent"""
        ja,ba=s.i(A); jb,bb=s.i(B); x=s.c[jb]/s.c[ja]-1; bad=ba|bb
        if s.k is not None: bad|=s.k[ja]!=s.k[jb]
        return np.where(bad,np.nan,x)
def a(jours,hm,tz=NY,dj=0,plus=0):
    """horodatage local : jours + dj, heure hm 'HH:MM', plus minutes"""
    h,m=map(int,hm.split(":")); d=pd.DatetimeIndex(jours).normalize()+pd.Timedelta(days=dj,hours=h,minutes=m+plus)
    return d.tz_localize(tz,ambiguous="NaT",nonexistent="NaT")
J=I[I>="2010-11-16"]
def court(jours):
    o=[]
    for d in jours:
        b=False
        if d.month==11 and d.dayofweek==4 and 23<=d.day<=29: b=True
        if d.month==12 and d.day==24: b=True
        if d.month==7 and d.day==3 and d.dayofweek<4: b=True
        o.append(b)
    return np.array(o)
COURT=pd.Series(court(J),J)
def taille(m,p=1.,cible=.05,maxi=2.):
    v=m.rolling(63,min_periods=40).std().shift(1)*252**.5
    return (cible/(v*p**.5)).clip(upper=maxi)
NQ=None
def nq():
    global NQ
    if NQ is None:
        d=pd.read_pickle(D+"NQ_long.pkl") if os.path.exists(D+"NQ_long.pkl") else construire()
        NQ=(M(d.close,d.k),d)
    return NQ
S=lambda x,i=J: pd.Series(np.asarray(x,float),i)
def frais_nq(T,jours=J):
    px=pd.Series(nq()[0].p(T),jours).ffill(); pt=np.where(jours>=pd.Timestamp("2018-01-01"),1.25,.75)
    return np.maximum(pt/px,.5e-4)
def fx(s):
    d=pd.read_pickle(D+s+".pkl"); m=(d.bid.astype(float)+d.ask.astype(float))/2; m.index=m.index.tz_localize("UTC"); return m,d
COUT_FX=dict(EURUSD=1e-4,USDJPY=1e-4,GBPUSD=1.4e-4,AUDUSD=1.4e-4)
def final(sig,ret,m,cout,p,nb=1.):
    """sig : -1/0/1 par jour ; ret : gain du marché pendant le trade ; m : mouvement pour la taille ; rend idee(f)"""
    w=taille(m,p); sg=sig.fillna(0); ok=sg.ne(0)&w.notna()
    def idee(f): return (w*(sg*ret.fillna(0)-sg.abs()*cout*nb*f)).where(ok,0).fillna(0)
    return idee
def attribuer(g,dates):
    """reporte un gain daté (date locale) sur la première séance US >= date"""
    x=pd.Series(np.asarray(g,float),pd.DatetimeIndex(dates)); j=I.searchsorted(x.index,"left"); k=j<len(I); return x[k].groupby(I[j[k]]).sum().reindex(I).fillna(0)
def stat(idee,nom=""):
    g=idee(0); a_=g[g!=0]; return f"   [{nom}] trades {len(a_)}, gain brut moyen {1e4*a_.mean():.1f} pb du capital, réussite {100*(a_>0).mean():.0f} %, t {a_.mean()/a_.std()*len(a_)**.5:.2f}"
