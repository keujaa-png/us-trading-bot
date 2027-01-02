# Outils communs du dossier yen
import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from gotobi import *          # JP, jours_gotobi, rend, idee, M, a, taille, attribuer, juger, TK, NY, LO, I ...
from series import longue as serie, Y
C={}
def prix_m(p):
    if p not in C: C[p]=M(pd.read_pickle(D+"USDJPY_long.pkl") if p=="USDJPY" else serie(p))
    return C[p]
# financement : taux du mois précédent (prudence), en fraction par jour
_us=pd.read_csv(Y+"data/DFF.csv",index_col=0,parse_dates=True).iloc[:,0]; _jp=pd.read_csv(Y+"data/IRSTCI01JPM156N.csv",index_col=0,parse_dates=True).iloc[:,0]
_e=(_us.resample("MS").mean()-_jp.reindex(pd.date_range("2000-01-01","2027-01-01",freq="MS")).ffill()).dropna(); ECART=_e.copy(); ECART.index=ECART.index+pd.DateOffset(months=1)
def ecart(d): return ECART.reindex(pd.DatetimeIndex(d).to_period("M").to_timestamp()).ffill().to_numpy()/100
def nuits(A,B):
    """jours d'intérêts gagnés entre A et B : chaque 17h New York du lundi au vendredi = 1, mercredi = 3"""
    A,B=pd.DatetimeIndex(A).tz_convert(NY),pd.DatetimeIndex(B).tz_convert(NY)
    cum=lambda T: _cumul(T)
    return cum(B)-cum(A)
_jj=pd.date_range("1999-12-27","2027-02-01"); _pd=np.array([1,1,3,1,1,0,0])[_jj.dayofweek]; _cs=pd.Series(np.cumsum(_pd),_jj)
def _cumul(T):
    d=T.tz_localize(None).normalize(); ap=(T.hour>=17); c=_cs.reindex(d).to_numpy(float); return c-np.where(ap,0,_pd_de(d))
def _pd_de(d): return np.array([1,1,3,1,1,0,0])[np.nan_to_num(d.dayofweek).astype(int)]
def finance(A,B): return ecart(pd.DatetimeIndex(B).tz_convert(TK).tz_localize(None))*nuits(A,B)/360
lun=JP.dayofweek==0
def bornes(h1="00:00",h2="09:55"):
    """entrée (lundi 7h15 si l'entrée est avant l'ouverture), sortie"""
    A=ns64(a(JP,h1,TK,0,1).tz_convert("UTC"))
    if h1<"07:15": A=np.where(lun,ns64(a(JP,"07:15",TK).tz_convert("UTC")),A)
    return pd.DatetimeIndex(A).tz_localize("UTC"),a(JP,h2,TK)
PER=((2001,2010),(2011,2018),(2019,2022),(2023,2026))
def tpb(x):
    x=np.asarray(x,float); x=x[~np.isnan(x)]; return (1e4*x.mean(),x.mean()/x.std()*len(x)**.5,len(x)) if len(x)>5 and x.std()>0 else (np.nan,np.nan,len(x))
FAITS=set()
try:
    import csv as _c
    FAITS={x[3] for x in _c.reader(open("/tmp/nuit/journal.csv")) if len(x)>3}
except OSError: pass
_juger=juger
def juger(nom,f,montrer=True):
    """n'inscrit pas deux fois le même essai au journal"""
    if nom in FAITS:
        if montrer: print(nom,"(deja au journal)")
        return None
    return _juger(nom,f,montrer)
def perpb(nom,x,an,unite="pb/op"):
    print(f"   {nom:44s}"+" | ".join(f"{i}-{str(j)[2:]} {m:+5.1f} (t {t:+.1f}, n {n})" for i,j in PER for m,t,n in [tpb(x[(an>=i)&(an<=j)])]),unite,flush=True)
def regle(nom,r,g,p,cout,sens=1,fin=None,cible=.03,jours=JP,m=None,montrer=True):
    """r : mouvement du marché pendant la fenêtre, g : jours actifs, fin : financement gagné par un ACHETEUR"""
    r=np.asarray(r,float); g=np.asarray(g,bool); y=sens*(r+(0 if fin is None else fin))
    mv=pd.Series(r if m is None else m,jours); mv=mv.where(~(jours.dayofweek==0)).ffill() if m is None else mv
    w=taille(mv,p,cible); ok=g&~np.isnan(r)&w.notna().to_numpy()
    f=lambda k: attribuer((w*(np.nan_to_num(y)-np.asarray(cout)*k)).where(ok,0).fillna(0),jours)
    res=juger("yen "+nom,f,montrer=montrer)
    if montrer: perpb("brut par opération (financement compris)",np.where(g,y,np.nan),jours.year)
    return f,res
