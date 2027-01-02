"""C01 à C07 comme écrites ; B07 et B08 rejugées avec Hong Kong réparé ; test hors échantillon du retour de fête japonais."""
import warnings; warnings.filterwarnings("ignore")
from vague1 import *
from ctrl1 import dates09
j=jours("JP"); pj=prec("JP",j); C=T("JP",j,"C"); c=CAL["JP"]; RES={}
def note(k,L,nom): idee,ok,d,s,z=rapport(nom,L); RES[k]=(idee(1),z)
L7,L8=[],[]
for m in YH:
    k=jours(m); pk=prec(m,k); e=dans(k,dernier(m)); o=OFF[m]; pm=o.groupby(o.index.to_period("M")).last().shift(1); base=pm.reindex(k.to_period("M")).to_numpy()
    D=T(m,k,"C",plus=-180); mtd=o.reindex(pk).to_numpy()/base*(1+mouv(m,T(m,pk,"C"),a(k,"12:00",HKT) if m=="HK" else D))-1; s=-np.sign(np.nan_to_num(mtd))*e
    L7.append(Trade(m,k,s,mn(D,2 if m=="HK" else 1),T(m,k,"F"),.048)); nk=suiv(m,k)
    if m=="HK": s1=pd.Series(s,k).reindex(pk).to_numpy(); L8.append(Trade(m,k,-np.nan_to_num(s1),a(k,"09:31",HKT),T(m,k,"C"),.048))
    else: L8.append(Trade(m,k,-s,T(m,k,"F",plus=1),T(m,nk,"C"),.048,sortie=nk,nuit=(k,nk)))
note("B07",L7,"B07 dernier jour du mois (Hong Kong repare)"); note("B08",L8,"B08 lendemain de fin de mois (Hong Kong repare)")
# C01 jugement
nb=I.searchsorted(j,"left")-I.searchsorted(pj,"right"); x=mouv("JP",T("JP",pj,"C"),a(j,"09:30",TK)); fete=nb>=1
note("C01",[Trade("JP",j,np.sign(np.nan_to_num(x))*fete,a(j,"09:31",TK),C,.05,nuit=(pj,j))],"C01 retour de fete, Japon seul")
# C02
U["US"]=spx(); TZ["US"]=NY; BLOC["US"]="US"; BASE["US"]=pd.Series(0.,I)
import moteur; _c=moteur.cout; moteur.cout=lambda m,jj,px: np.full(len(jj),.6e-4) if m=="US" else _c(m,jj,px)
pu=I[np.maximum(I.searchsorted(US,"left")-1,0)]; bd=np.busday_count(pu.to_numpy().astype("datetime64[D]"),US.to_numpy().astype("datetime64[D]")); x=U["US"].r(a(pu,"16:00",NY),a(US,"10:00",NY))
note("C02",[Trade("US",US,np.sign(np.nan_to_num(x))*(bd>=2),a(US,"10:01",NY),a(US,"15:59",NY),.035)],"C02 retour de fete, New York")
# C03
cn=brut(["000001.SS"],"2009-01-01")["Close"]["000001.SS"].dropna().index; k=jours("HK"); pk=prec("HK",k); i=cn.searchsorted(k,"left"); com=np.isin(ns64(k),ns64(cn)); pc=cn[np.maximum(i-1,0)]; o=OFF["HK"]
oc=pd.Series(o.to_numpy(),o.index).reindex(o.index.union(cn)).ffill().reindex(pc).to_numpy(); ret=com&(pk>pc)&(k>=pd.Timestamp("2014-11-17"))
x=o.reindex(pk).to_numpy()/oc*(1+mouv("HK",T("HK",pk,"C"),a(k,"10:00",HKT)))-1
note("C03",[Trade("HK",k,np.sign(np.nan_to_num(x))*ret,a(k,"10:01",HKT),T("HK",k,"C"),.016,nuit=(pk,k))],"C03 retour du continent a Hong Kong")
# C04
nj=suiv("JP",j); w=np.busday_count(j.to_numpy().astype("datetime64[D]"),nj.to_numpy().astype("datetime64[D]"))>=2; note("C04",[Trade("JP",j,-1*w,a(j,"12:31",TK),C,.05)],"C04 veille de fermeture japonaise, vendre")
# C05
s=np.zeros(len(j))
for y in range(2011,2027):
    for mo in(6,12):
        q=c[(c.year==y)&(c.month==mo)]
        if len(q)<15 or (y==2026 and mo==12): continue
        n=2 if pd.Timestamp(y,mo,25)>=pd.Timestamp("2019-07-16") else 3; s[j==q[-1-n]]=1
    for mo,dd in((1,16),(7,16),(2,9),(8,9)): d=pd.Timestamp(y,mo,dd); s[j==c[c.searchsorted(d,"right")-1]]=-1
