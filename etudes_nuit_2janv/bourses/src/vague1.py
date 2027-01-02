"""B01 à B18, exactement comme écrites dans REGLES.md."""
from moteur import *
import pickle
RES={}
def note(c,L,nom): idee,ok,d,s,z=rapport(nom,L); RES[c]=(idee(1),z)
def expir(m):
    """jours de règlement mensuel, avancés si fermé"""
    o=set(); c=CAL[m]; cs=set(c)
    for per in pd.period_range("2010-11","2026-11",freq="M"):
        wd,k={"JP":(4,1),"AU":(3,2)}.get(m,(4,2)); f=per.start_time; d=f+pd.Timedelta(days=(wd-f.dayofweek)%7+7*k)
        while d not in cs and d>f: d-=pd.Timedelta(days=1)
        o.add(d)
    return o
dans=lambda j,S: np.array([d in S for d in j])
def dernier(m,k=1):
    """k-ième dernière séance de chaque mois (calendrier complet)"""
    c=CAL[m]; s=pd.Series(c,c); return set(s.groupby(c.to_period("M")).apply(lambda x: x.iloc[-k]))
def mouv(m,A,B): return U[m].r(A,B)
US=I[(I>=DEB)&(I<=FINH)]
def us_avant(m,j):
    """dernière séance US de date < j, seulement si elle est >= la séance locale précédente"""
    i=US.searchsorted(j,"left")-1; d=US[np.maximum(i,0)]; pj=prec(m,j); return pd.DatetimeIndex(np.where((i>=0)&(d>=pj),d,np.datetime64("NaT")))
OUV={"JP":"09:00","HK":"09:30","AU":"10:00","DE":"09:00","FR":"09:00","UK":"08:00"}
def signe(x,seuil): x=np.nan_to_num(x); return np.sign(x)*(np.abs(x)>np.nan_to_num(seuil,nan=np.inf))
def reglement(m,j):
    """heure de règlement du jour j"""
    if m=="JP": return a(j,"09:01",TK)
    if m=="AU": return a(j,"10:05",SY)
    if m=="FR": return a(j,"15:50",PA)
    if m=="UK": return a(j,"10:14",LO)
    e=(j>=ESTX0)&(j<ESTX1); return pd.DatetimeIndex(np.where(e,ns64(a(j,"11:55",PA).tz_convert("UTC")),ns64(a(j,"13:00",PA).tz_convert("UTC")))).tz_localize("UTC")
