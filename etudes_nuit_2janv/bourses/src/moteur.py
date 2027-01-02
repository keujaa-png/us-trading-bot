"""Moteur commun des règles B01-B18 (et vague 2). Prix, calendriers, clôtures locales, taille, frais, blocs."""
from base import *; import importlib.util
sp=importlib.util.spec_from_file_location("seb","/tmp/nuit/agents/seance/src/base.py"); seb=importlib.util.module_from_spec(sp); sp.loader.exec_module(seb); M,a,taille,attribuer=seb.M,seb.a,seb.taille,seb.attribuer
YH={"JP":"^N225","HK":"^HSI","AU":"^AXJO","DE":"^GDAXI","FR":"^FCHI","UK":"^FTSE"}; PR={"JP":"JPXJPY","HK":"HKXHKD","AU":"AUXAUD","DE":"GRXEUR","FR":"FRXEUR","UK":"UKXGBP"}
TZ={"JP":TK,"HK":HKT,"AU":SY,"DE":PA,"FR":PA,"UK":LO}; DEB,FINH=pd.Timestamp("2010-11-16"),pd.Timestamp("2026-11-12")
ESTX0,ESTX1=pd.Timestamp("2020-06-13"),pd.Timestamp("2023-12-02")
_y=brut(list(YH.values()),"2009-01-01")
OFF={m:_y["Close"][t].dropna()["2009-01-01":"2026-12-28"] for m,t in YH.items()}
# dates fantômes : indice officiel rigoureusement inchangé
OFF={m:s[s.diff().ne(0)] for m,s in OFF.items()}
CAL={m:s.index for m,s in OFF.items()}                       # séances locales, calendrier complet
def jours(m,sans_demi=True):
    j=CAL[m]; j=j[(j>=DEB)&(j<=FINH)]
    if sans_demi and m!="JP": j=j[~((j.month==12)&j.day.isin([24,31]))]
    return j
U={m:M(serie(p)) for m,p in PR.items()}
SPX=None
def spx():
    global SPX
    if SPX is None:
        f=H+"SPX.pkl"
        if not os.path.exists(f):
            L=[]
            for g in sorted(glob.glob(S_+"SPXUSD_20*.zip")):
                if os.path.getsize(g)<5000: continue
                z=zipfile.ZipFile(g); n=[x for x in z.namelist() if x.endswith(".csv")][0]; d=pd.read_csv(z.open(n),sep=";",header=None,names=["t","o","h","l","c","v"]); d.index=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); L.append(d.c.astype(float))
            d=pd.concat(L).sort_index(); en_utc(d[~d.index.duplicated()]).to_pickle(f)
        SPX=M(pd.read_pickle(f))
    return SPX
HC={"JP":"15:00","HK":"16:00","AU":"16:00","DE":"17:30","FR":"17:30","UK":"16:30"}; AUCT={"JP":0,"HK":0,"AU":10,"DE":5,"FR":5,"UK":5}
JP30=pd.Timestamp("2024-11-05")
def T(m,j,hm,dj=0,plus=0):
    """hm 'HH:MM' ou 'C' (clôture locale) ou 'F' (fixing de clôture) ; plus en minutes"""
    if hm in("C","F"):
        x=a(j,HC[m],TZ[m],dj,plus+(AUCT[m] if hm=="F" else 0)); 
        if m=="JP": x=pd.DatetimeIndex(np.where(j>=JP30,ns64(a(j,"15:30",TK,dj,plus).tz_convert("UTC")),ns64(x.tz_convert("UTC")))).tz_localize("UTC")
        return x
    return a(j,hm,TZ[m],dj,plus)
P=lambda m,t: U[m].p(t)
def prec(m,j):
    """séance locale précédente (calendrier complet) de chaque jour"""
    c=CAL[m]; i=c.searchsorted(j,"left")-1; return c[i]
def suiv(m,j,n=1):
    c=CAL[m]; i=c.searchsorted(j,"left")+n; ok=i<len(c); return pd.DatetimeIndex(np.where(ok,c[np.minimum(i,len(c)-1)],np.datetime64("NaT")))
