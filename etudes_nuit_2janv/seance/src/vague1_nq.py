import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
Q,d=nq(); R=lambda A,B: S(Q.r(A,B)); N=lambda hm,plus=0,dj=0: a(J,hm,NY,dj,plus)
pj=pd.DatetimeIndex([pd.NaT]+list(J[:-1]))                       # séance précédente
V=lambda hm,plus=0: a(pj,hm,NY,0,plus)
ok13=~COURT; c0=frais_nq(N("09:00"))
c0=pd.Series(c0,J)
vcourt=COURT.shift(1,fill_value=False)
def veille(hm):                                                  # de la clôture précédente 16h (13h si raccourcie) à hm ; par morceaux si changement de contrat la nuit
    A=pd.DatetimeIndex(np.where(vcourt,V("13:00"),V("16:00"))) if False else V("16:00")
    r=Q.r(A,N(hm)); j,b=Q.i(A); k,b2=Q.i(N(hm))
    # changement de contrat à 18h : gain = (16h->17h ancien) x (18h->hm nouveau)
    ch=(Q.k[j]!=Q.k[k])&~b&~b2; r2=(1+Q.r(A,V("17:00")))*(1+Q.r(V("18:05"),N(hm)))-1
    r=np.where(ch,r2,r); 
    A2=V("13:00"); r3=Q.r(A2,N(hm)); return S(np.where(vcourt,r3,r))
ET=lambda x: x.rolling(63,min_periods=40).std().shift(1)
RES={}
def go(nom,sig,ret,p,m=None,cout=None,nb=1):
    m=ret if m is None else m; sig=sig.where(ret.notna(),0)
    f=final(sig,ret,m,c0 if cout is None else cout,p,nb); juger(nom,f); print(stat(f,nom)); RES[nom]=f(1)
