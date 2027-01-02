import sys; sys.path.insert(0,"/tmp/nuit/agents/fixings/src"); sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
from serie import serie
import holidays, pickle
CN,BO,FR,SG="Asia/Shanghai","Asia/Kolkata","Europe/Berlin","Asia/Singapore"
Y=range(2008,2028); HN=holidays.NYSE(years=Y); HL=holidays.UnitedKingdom(subdiv="ENG",years=Y); HC=holidays.China(years=Y); HD=holidays.Germany(years=Y)
W=pd.bdate_range("2009-03-16","2026-11-13")
jours=lambda *h: pd.DatetimeIndex([d for d in W if all(d.date() not in x for x in h)])
NYJ=jours(HN); NYJ=NYJ[~court(NYJ)]; LOJ=jours(HL); CNJ=jours(HC); FRJ=pd.DatetimeIndex([d for d in W if not (d.month==1 and d.day==1) and not (d.month==12 and d.day in (25,26)) and not (d.month==5 and d.day==1) and d.date() not in (pd.Timestamp(0).date(),)])
_c={}
def mar(p):
    if p not in _c: _c[p]=M(fx(p)[0]) if p in ("EURUSD","GBPUSD","AUDUSD","USDJPY") else M(serie(p).c)
    return _c[p]
def R_(p,A,B):
    """gain de A à B ; WTI absent -> Brent, même heure"""
    r=mar(p).r(A,B)
    if p=="WTIUSD":
        b=mar("BCOUSD").r(A,B); r=np.where(np.isnan(r),b,r)
    return r
COUT=dict(XAUUSD=1e-4,XAGUSD=2.5e-4,WTIUSD=2e-4,BCOUSD=2.5e-4,EURUSD=1e-4)
PER=((2009,2010),(2011,2018),(2019,2022),(2023,2026))
def seuil(x,k=1.):
    x=pd.Series(np.asarray(x,float)); s=x.rolling(63,min_periods=40).std().shift(1); return np.where(x.abs()>k*s,np.sign(x),0)
def regle(j,sig,brut_,m,cout,p,sortie=None):
    """j : jours ; sig : -1/0/1 ; brut_ : gain du marché pour une position de +1 (somme des jambes) ; m : mouvement servant à la taille ; cout : total par trade"""
    w=taille(pd.Series(np.asarray(m,float),j).ffill(),p); s=np.nan_to_num(np.asarray(sig,float)); b=np.asarray(brut_,float); ok=(s!=0)&~np.isnan(b)&w.notna().to_numpy(); d=j if sortie is None else sortie
    f=lambda k: attribuer(np.where(ok,w.fillna(0)*(s*np.nan_to_num(b)-np.abs(s)*cout*k),0),d)
    f.t=pd.Series(np.where(ok,s*np.nan_to_num(b),np.nan),j).dropna(); f.cout=cout; f.w=w; return f
def detail(f):
    t=f.t; o=[]
    for a_,b_ in PER:
        x=t[(t.index.year>=a_)&(t.index.year<=b_)]; o.append(f"{a_%100:02d}-{b_%100:02d} {1e4*x.mean():+.1f} pb (t {x.mean()/x.std()*len(x)**.5:+.1f}, n {len(x)})" if len(x)>5 else f"{a_%100:02d}-{b_%100:02d} -")
    return "      brut par trade, frais "+f"{1e4*f.cout:.1f} pb : "+" | ".join(o)
RES={}
def go(nom,f):
    r=juger(nom,f); print(detail(f),flush=True); RES[nom]=dict(ok=r[0],d=r[1],s=r[2],g=f(1),t=f.t,cout=f.cout); return f
