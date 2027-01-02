from series import *
import holidays, datetime as dt
D1=pd.Timedelta(days=1)
AN=range(2000,2028)
def cal(c,**k):
    h=holidays.financial_holidays("ECB",years=AN) if c=="ECB" else holidays.country_holidays(c,years=AN,**k)
    H={pd.Timestamp(d) for d in h}
    if c=="MX":                                                                     # fermetures bancaires CNBV en plus
        from holidays.calendars.gregorian import APR
        from dateutil.easter import easter
        for y in AN: e=pd.Timestamp(easter(y)); H|={e-3*D1,e-2*D1,pd.Timestamp(y,11,2),pd.Timestamp(y,12,12)}
    if c in("NO","SE","CZ","CH","DE"): H|={pd.Timestamp(y,12,24) for y in AN}
    if c=="SE": H|={pd.Timestamp(y,12,31) for y in AN}|{max(d for d in pd.date_range(f"{y}-06-19",f"{y}-06-25") if d.dayofweek==4) for y in AN}
    return H
FER=dict(MX=cal("MX"),CA=cal("CA",subdiv="ON"),CH=cal("CH",subdiv="ZH"),NO=cal("NO"),SE=cal("SE"),PL=cal("PL"),HU=cal("HU"),CZ=cal("CZ"),ZA=cal("ZA"),TR=cal("TR"),GB=cal("GB",subdiv="ENG"),NZ=cal("NZ"),AU=cal("AU",subdiv="NSW"),ECB=cal("ECB"))
def ouvres(c,deb="2001-01-02",fin="2026-11-13"): 
    d=pd.date_range(deb,fin); return d[(d.dayofweek<5)&~d.isin(list(FER[c]))]
def dates(c,lst,conv):
    """lst : dates théoriques ; conv : 'suiv', 'prec', 'petrole' (samedi -> avant, dimanche ou férié -> après)"""
    J=ouvres(c,"2000-01-03","2027-12-31"); o=[]
    for d in lst:
        i=J.searchsorted(d); 
        if i<len(J) and J[i]==d: o.append(d); continue
        av=(conv=="prec") or (conv=="petrole" and d.dayofweek==5)
        o.append(J[i-1] if av else J[min(i,len(J)-1)])
    return pd.DatetimeIndex(sorted(set(o)))
mois=[(y,m) for y in range(2001,2027) for m in range(1,13)]
T=lambda y,m,d: pd.Timestamp(y,m,d)
fdm=lambda y,m: T(y,m,1)+pd.offsets.MonthEnd(0)
def decale(c,ds,k):
    """k jours ouvrés plus tard (négatif : plus tôt)"""
    J=ouvres(c,"2000-01-03","2027-12-31"); i=J.searchsorted(ds)+k; return J[i.clip(0,len(J)-1)]
def ech(r):
    if r=="D01": return "MX",dates("MX",[T(y,m,17) for y,m in mois],"suiv")
    if r=="D02": return "MX",dates("MX",[T(y,m,15) for y,m in mois]+[fdm(y,m) for y,m in mois],"prec")
    if r=="D03": return "CA",dates("CA",[T(y,m,25) for y,m in mois],"petrole")
    if r=="D04": return "CA",dates("CA",[fdm(y,m) for y,m in mois],"prec")
    if r=="D05": return "CH",dates("CH",[T(y,m,25) for y,m in mois],"prec")
    if r in("D06","D07","D08"):
        L=[T(y,m,1) for y,m in mois if m in(2,4,6,8,10,12)]+[T(2025,9,1),T(2025,11,1),T(2026,3,1),T(2026,5,2),T(2026,9,1),T(2026,11,1)]
        return "NO",dates("NO",L,"suiv")
    if r=="D09": return "SE",dates("SE",[T(y,m,17 if m in(1,8) else 12) for y,m in mois]+[T(y,m,26) for y,m in mois],"suiv")
    if r in("D11","D13"): c="PL" if r=="D11" else "CZ"; return c,dates(c,[T(y,m,d) for y,m in mois for d in(20,25)],"suiv")
    if r=="D12": return "HU",dates("HU",[T(y,m,d) for y,m in mois for d in(12,20)],"suiv")
    if r=="D14": return "ZA",dates("ZA",[fdm(y,m) for y,m in mois],"prec")
    if r=="D15": return "TR",dates("TR",[T(y,m,28 if y>=2022 else 26) for y,m in mois],"suiv")
    if r=="D16": return "GB",dates("GB",[T(y,m,7) for y,m in mois]+[T(y,m,14) for y,m in mois if m in(1,4,7,10) or (m in(3,6,9,12) and (y,m)>=(2019,6))],"suiv")
    if r=="D17": return "NZ",dates("NZ",[T(y,m,15 if (y,m)>=(2023,6) else 20) for y,m in mois],"suiv")
    if r=="D18": return "AU",dates("AU",[T(y,m,28) for y,m in mois if m in(2,4,7,10)],"suiv")
    if r=="D19": return "ECB",dates("ECB",[T(y,m,d) for y,m in mois for d in(10,15)]+[fdm(y,m) for y,m in mois],"prec")
