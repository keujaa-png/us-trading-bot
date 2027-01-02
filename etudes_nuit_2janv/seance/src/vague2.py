import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from vague1_nq import *
import holidays
if __name__=="__main__":
    seance=R(N("09:30"),N("15:59")).where(ok13,R(N("09:30"),N("12:59"))); vix=prix(["^VIX"])["^VIX"].reindex(J)
    go("seance27 nuit europeenne apres vente, VIX>20",((seance.shift(1)<0)&(vix.shift(1)>20)).astype(float),R(N("23:30",1,-1),N("03:30",1)),.15)
    x=R(N("03:00"),N("09:00")); go("seance31 matinee europeenne contre",-np.sign(x)*(x.abs()>ET(x)),R(N("09:30",1),N("11:30")),.3)
    # 30 S&P
    h=raw_hist("SPXUSD"); P=M(h.c); G=pd.read_csv("/tmp/nuit/dix.csv",index_col=0,parse_dates=True).gex; G=G[~G.index.duplicated()].reindex(J); rg=G.rolling(252,min_periods=120).apply(lambda z:(z[:-1]<z[-1]).mean(),raw=True).shift(1)
    vc=COURT.shift(1,fill_value=False).to_numpy(); x=S(np.where(vc,P.r(V("13:00"),N("15:00")),P.r(V("16:00"),N("15:00")))); y=S(P.r(N("15:00",1),N("15:59"))).where(ok13); c=pd.Series(.34/P.p(N("15:00")),J).ffill()
    print("SPX",h.index[0],h.index[-1]); go("seance30 GEX bas suivre, S&P",np.sign(x)*(rg<.2),y,.2,cout=c)
    # 28 pétrole
    w=raw_hist("WTIUSD"); O=M(w.c); print("WTI",w.index[0],w.index[-1],len(w)); hu=holidays.UnitedStates(years=range(2010,2028)); base=pd.DatetimeIndex([d for d in J if d.dayofweek==2]+[d for d in J if d.dayofweek==3]).sort_values()
    jj=[];hh=[]
    for d in pd.bdate_range(J[0],J[-1]):
        if d.dayofweek!=2: continue
        f=any((d-pd.Timedelta(days=k)).date() in hu for k in (0,1,2)); d2=d+pd.Timedelta(days=1) if f else d
        jj.append(d2); hh.append("11:00" if f else "10:30")
    jj=pd.DatetimeIndex(jj); t0=pd.DatetimeIndex([pd.Timestamp(f"{d.date()} {h}") for d,h in zip(jj,hh)]).tz_localize(NY); mi=lambda k:t0+pd.Timedelta(minutes=k)
    x=O.r(t0,mi(5)); y=O.r(mi(6),a(jj,"14:30")); px=O.p(t0); ok=~np.isnan(x)&~np.isnan(y)
    m=pd.Series(O.r(a(J,"10:36"),a(J,"14:30")),J); ww=taille(m,.2).reindex(jj,method="ffill").to_numpy()
    f=lambda k: attribuer(np.nan_to_num(np.where(ok,ww*(np.sign(x)*np.nan_to_num(y)-.015/px*k),0)),jj); juger("seance28 stocks de petrole",f); print(stat(f),(pd.Series(np.sign(x)*y,jj).groupby(jj.year).mean()*1e4).round(0).to_dict())
    # 29 dimanche FX
    L=pd.date_range("2012-01-09","2026-12-21",freq="W-MON"); tot=[]; brutm=[]
    for p in ("EURUSD","GBPUSD","AUDUSD","USDJPY"):
        mm,ff=fx(p); ix=ff.index.tz_localize("UTC"); X=M(mm); B=M(ff.bid.astype(float).set_axis(ix)); A=M(ff.ask.astype(float).set_axis(ix)); ve=a(L,"16:55",NY,-3); di=a(L,"17:15",NY,-1); en=a(L,"17:20",NY,-1); so=a(L,"08:00",LO)
        g=X.p(di)/X.p(ve)-1; s=np.where(np.abs(g)>.002,-np.sign(g),0); ach=B.p(so)/A.p(en)-1; ven=1-A.p(so)/B.p(en); net=np.where(s>0,ach,np.where(s<0,ven,0)); mid=s*(X.p(so)/X.p(en)-1)
        tot.append((np.nan_to_num(net),np.nan_to_num(np.where(s!=0,mid-net,0)),np.nan_to_num(s))); brutm.append(X.r(en,so))
    net=sum(t[0] for t in tot)/4; ecart=sum(t[1] for t in tot)/4; n=sum(np.abs(t[2]) for t in tot); m=pd.Series(np.nanstd(np.array(brutm),axis=0),L); v=pd.Series(np.nanmean(np.abs(np.array(brutm)),axis=0),L).rolling(26,min_periods=13).mean().shift(1)*1.25*52**.5
    w_=(.05/v).clip(upper=2).to_numpy(); print("   trades",n.sum(),"brut pb",1e4*np.nansum(net+ecart)*4/n.sum(),"ecart",1e4*np.nansum(ecart)*4/n.sum())
    f=lambda k: attribuer(np.nan_to_num(w_*(net-(k-1)*ecart-.4e-4*k*n/4)),L); juger("seance29 trou du dimanche devises",f); print(stat(f))
