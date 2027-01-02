import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src"); sys.path.insert(0,"/tmp/nuit/kit")
import os, re
from base import M, a, NY, sharpe, I, CASH, ROBOT, Z, REF, mesures, juger, prix, pd, np, D
ICI="/tmp/nuit/agents/rendezvous/"
J=I[I>="2008-01-22"]; jj=pd.Series(np.arange(len(J)),J)
def court(d):
    return (d.month==11 and d.dayofweek==4 and 23<=d.day<=29) or (d.month==12 and d.day==24) or (d.month==7 and d.day==3 and d.dayofweek<4)
COURT=pd.Series([court(d) for d in J],J)
_s=pd.read_pickle(ICI+"data/SPX_utc.pkl").c; _y=pd.read_pickle(ICI+"data/SPY_utc.pkl").c[:"2010-11-12 23:59"]*10
S_=pd.concat([_y,_s]); SP=M(S_,pd.Series(np.r_[np.full(len(_y),-1),np.zeros(len(_s),int)],S_.index))
_n=pd.read_pickle(D+"NQ_long.pkl"); NQ=M(_n.close,_n.k)
S=lambda x: pd.Series(np.asarray(x,float),J)
T=lambda hm,plus=0,dj=0: a(J,hm,NY,dj,plus)                                   # heure le jour même
PJ=pd.DatetimeIndex([pd.NaT]+list(J[:-1])); V=lambda hm,plus=0: a(PJ,hm,NY,0,plus)   # heure la séance précédente
VC=COURT.shift(1,fill_value=False).to_numpy()
def R(m,A,B): return S(m.r(A,B))
# nuit : dividende SPY 2008-2010, portage du cash sur CFD, raccord de contrat NQ
_adj=prix(["SPY"]).SPY.pct_change(fill_method=None).reindex(J); _raw=R(SP,V("16:00"),T("16:00")); _ex=pd.Series([(d.month%3==0 and d.dayofweek==4 and 15<=d.day<=21) or d==pd.Timestamp('2008-03-20') for d in J],J); DIV=(_adj-_raw).where(_ex&(J<'2010-11-12'),0).clip(lower=0).fillna(0)  # SPY détache le 3e vendredi du trimestre
_cash=CASH.reindex(J).fillna(0)
def nuit(m,hm,A="16:00",plusA=0,plus=0):
    """(gain acheteur, gain vendeur) brut de la clôture précédente (ou A) à hm aujourd'hui ; séance précédente raccourcie : depuis 13h"""
    va,vb=V(A,plusA),T(hm,plus); r=m.r(va,vb)
    ja,ba=m.i(va); jb,bb=m.i(vb); ch=(m.k[ja]!=m.k[jb])&~ba&~bb&(J>="2010-12-01")
    r=np.where(ch,(1+m.r(va,V("17:00")))*(1+m.r(V("18:05"),vb))-1,r)
    if A>="15:00": r=np.where(VC,m.r(V("13:00"),vb),r)
    r=S(r)+(DIV if m is SP else 0); cfd=pd.Series(True,J) if m is SP else pd.Series(J<"2023-01-01",J)
    return r-_cash*cfd.to_numpy(), -r
def frais(m,jours=J):
    px=pd.Series(m.p(T("09:31")),J).ffill()
    return ((.34/px) if m is SP else pd.Series(np.where(J>=pd.Timestamp("2018-01-01"),1.25,.75),J)/px).clip(lower=.6e-4)
FS,FN=frais(SP),frais(NQ)
ET=lambda x,n=63: x.rolling(n,min_periods=40).std().shift(1)
def taille(m,p,cible=.05,maxi=2.): return (cible/(ET(m)*252**.5*p**.5)).clip(upper=maxi)
GAINS={}; BRUT={}
def go(nom,g,vol,p,cout,nb=1,note=True,cible=.05,montrer=True):
    """g : gain brut par unité les jours joués, NaN sinon ; vol : même mouvement tous les jours ; nb : aller-retours"""
    w=taille(vol,p,cible); ok=g.notna()&w.notna()
    f=lambda k: (w*(g-cout*nb*k)).where(ok,0).fillna(0)
    x=(g-cout*nb)[ok]; BRUT[nom]=x; GAINS[nom]=f(1)
    r=juger(nom,f) if note else None
    if montrer:
        t=lambda z: f"{1e4*z.mean():+.1f} pb/op (n={len(z)}, t={z.mean()/z.std()*len(z)**.5:+.1f})" if len(z)>3 else "-"
        print("      net par opération : tout",t(x["2011":]),"| 2008-10",t(x[:"2010"]),"| 2011-18",t(x["2011":"2018"]),"| 2019-22",t(x["2019":"2022"]),"| 2023-26",t(x["2023":]),f"| taille {w[ok].median():.2f}",flush=True)
    return r