TZ=dict(MX="America/Mexico_City",CA="America/Toronto",CH="Europe/Zurich",NO="Europe/Oslo",SE="Europe/Stockholm",PL="Europe/Warsaw",HU="Europe/Budapest",CZ="Europe/Prague",ZA="Africa/Johannesburg",TR="Europe/Istanbul",GB="Europe/London",NZ="Pacific/Auckland",AU="Australia/Sydney",ECB="Europe/Berlin")
# paire, sens, entrée, sortie, décalage du jour (ouvrés), frais pb, p
R=dict(D01=("USDMXN",-1,"00:00","12:00",0,2.,.048),D02=("USDMXN",-1,"00:00","12:00",0,2.,.095),D03=("USDCAD",-1,"00:00","12:00",-1,1.4,.048),D04=("USDCAD",-1,"00:00","12:00",-1,1.4,.048),
 D05=("USDCHF",-1,"00:00","14:15",-2,1.4,.048),D06=("EURNOK",-1,"08:00","14:15",-2,4.,.025),D09=("EURSEK",-1,"08:00","14:15",-2,3.,.095),D10=("EURSEK",1,"08:00","14:15",0,3.,.14),D11=("EURPLN",-1,"08:00","11:00",0,3.5,.095),
 D12=("EURHUF",-1,"08:05","11:00",0,4.,.095),D13=("EURCZK",-1,"08:00","14:30",0,3.5,.095),D14=("USDZAR",-1,"08:00","10:30",0,4.,.048),D15=("USDTRY",-1,"08:00","15:30",0,10.,.048),D16=("GBPUSD",1,"00:00","16:00",-2,1.4,.065),
 D17=("NZDUSD",1,"00:00","11:10",-2,1.6,.048),D18=("AUDUSD",1,"00:00","16:00",0,1.2,.048),D19=("EURUSD",-1,"00:00","14:15",0,.8,.14))
# taux au jour le jour (OCDE via FRED), connus un mois plus tard
TX=dict(USD="DFF",EUR="IRSTCI01EZM156N",NOK="IRSTCI01NOM156N",AUD="IRSTCI01AUM156N",NZD="IRSTCI01NZM156N")
def taux(c):
    f=X+f"data/{TX[c]}.csv"
    if not os.path.exists(f): open(f,"w").write(subprocess.run(["curl","-s","-m","60",f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={TX[c]}"],capture_output=True,text=True).stdout)
    s=pd.to_numeric(pd.read_csv(f,index_col=0,parse_dates=True).iloc[:,0],errors="coerce").dropna().resample("MS").mean(); s.index=s.index+pd.DateOffset(months=1); return s.reindex(pd.date_range("2000-01-01","2027-02-01",freq="MS")).ffill()
_jj=pd.date_range("1999-12-27","2027-03-01"); _w=np.array([1,1,3,1,1,0,0]); _cs=pd.Series(np.cumsum(_w[_jj.dayofweek]),_jj)
def _cum(T):
    T=pd.DatetimeIndex(T).tz_convert(NY); d=T.tz_localize(None).normalize(); k=np.nan_to_num(d.dayofweek).astype(int); return _cs.reindex(d).to_numpy(float)-np.where(T.hour>=17,0,_w[k])
def interets(pair,A,B):
    """gagnés par un ACHETEUR de la paire entre A et B, en fraction"""
    b,q=pair[:3],pair[3:]
    if b not in TX or q not in TX: return np.zeros(len(A))
    e=(taux(b)-taux(q)); d=pd.DatetimeIndex(B).tz_convert(NY).tz_localize(None).to_period("M").to_timestamp(); return e.reindex(d).to_numpy()/100*np.nan_to_num(_cum(B)-_cum(A))/360
_m={}
def mm(p):
    if p not in _m: _m.clear(); _m[p]=M(serie(p))
    return _m[p]
def bornes(r,J,e=None,s=None,plus_e=0,plus_s=0):
    c=ech(r)[0] if r!="D10" else "SE"; p,sg,h1,h2,_,_,_=R[r]; A=a(J,e or h1,TZ[c],0,plus_e); B=a(J,s or h2,TZ[c],0,plus_s)
    if c in("NZ","AU"):                                                             # lundi : marché fermé à 0h locale, premier prix = dimanche 17h30 New York
        dim=a(J,"17:30",NY,-1); A=pd.DatetimeIndex(np.where((J.dayofweek==0)&(ns64(A.tz_convert("UTC"))<ns64(dim.tz_convert("UTC"))),ns64(dim.tz_convert("UTC")),ns64(A.tz_convert("UTC")))).tz_localize("UTC")
    return A,B
def jours(r):
    """jours ouvrés locaux et masque des jours actifs"""
    if r=="D10":
        J=ouvres("SE"); g=np.array([(d.month,d.day)>=(3,25) and (d.month,d.day)<=(5,15) for d in J]); return J,g
    c,d=ech(r); J=ouvres(c); k=R[r][4]; t=decale(c,d,k)
    if r=="D18": t=pd.DatetimeIndex(sorted(set(d)|set(decale(c,d,-1))|set(decale(c,d,-2))))
    return J,J.isin(t)
def mouvement(r,J,**k):
    A,B=bornes(r,J,**k); x=mm(R[r][0]).r(A,B)+interets(R[r][0],A,B)
    if r=="D13": x=np.where((J>="2013-11-07")&(J<="2017-04-06"),np.nan,x)
    return x
PER=((2001,2010),(2011,2018),(2019,2022),(2023,2026))
def tpb(x):
    x=np.asarray(x,float); x=x[~np.isnan(x)]; return (1e4*x.mean(),x.mean()/x.std()*len(x)**.5,len(x)) if len(x)>5 and x.std()>0 else (np.nan,np.nan,len(x))
def welch(x,y):
    x,y=x[~np.isnan(x)],y[~np.isnan(y)]; return 1e4*(x.mean()-y.mean()),(x.mean()-y.mean())/(x.var()/len(x)+y.var()/len(y))**.5
def poser(y,mv,J,g,p,cout,cible=.05):
    w=taille(pd.Series(mv,J),p,cible); ok=g&~np.isnan(y)&w.notna().to_numpy()
    return lambda f: attribuer((w*(np.nan_to_num(y)-cout*1e-4*f)).where(ok,0).fillna(0),J)