note("C05",[Trade("JP",j,s,a(j,"12:31",TK),mn(C,10),.024)],"C05 petites dates de dividendes japonais")
# C06
def rang(m):
    c_=CAL[m]; g=pd.Series(1,c_).groupby(c_.to_period("M")); return g.cumsum(), g.transform("size")-g.cumsum()+1
r1,r2=rang("JP"); sj=((j.month==6)&(r2.reindex(j)<=5)|(j.month==12)&(r1.reindex(j)<=5)).to_numpy(); k=jours("AU"); q1,q2=rang("AU"); sa=(k.month.isin([3,9])&(q2.reindex(k)<=5)).to_numpy()
note("C06",[Trade("JP",j,sj,a(j,"09:01",TK),C,.04),Trade("AU",k,sa,a(k,"10:01",SY),T("AU",k,"F"),.04)],"C06 dividendes verses, Japon et Australie")
# C07
s=(j.month.isin([4,10])&(r1.reindex(j)<=3)).to_numpy(); note("C07",[Trade("JP",j,-1*s,a(j,"09:01",TK),C,.024)],"C07 debut d'exercice japonais, vendre")
pickle.dump(RES,open(B+"vague2.pkl","wb"))
# ---- test hors échantillon C01, quotidien
d=brut(["^N225","^GSPC","1321.T"],"1985-01-01"); sp=d["Close"]["^GSPC"].dropna(); ls=np.log(sp)
def hors(t,a_,b_,ferm_min=1):
    op,cl=d["Open"][t].dropna(),d["Close"][t].dropna(); z=pd.DataFrame({"o":op,"c":cl}).dropna(); z=z[z.c.diff().ne(0)]; z["pc"]=z.c.shift(1); k=z.index; pk=pd.DatetimeIndex([pd.NaT]+list(k[:-1]))
    i1=sp.index.searchsorted(k,"left")-1; i0=sp.index.searchsorted(pk.fillna(pd.Timestamp("1970-01-01")),"left")-1          # dernière séance US avant k ; séance US connue à la clôture de pk
    z["us"]=ls.to_numpy()[np.maximum(i1,0)]-ls.to_numpy()[np.maximum(i0,0)]; z["man"]=(i1-i0)-1; z["r"]=(z.c/z.o-1)*np.sign(z.us); z["faux"]=(z.o==z.pc)
    z=z[a_:b_]; z=z[(i1-i0)[np.isin(ns64(k),ns64(z.index))]>=1]; f=z[z.man>=ferm_min].r.dropna(); n=z[z.man==0].r.dropna(); t_=(f.mean()-n.mean())/(f.var()/len(f)+n.var()/len(n))**.5
    print(f"{t:7s} {a_}-{b_} retour de fête {1e4*f.mean():+6.1f} pb (n {len(f)}, t {f.mean()/f.std()*len(f)**.5:+.2f}) | ordinaires {1e4*n.mean():+5.1f} pb (n {len(n)}) | écart t {t_:+.2f} | ouvertures = clôture d'avant {100*z.faux.mean():.1f} %")
print("== C01 hors échantillon : signe du S&P cumulé, ouverture -> clôture de Tokyo")
for q in(("1985","2010"),("1985","1997"),("1998","2010"),("2011","2018"),("2019","2022"),("2023","2026")): hors("^N225",*q)
for q in(("2001","2010"),("2011","2018"),("2019","2022"),("2023","2026"),("2001","2026")): hors("1321.T",*q)