mn=lambda t,k: t+pd.Timedelta(minutes=k)
if __name__=="__main__":
    j=jours("JP"); pj=prec("JP",j); C=T("JP",j,"C"); C0=T("JP",pj,"C")
    # B01
    x=mouv("JP",C0,mn(C,-30)); s=signe(x,.015)*(j>=pd.Timestamp("2012-04-12")); note("B01",[Trade("JP",j,s,mn(C,-29),mn(C,10),.15,nuit=(pj,j))],"B01 ETF a levier japonais, suivre")
    # B02
    x=mouv("JP",C0,C); nj=suiv("JP",j); s=signe(x,.015)*(j>=pd.Timestamp("2012-04-12"))*(~saut("JP",pj,j)); note("B02",[Trade("JP",j,-s,mn(C,10),a(nj,"09:15",TK),.15,sortie=nj,nuit=(j,nj))],"B02 ETF a levier japonais, contrecoup")
    # B03
    x=mouv("JP",C0,a(j,"11:30",TK)); s=np.where(j<=pd.Timestamp("2021-03-31"),x<=-.005,np.where(j<=pd.Timestamp("2024-03-18"),x<=-.02,False))&(j>=pd.Timestamp("2010-12-15")); note("B03",[Trade("JP",j,s,a(j,"12:31",TK),C,.25,nuit=(pj,j))],"B03 achats d'ETF de la Banque du Japon")
    # B04, B05
    L4,L5=[],[]
    for m in("JP","AU","DE","FR","UK"):
        k=jours(m); pk=prec(m,k); e=dans(k,expir(m)); R=reglement(m,k); A=T(m,pk,"C",plus=1)
        L4.append(Trade(m,k,e,A,R,.048,nuit=(pk,k)))
        x=mouv(m,A,R); s=-np.sign(np.nan_to_num(x))*e*(~saut(m,pk,k)); L5.append(Trade(m,k,s,a(k,"09:16",TK) if m=="JP" else mn(R,1),T(m,k,"C"),.048))
    k=jours("HK"); pk=prec("HK",k); ppk=prec("HK",pk); e=dans(pk,dernier("HK",2)); o=OFF["HK"]; x=o.reindex(pk).to_numpy()/o.reindex(ppk).to_numpy()-1
    L5.append(Trade("HK",k,-np.sign(x)*e,a(k,"09:31",HKT),T("HK",k,"C"),.048))
    note("B04",L4,"B04 avant le reglement des options"); note("B05",L5,"B05 apres le reglement des options")
    # B06
    L=[]
    for m in EU: k=jours(m); x=mouv(m,a(k,"17:00",PA),a(k,"17:35",PA)); L.append(Trade(m,k,-signe(x,et(x,k)),a(k,"17:36",PA),a(k,"19:00",PA),.3))
    note("B06",L,"B06 enchere de cloture europeenne, contre")
    # B07, B08
    L7,L8=[],[]
    for m in YH:
        k=jours(m); pk=prec(m,k); e=dans(k,dernier(m)); o=OFF[m]; pm=o.groupby(o.index.to_period("M")).last().shift(1); base=pm.reindex(k.to_period("M")).to_numpy()
        D=T(m,k,"C",plus=-180); mtd=o.reindex(pk).to_numpy()/base*(1+mouv(m,T(m,pk,"C"),a(k,"12:00",HKT) if m=="HK" else D))-1; s=-np.sign(np.nan_to_num(mtd))*e
        L7.append(Trade(m,k,s,mn(D,2 if m=="HK" else 1),T(m,k,"F"),.048))
        nk=suiv(m,k)
        if m=="HK":
            s1=pd.Series(s,k).reindex(pk).to_numpy(); L8.append(Trade(m,k,-np.nan_to_num(s1),a(k,"09:31",HKT),T(m,k,"C"),.048))
        else: L8.append(Trade(m,k,-s,T(m,k,"F",plus=1),T(m,nk,"C"),.048,sortie=nk,nuit=(k,nk)))
    note("B07",L7,"B07 dernier jour du mois, contre le mois"); note("B08",L8,"B08 lendemain de fin de mois, retour")
    # B09
    c=CAL["JP"]; s=np.zeros(len(j))
    for y in range(2011,2027):
        for mo in(3,9):
            q=c[(c.year==y)&(c.month==mo)]; n=2 if pd.Timestamp(y,mo,25)>=pd.Timestamp("2019-07-16") else 3; s[j==q[-1-n]]=1
        for dd in(8,10):
            d=pd.Timestamp(y,7,dd); d=c[c.searchsorted(d,"right")-1]; s[j==d]=-1
    note("B09",[Trade("JP",j,s,a(j,"12:31",TK),mn(C,10),.016)],"B09 dividendes japonais")
    # B10
    x=np.where(j<pd.Timestamp("2011-11-21"),mouv("JP",a(j,"11:00",TK),a(j,"12:30",TK)),mouv("JP",a(j,"11:30",TK),a(j,"12:30",TK))); note("B10",[Trade("JP",j,signe(x,et(x,j)),a(j,"12:31",TK),C,.3)],"B10 pause de midi a Tokyo, suivre")
    # B11
    sp=spx(); ru=pd.Series(sp.r(a(US,"09:30",NY),a(US,"16:00",NY)),US); su=pd.Series(signe(ru,et(ru,US)),US); L=[]
    for m in YH:
        k=jours(m); u=us_avant(m,k); s=su.reindex(u).to_numpy(); L.append(Trade(m,k,s,T(m,k,"C",plus=-59),T(m,k,"F"),.3))
    note("B11",L,"B11 creations d'ETF US, derniere heure locale")
    # B12, B13
    k=jours("HK"); pk=prec("HK",k); x=mouv("HK",T("HK",pk,"C"),a(k,"09:30",HKT)); s=signe(x,.01)
    note("B12",[Trade("HK",k,s,a(k,"09:31",HKT),a(k,"10:00",HKT),.3,nuit=(pk,k))],"B12 barrieres de Hong Kong, suivre"); note("B13",[Trade("HK",k,-s,a(k,"10:01",HKT),a(k,"11:59",HKT),.3,nuit=(pk,k))],"B13 barrieres de Hong Kong, contre")
    # B14
    o=OFF["JP"].pct_change(); i=CAL["JP"].searchsorted(j,"left"); x=o.iloc[i-2].to_numpy(); note("B14",[Trade("JP",j,x<=-.03,a(j,"09:31",TK),C,.03)],"B14 appels de marge japonais")
    # B15
    L=[]
    for m in YH:
        k=jours(m); pk=prec(m,k); nb=I.searchsorted(k,"left")-I.searchsorted(pk,"right"); x=mouv(m,T(m,pk,"C"),a(k,OUV[m],TZ[m],0,30)); L.append(Trade(m,k,np.sign(np.nan_to_num(x))*(nb>=1),a(k,OUV[m],TZ[m],0,31),T(m,k,"C"),.04,nuit=(pk,k)))
    note("B15",L,"B15 retour de fete locale, suivre")
    # B16
    L=[]
    for m in("DE","FR"): k=jours(m); md=k.month*100+k.day; L.append(Trade(m,k,(md>=415)&(md<=605),a(k,"16:31",PA),a(k,"17:35",PA),.14))
    note("B16",L,"B16 saison des dividendes europeens")
    # B17
    x=sp.r(a(US,"15:30",NY),a(US,"16:00",NY)); tk=CAL["JP"]; i=tk.searchsorted(US,"right"); nj=tk[np.minimum(i,len(tk)-1)]; bd=np.busday_count(US.to_numpy().astype("datetime64[D]"),nj.to_numpy().astype("datetime64[D]")); s=-signe(x,et(x,US))*(bd==1)
    note("B17",[Trade("JP",US,s,a(US,"16:05",NY),a(nj,"09:15",TK),.25,sortie=nj)],"B17 fin de seance US, contre au Nikkei")
    # B18
    k=jours("AU",False); pk=prec("AU",k); s=np.zeros(len(k)); c=CAL["AU"]
    for y in range(2011,2027):
        for mo in(1,4,7,10):
            if (y,mo)>=(2026,7): continue
            i=c.searchsorted(pd.Timestamp(y,mo,28),"left")
            for q in range(1,6): s[k==c[i+q]]=1
    t=Trade("AU",k,s,T("AU",pk,"F"),T("AU",k,"F"),.08,nuit=(pk,k)); t.c=t.c/5; note("B18",[t],"B18 cotisations retraite australiennes")
    pickle.dump(RES,open(B+"vague1.pkl","wb"))