def cout(m,j,px):
    px=pd.Series(px,j).ffill().bfill().to_numpy()
    if m=="JP": return np.maximum(2e-4,6/px)
    if m=="HK": return np.full(len(j),2.5e-4)
    if m=="AU": return np.maximum(2e-4,1.2/px)
    if m=="DE": e=(j>=ESTX0)&(j<ESTX1); return np.where(e,np.maximum(1.5e-4,1.1/px),1.5e-4)
    return np.full(len(j),1.5e-4)
def _base(m):
    o=OFF[m]; c=pd.Series(P(m,T(m,o.index,"C")),o.index); return np.log(c/o)
BASE={}
def saut(m,j0,j1):
    """vrai si l'écart au comptant change de plus de 40 pb entre les clôtures j0 et j1 (échéance, détachement) ou si l'indice du fichier change"""
    if m not in BASE: BASE[m]=_base(m)
    b=BASE[m]; x=(b.reindex(pd.DatetimeIndex(j1)).to_numpy()-b.reindex(pd.DatetimeIndex(j0)).to_numpy()); r=np.abs(x)>.004
    if m=="DE": r|=((j0<ESTX0)&(j1>=ESTX0))|((j0<ESTX1)&(j1>=ESTX1))
    return r
def et(x,j,n=63):
    return pd.Series(np.asarray(x,float),j).rolling(n,min_periods=40).std().shift(1).to_numpy()
class Trade:
    """un marché : jours j, sens s (-1,0,1), gain du marché r pendant le trade, mouvement m pour la taille, coût, date de sortie"""
    def __init__(t,m,j,s,A,B,p,sortie=None,nuit=None,cible=.05,bloc=None):
        t.m,t.j=m,j; r=U[m].r(A,B); 
        t.r=r; w=taille(pd.Series(r,j).ffill() if False else pd.Series(r,j),p,cible).ffill(limit=5); px=P(m,A); t.c=cout(m,j,px)
        s=np.nan_to_num(np.asarray(s,float)); ok=~np.isnan(r)&w.notna().to_numpy()
        if nuit is not None: bad=saut(m,nuit[0],nuit[1]); t.annules=int((bad&(s!=0)).sum()); ok&=~bad
        else: t.annules=0
        t.s=np.where(ok,s,0); t.w=w.fillna(0).to_numpy(); t.sortie=pd.DatetimeIndex(j if sortie is None else sortie)
    def g(t,f): return attribuer(t.w*(t.s*np.nan_to_num(t.r)-np.abs(t.s)*t.c*f),t.sortie)
    def table(t): k=t.s!=0; return pd.DataFrame({"m":t.m,"x":t.s[k]*t.r[k],"c":t.c[k],"w":t.w[k]},index=t.j[k])
EU=("DE","FR","UK"); BLOC={"JP":"JP","HK":"HK","AU":"AU","DE":"EU","FR":"EU","UK":"EU"}
def combiner(L):
    """somme des blocs / racine(nombre de blocs) ; bloc Europe = moyenne des marchés présents dans la règle"""
    b={}
    for t in L: b.setdefault(BLOC[t.m],[]).append(t)
    n=len(b); nb={k:len(v) for k,v in b.items()}
    return lambda f: sum(t.g(f)/nb[BLOC[t.m]] for t in L)/n**.5
PER=(("2011","2018"),("2019","2022"),("2023","2026"))
def rapport(nom,L,detail=True):
    idee=combiner(L); ok,d,s=juger("bourses "+nom,idee); z=pd.concat([t.table() for t in L]).sort_index(); z=z[z.index>="2011"]
    def l(q):
        o=[]
        for a_,b_ in PER:
            x=q[a_:b_]; n=len(x); o.append(f"{1e4*x.x.mean():+6.1f} ({n})" if n else "   -   ")
        return " | ".join(o)
    if len(z):
        # t par date (les marchés du même jour comptent une fois)
        v=z.groupby(z.index).x.mean(); print(f"     brut pb/trade 2011-18 | 2019-22 | 2023-26 : {l(z)} ; frais moyens {1e4*z.c.mean():.1f} pb ; t(brut, par date) {v.mean()/v.std()*len(v)**.5:+.2f} ; réussite {100*(v>0).mean():.0f} % ; taille moy. {z.w.mean():.2f} ; annulés {sum(t.annules for t in L)}")
        if detail and len(L)>1:
            for t in L: q=t.table(); q=q[q.index>="2011"]; print(f"       {t.m}: {l(q)}")
    sys.stdout.flush(); return idee,ok,d,s,z