if __name__=="__main__":
    un=pd.Series(1.,J)
    # 1,2,3
    d1=R(a(J,"08:00",PA,0,1),a(J,"09:00",PA,0,1)); go("seance01 derive 8h-9h Paris",un,d1,1)
    seance=R(N("09:30"),N("15:59")); prec=seance.where(ok13,R(N("09:30"),N("12:59"))).shift(1)
    go("seance02 derive apres baisse",(prec<0).astype(float),d1,.45)
    d3=R(N("23:30",1,-1),N("03:30",1)); go("seance03 23h30-3h30",un,d3,1)
    # 9
    x=R(N("09:30"),N("11:30")); y=R(N("11:30",1),N("13:00",-1)); go("seance09 cloture europe contre",-np.sign(x)*(x.abs()>ET(x)),y,.3)
    # 10
    x1=R(N("09:30"),N("12:00")); x2=R(N("12:00"),N("13:30")); y=R(N("13:30",1),N("15:59")).where(ok13)
    go("seance10 repli de midi",np.sign(x1)*(np.sign(x1)*np.sign(x2)<0),y,.5)
    # 11
    lr=np.log(d.close).diff(); loc=d.index.tz_convert(NY); masque=(loc.hour==9)&(loc.minute>=30)
    jour=loc.tz_localize(None).normalize()
    rv=(lr[masque]**2).groupby(jour[masque]).sum().reindex(J)**.5
    rang=lambda s,n=63: s.rolling(n,min_periods=int(n*.6)).apply(lambda z:(z[:-1]<z[-1]).mean(),raw=True)
    f10=veille("10:00"); last=R(N("15:30",1),N("15:59")).where(ok13)
    go("seance11 1re demi-heure agitee",np.sign(f10)*(rang(rv)>2/3),last,.33)
    # 12 : SPY 2008-2020 puis NQ 2023+
    spy=pd.read_pickle("/tmp/etudes2/spy1.pkl"); k=pd.DatetimeIndex(pd.to_datetime((spy.t+pd.Timedelta(hours=2)).values)).tz_localize(NY)
    spy=pd.DataFrame(dict(c=spy.close.values,v=spy.volume.values),index=k).sort_index(); spy=spy[~spy.index.duplicated()]
    U=I[(I>="2008-01-22")]; MS=M(spy.c); pu=pd.DatetimeIndex([pd.NaT]+list(U[:-1])); cU=pd.Series(court(U),U)
    l2=spy.index; mk=(l2.hour==9)&(l2.minute>=30); vs=spy.v[mk].groupby(l2[mk].tz_localize(None).normalize()).sum().reindex(U)
    mn=masque&(d.index>=pd.Timestamp("2023-01-01",tz="UTC")); vn=d.v[mn].groupby(jour[mn]).sum().reindex(U)
    s1=S(MS.r(a(pu,"16:00"),a(U,"10:00")),U); l1=S(MS.r(a(U,"15:31"),a(U,"15:59")),U)
    r1,r2=rang(vs),rang(vn); sg=np.sign(s1)*(r1>2/3); sg=sg.where(U<"2021-05-07",(np.sign(f10)*(r2.reindex(J)>2/3)).reindex(U)); ll=l1.where(U<"2021-05-07",last.reindex(U)).where(~cU)
    cs=pd.Series(.034/MS.p(a(U,"15:30")),U).where(U<"2021-05-07",c0.reindex(U)); go("seance12 1re demi-heure gros volume",sg,ll,.33,cout=cs)
    # 13,14
    G=pd.read_csv("/tmp/nuit/dix.csv",index_col=0,parse_dates=True).gex; G=G[~G.index.duplicated()].reindex(J); rg=G.rolling(252,min_periods=120).apply(lambda z:(z[:-1]<z[-1]).mean(),raw=True).shift(1)
    x=veille("15:00"); y=R(N("15:00",1),N("15:59")).where(ok13)
    go("seance13 GEX bas suivre",np.sign(x)*(rg<.2),y,.2); go("seance14 GEX haut contre",-np.sign(x)*(rg>.8),y,.2)
    # 15
    x=veille("15:30"); go("seance15 ETF a levier",np.sign(x)*(x.abs()>.015),last,.2)
    # 16 : 15h59 -> 10h le lendemain ; gain daté du lendemain
    x=R(N("15:30"),N("15:59")).where(ok13); s=(-np.sign(x)*(x.abs()>ET(x))).shift(1)
    A=V("15:59"); B=N("10:00",1); r=Q.r(A,B); j,b=Q.i(A); k_,b2=Q.i(B); ch=(Q.k[j]!=Q.k[k_])&~b&~b2
    r=S(np.where(ch,(1+Q.r(A,V("17:00")))*(1+Q.r(V("18:05"),B))-1,r)); go("seance16 contrecoup derniere demi-heure",s,r,.25,nb=1.)
    # 17,18
    x=R(N("10:00"),N("10:02")); y=R(N("10:03"),N("10:30")); med=x.abs().rolling(63,min_periods=40).median().shift(1); go("seance17 annonce de 10h",np.sign(x)*(x.abs()>3*med),y,.12)
    x=R(N("08:30"),N("08:32")); y=R(N("08:33"),N("09:29")); med=x.abs().rolling(63,min_periods=40).median().shift(1); go("seance18 annonce de 8h30",np.sign(x)*(x.abs()>3*med),y,.2)
    # 19 saisonnalité apprise : heures 18h(veille) -> 17h
    H=[(h,-1) for h in range(18,24)]+[(h,0) for h in range(0,17)]
    X=pd.concat({(h,dj):S(Q.r(a(J,f"{h:02d}:00",NY,dj),a(J,f"{h:02d}:00",NY,dj,60))) for h,dj in H},axis=1)
    pos=pd.DataFrame(0.,J,X.columns)
    for dow in range(5):
        z=X[J.dayofweek==dow]; n=z.rolling(50,min_periods=40); t=(n.mean()/n.std()*n.count()**.5).shift(1); pos.loc[z.index]=np.where(t>2,1,np.where(t<-2,-1,0))
    pos=pos.where(X.notna(),0); ec=pos.diff(axis=1).abs(); ec.iloc[:,0]=pos.iloc[:,0].abs(); tour=(ec.sum(axis=1)+pos.iloc[:,-1].abs())/2
    brutg=(pos*X.fillna(0)).sum(axis=1); mjour=X.sum(axis=1,min_count=15); w=taille(mjour,.1); print("   heures actives par jour",pos.abs().sum(axis=1).mean())
    f=lambda k: (w*(brutg-tour*c0*k)).fillna(0); juger("seance19 saisonnalite apprise",f); print(stat(f)); RES["seance19"]=f(1)
    # 20 même demi-heure
    hs=[f"{h:02d}:{m}" for h in range(9,16) for m in ("00","30")][1:]; Y=pd.concat({h:S(Q.r(N(h),N(h,30 if h!="15:30" else 29))) for h in hs},axis=1)
    Y.loc[COURT,[h for h in hs if h>="13:00"]]=np.nan
    pos=np.sign(Y.rolling(20,min_periods=15).sum().shift(1)).where(Y.notna(),0).fillna(0); ec=pos.diff(axis=1).abs(); ec.iloc[:,0]=pos.iloc[:,0].abs(); tour=(ec.sum(axis=1)+pos.iloc[:,-1].abs())/2
    bg=(pos*Y.fillna(0)).sum(axis=1); w2=taille(seance,1.); f=lambda k:(w2*(bg-tour*c0*k)).fillna(0); juger("seance20 meme demi-heure",f); print(stat(f),"tours/jour",tour.mean()); RES["seance20"]=f(1)
    # 21,22
    x=veille("09:30"); x2=R(N("09:30"),N("10:00")); y=R(N("10:00",1),N("15:59")).where(ok13); go("seance21 forte nuit confirmee",np.sign(x)*((x.abs()>ET(x))&(np.sign(x)==np.sign(x2))),y,.15)
    pc=seance.where(ok13,R(N("09:30"),N("12:59"))); s=(np.sign(pc)*(pc.abs()>ET(pc))).shift(1); y=R(N("20:00",1,-1),N("02:00",1)); go("seance22 l'Asie suit",s,y,.3)
    pd.DataFrame(RES).to_pickle("/tmp/nuit/agents/seance/res_nq.pkl")
