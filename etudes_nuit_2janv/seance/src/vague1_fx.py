import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
import holidays
P=["EURUSD","GBPUSD","AUDUSD","USDJPY"]; X={p:M(fx(p)[0]) for p in P}
W=pd.bdate_range("2012-01-09","2026-12-24")
JH=holidays.Japan(years=range(2011,2028)); 
def ouvre_jp(d): return d.dayofweek<5 and d.date() not in JH and not (d.month==1 and d.day<=3) and not (d.month==12 and d.day==31)
JP=pd.DatetimeIndex([d for d in W if ouvre_jp(d)])
sgn=dict(EURUSD=1,GBPUSD=1,AUDUSD=1,USDJPY=-1)
def dev(A,B): return pd.concat({p:sgn[p]*pd.Series(X[p].r(A,B),range(len(A))) for p in P},axis=1)     # gain d'acheter la devise contre dollar
RES={}
def sortie(nom,jours,net_f,m,p,actif):
    """net_f(f) : gain net par unité le jour (index jours) ; m : mouvement pour la taille ; actif : bool"""
    w=taille(pd.Series(np.asarray(m,float),jours),p)
    f=lambda k: attribuer((w*np.asarray(net_f(k),float)).where(np.asarray(actif)&w.notna().to_numpy(),0).fillna(0),jours)
    juger(nom,f); print(stat(f,nom)); RES[nom]=f(1)
CM=np.mean([COUT_FX[p] for p in P])
if __name__=="__main__":
    # 4 gotobi
    got=set()
    for per in pd.period_range("2012-01","2026-12",freq="M"):
        fin=max([d for d in JP if d.to_period("M")==per],default=None)
        for j in (5,10,15,20,25):
            d=pd.Timestamp(per.year,per.month,j)
            while not ouvre_jp(d): d-=pd.Timedelta(days=1)
            got.add(d)
        if fin is not None: got.add(fin)
    lundi=JP.dayofweek==0
    A=pd.DatetimeIndex(np.where(lundi,ns64(a(JP,"07:15",TK).tz_convert("UTC")),ns64(a(JP,"00:01",TK).tz_convert("UTC")))).tz_localize("UTC")
    r=X["USDJPY"].r(A,a(JP,"09:55",TK)); g=np.array([d in got for d in JP]); m=pd.Series(r).where(~lundi)
    w_m=m.ffill()
    sortie("seance04 gotobi",JP,lambda k:np.nan_to_num(r)-1e-4*k,w_m,.28,g&~np.isnan(r))
    print("   gotobi pb/trade",1e4*np.nanmean(r[g]),"autres jours",1e4*np.nanmean(r[~g]), "par an",pd.Series(r[g],JP[g]).groupby(JP[g].year).mean().mul(1e4).round(1).to_dict())
    # 5
    r=X["USDJPY"].r(a(JP,"09:55",TK,0,1),a(JP,"15:00",TK)); sortie("seance05 apres fixing Tokyo",JP,lambda k:-np.nan_to_num(r)-1e-4*k,r,1,~np.isnan(r))
    # 6
    r1=dev(a(W,"08:00",PA,0,1),a(W,"14:15",PA)).mean(axis=1,skipna=False); r2=dev(a(W,"16:00",LO,0,1),a(W,"16:55",NY)).mean(axis=1,skipna=False); t=(r2-r1).to_numpy()
    sortie("seance06 W des fixings",W,lambda k:np.nan_to_num(t)-2*CM*k,t,1,~np.isnan(t)); print("   pb avant",-1e4*np.nanmean(r1),"apres",1e4*np.nanmean(r2))
    # 7, 8
    spy=prix(["SPY"]).SPY; GB=holidays.UnitedKingdom(subdiv="ENG",years=range(2011,2028)); WL=pd.DatetimeIndex([d for d in W if d.date() not in GB])
    der=pd.Series(WL,WL).groupby(WL.to_period("M")).max(); der=set(der.to_numpy()); est=np.array([d.to_datetime64() in der or np.datetime64(d) in der for d in WL])
    mtd=[]
    for d in WL:
        av=spy[:d-pd.Timedelta(days=1)].dropna(); mp=spy[:d.replace(day=1)-pd.Timedelta(days=1)].dropna(); mtd.append(av.iloc[-1]/mp.iloc[-1]-1)
    sg=np.sign(mtd); r=dev(a(WL,"08:00",LO,0,1),a(WL,"16:00",LO)).mean(axis=1,skipna=False).to_numpy(); ok=est&~np.isnan(r)
    sortie("seance07 fixing Londres fin de mois",WL,lambda k:sg*np.nan_to_num(r)-CM*k,r,.048,ok)
    nx=pd.DatetimeIndex(list(WL[1:])+[WL[-1]]); r=dev(a(WL,"16:00",LO,0,1),a(nx,"16:00",LO)).mean(axis=1,skipna=False).to_numpy(); m=r.copy()
    w=taille(pd.Series(m,WL).shift(1),.048); okk=est&~np.isnan(r)
    f=lambda k: attribuer((w*(-sg*np.nan_to_num(r)-CM*k)).where(okk&w.notna().to_numpy(),0).fillna(0).to_numpy(),nx); juger("seance08 apres fixing fin de mois",f); print(stat(f)); RES["seance08"]=f(1)
    # 23
    tot=[];act=[]
    for p in ("EURUSD","GBPUSD","USDJPY"):
        c=fx(p)[0]; lo=c.index.tz_convert(LO); j=lo.tz_localize(None).normalize(); mn=lo.hour*60+lo.minute
        n=mn<480; h=c[n].groupby(j[n]).max().reindex(W); l=c[n].groupby(j[n]).min().reindex(W)
        q=(mn>=480)&(mn<720); cc=c[q]; jj=j[q]; up=cc.to_numpy()>h.reindex(jj).to_numpy(); dn=cc.to_numpy()<l.reindex(jj).to_numpy(); hit=up|dn
        z=pd.DataFrame(dict(t=cc.index[hit],s=np.where(up[hit],1,-1)),index=jj[hit]); z=z[~z.index.duplicated()].reindex(W)
        t0=pd.DatetimeIndex(z.t)+pd.Timedelta(minutes=2); rr=X[p].r(t0,a(W,"16:00",LO)); s=z.s.to_numpy(float); tot.append(np.where(np.isnan(rr)|np.isnan(s),0,s*rr)/3); act.append(np.where(np.isnan(rr)|np.isnan(s),0,COUT_FX[p])/3)
    tt=sum(tot); cc=sum(act); sortie("seance23 cassure de Londres",W,lambda k:tt-cc*k,np.where(cc>0,tt,np.nan),.9,cc>0)
    # 24
    e=sum((-X[p].r(a(W,"08:00",LO,0,1),a(W,"16:00",LO))+X[p].r(a(W,"16:00",LO,0,1),a(W,"21:00",LO) if True else None))/3 for p in ("EURUSD","GBPUSD"))
    y=X["USDJPY"].r(a(W,"09:00",TK,0,1),a(W,"15:00",TK))/3; t=e+y; cst=(2*COUT_FX["EURUSD"]+2*COUT_FX["GBPUSD"]+COUT_FX["USDJPY"])/3
    sortie("seance24 monnaies locales",W,lambda k:np.nan_to_num(t)-cst*k,t,1,~np.isnan(t))
    pd.DataFrame(RES).to_pickle("/tmp/nuit/agents/seance/res_fx.pkl")
