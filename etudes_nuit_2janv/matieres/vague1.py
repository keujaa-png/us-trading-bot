from commun import *
HOCL=sans_echeance("HO=F")-sans_echeance("CL=F")
p=poche
def M01(f): return p(E.UNG,-sg(S.gaz_ecart),f,**EN)
def M02(f): return p(E.UNG,-sg(S.gaz_d1),f,**EN)
def M03(f): return p(E.UNG,-sg(S.gaz_residu4),f,**EN)
def seuil(s,sd): return (s>sd).astype(float)-(s<-sd).astype(float)
def M04(f):
    sd=S.prev_rev.rolling(252,min_periods=120).std(); return p(E.UNG,seuil(S.prev_rev,sd),f,**EN)
def M05(f):
    sd=S.prev_ano.rolling(252,min_periods=120).std(); return p(E.UNG,-seuil(S.prev_ano,sd),f,**EN)
def M06(f): return p(X.FCG-X.XLE,-sg(S.gaz_d4),f,**PA)
def M07(f): return p(E.USO,-sg(S.brut_ecart),f,**EN)
def M08(f): return p(E.USO,-sg(S.total_d4),f,**EN)
def M09(f): return panier([p(X.UGA-X.USO,-sg(S.essence_ecart),f,**PA),p(HOCL,-sg(S.distillat_ecart),f,**PA)])
def M10(f): return p(X.USO-X.BNO,-sg(S.cushing_d4),f,**PA)
def M11(f): return p(RAFF-X.XLE,-sg(S.prodraff_d4),f,**PA)
def M12(f):
    c=(2*42*P["RB=F"]+42*P["HO=F"]-3*P["CL=F"])/3; z=(c-c.rolling(252).mean())/c.rolling(252).std(); return p(RAFF-X.XLE,-seuil(z,1),f,**PA)
def M13(f): return p(X.XOP-X.SPY,-sg(S.total_d4),f,**PA)
def M14(f): return panier([p(E[a],-sg(P[b].pct_change(63,fill_method=None)-P[a].pct_change(63,fill_method=None)),f,**EN) for a,b in (("UNG","UNL"),("USO","USL"))])
def M15(f):
    d=lambda m:np.log(S["lme_"+m]).diff(63); return panier([p(E.CPER,-sg(d("Cu")),f,**EN),p(E.DBB,-sg(d("Cu")+d("Al")+d("Zn")),f,**EN)])
def M16(f):
    s=S.spread_Cu.rolling(20).mean(); return p(E.CPER,sg(s-s.rolling(252).mean()),f,**EN)
def M17(f): return p(E.CPER,sg(S.pmi_chine),f,**EN)
def M18(f):
    age=S.pub_wasde.groupby(S.pub_wasde).cumcount(); return panier([p(E[c],-sg(S["wasde_rev_"+c]).where(age<20,0),f,**CE) for c in GR])
def M19(f): return panier([p(E[c],-sg(S["wasde_niv_"+c]),f,**CE) for c in GR])
def M20(f): return p(E[GR].mean(axis=1,skipna=False),S.jour_wasde.shift(-1).fillna(0),f,cible=.15,**CE)
def M21(f):
    b=S.ge4_WWHEAT.fillna(S.ge4_SWHEAT); return panier([p(E.CORN,-sg(S.ge4_CORN),f,**CE),p(E.SOYB,-sg(S.ge4_SOYB),f,**CE),p(E.WEAT,-sg(b),f,**CE)])
def M22(f):
    s=-((S.dsci_mais>100)&pd.Series(I.month.isin([5,6,7]),I)).astype(float); return panier([p(E.CORN,s,f,**CE),p(E.SOYB,s,f,**CE)])
def M23(f):
    s=(S.nino>=.5).astype(float)-(S.nino<=-.5).astype(float); return panier([p(E.CANE,s,f,**CE)]+[p(E[c],-s,f,**CE) for c in GR])
def M24(f):
    cu=S.lme_Cu; n=pd.concat([cu.shift(252*k) for k in range(1,6)],axis=1).mean(axis=1)
    return panier([M01(f),M07(f),p(E.UGA,-sg(S.essence_ecart),f,**EN),p(E.CPER,-sg(cu/n-1),f,**EN)]+[p(E[c],-sg(S["wasde_niv_"+c]),f,**CE) for c in GR])
def M25(f): return p(X.XLU-X.XLP,sg(S.dj60),f,**PA)
NOMS={"M01":"gaz, niveau des stocks","M02":"gaz, surprise hebdo, suite","M03":"gaz, équilibre corrigé météo","M04":"gaz, révision prévision météo","M05":"gaz, vendre la peur météo","M06":"FCG-XLE, stocks de gaz 4 sem","M07":"pétrole, niveau des stocks","M08":"pétrole, tendance des stocks","M09":"essence et distillat rares contre brut","M10":"USO-BNO, stocks Cushing","M11":"raffineurs-XLE, stocks produits","M12":"raffineurs-XLE, marge retour moyenne","M13":"XOP-SPY, stocks 4 sem","M14":"portage réel UNG/UNL USO/USL","M15":"stocks LME 63 j","M16":"cuivre comptant contre 3 mois","M17":"cuivre, enquête Chine","M18":"WASDE, suite de la révision","M19":"WASDE, niveau des stocks","M20":"WASDE, prime du jour","M21":"état des cultures, suite","M22":"vendre la peur de la sécheresse","M23":"El Niño","M24":"panier théorie du stockage","M25":"XLU-XLP, degrés-jours"}
if __name__=="__main__":
    for k,n in NOMS.items():
        juger(f"{k} {n}",globals()[k])