# ---- calendrier
def seance_le(d):                                                                # la séance d, ou la précédente si fermé
    return J[J.searchsorted(d,"right")-1]
MOIS=pd.period_range("2008-01","2027-02",freq="M")
def nieme(m,jour,n):
    d=m.to_timestamp(); k=(jour-d.dayofweek)%7; return d+pd.Timedelta(days=k+7*(n-1))
ouvre=lambda d: d in jj.index
V3c=[nieme(m,4,3) for m in MOIS]; V3=pd.DatetimeIndex([seance_le(d) for d in V3c if J[0]<d<=J[-1]])
def vix(m):
    v=nieme(m+1,4,3)
    FER=[pd.Timestamp("2008-03-21"),pd.Timestamp("2014-04-18"),pd.Timestamp("2019-04-19"),pd.Timestamp("2022-04-15"),pd.Timestamp("2025-04-18"),pd.Timestamp("2026-06-19")]
    if v in FER: v-=pd.Timedelta(days=1)
    return v-pd.Timedelta(days=30)
VX=pd.DatetimeIndex([seance_le(vix(m)) for m in MOIS[:-1] if J[0]<vix(m)<=J[-1]])
per=J.to_period("M"); DERN=pd.DatetimeIndex(pd.Series(J,J).groupby(per).last()); PREM=pd.DatetimeIndex(pd.Series(J,J).groupby(per).first())[1:]
if J[-1]<pd.Timestamp("2026-12-31"): DERN=DERN[:-1]
est=lambda dates: pd.Series(J.isin(dates),J)
RESTE=pd.Series(1,J)[::-1].groupby(per[::-1]).cumsum()[::-1]                      # 1 = dernière séance du mois (décembre 2026 incomplet)
import importlib.util
_t=open("/tmp/etudes2/nouvelles.py").read(); _f=re.search(r'FOMC="""(.*?)"""',_t,re.S).group(1)
FOMC=pd.DatetimeIndex([f"{l.split(':')[0].strip()}{x}" for b in _f.split("\n") for l in b.split("|") for x in l.split(":")[1].split()])
_v=lambda f:sorted({pd.Timestamp(x) for x in re.findall(r'value="(20\d\d-\d\d-\d\d)"',open(f).read())})
def premier(v,mini):
    s=pd.Series([x for x in v if x.day>=mini]); return pd.DatetimeIndex(s.groupby(s.dt.to_period("M")).first())
CPI=premier(_v("/tmp/fut/alf.html"),8); NFP=premier([x for x in _v(ICI+"data/alf_pay.html") if x.dayofweek<5],1)
_a=pd.read_csv("/tmp/nuit/agents/taux/data/auctions.csv",low_memory=False)
_a=_a[_a.security_type.isin(["Note","Bond"])&(_a.inflation_index_security!="Yes")&(_a.floating_rate!="Yes")&(_a.closing_time_comp=="01:00 PM")]
_q=_a.original_security_term.fillna(_a.security_term); ADJ=pd.DatetimeIndex(pd.to_datetime(_a.auction_date[_q.str.startswith(("10-Year","20-Year","30-Year","29-Year"))]).unique()).sort_values(); ADJ=ADJ[ADJ>="2008"]
if __name__=="__main__":
    print("V3",len(V3),[str(x.date()) for x in V3 if x.dayofweek!=4]); print("VX",len(VX),[str(x.date()) for x in VX if x.dayofweek!=2],[str(x.date()) for x in VX[-14:]])
    print("FOMC",len(FOMC),FOMC.isin(J).sum()); print("CPI",len(CPI),[str(x.date()) for x in CPI if x not in jj.index],CPI.dayofweek.value_counts().to_dict()); print("NFP",len(NFP),NFP.dayofweek.value_counts().to_dict(),[str(x.date()) for x in NFP if x.dayofweek!=4],[str(x.date()) for x in NFP if x.day>10])
    print("ADJ",len(ADJ),ADJ[-5:]); print("DIV",DIV[DIV>0]); print("DERN",DERN[-3:]); print("frais",FS["2011":].groupby(FS["2011":].index.year).mean().mul(1e4).round(2).to_dict(),FN["2011":].groupby(FN["2011":].index.year).mean().mul(1e4).round(2).to_dict())
    # couverture des prix aux heures utiles
    for n,m in (("SP",SP),("NQ",NQ)):
        print(n,{h:pd.Series(np.isnan(m.p(T(h))),J)["2011":"2026-11-12"].groupby(lambda x:x.year).sum().to_dict() for h in ("09:30","12:00","15:59")})
