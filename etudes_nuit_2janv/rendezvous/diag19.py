# diagnostics règles 1 et 19
from outils import *
import contextlib
plein=~COURT; clos=lambda m,A,pA=0: R(m,T(A,pA),T("15:59")).where(plein)
def t(z): z=z.dropna(); return f"{1e4*z.mean():+6.1f} (t {z.mean()/z.std()*len(z)**.5:+.1f}, n {len(z)})"
spa=prix(["SPY"]).SPY.pct_change(fill_method=None)-CASH
mo=pd.Series(I.to_period("M"),I); reste=RESTE=(pd.Series(1,I)[::-1].groupby(mo[::-1].to_numpy()).cumsum()[::-1]-1).where(I<"2026-12-01")
print("== gain quotidien SPY (clôture à clôture, moins cash) selon le nombre de séances avant la fin du mois ; moyenne de toutes les séances retirée")
for ep,(a_,b_) in {"T+3 1999-2007":("1999","2007"),"T+3 2008-2010":("2008","2010"),"T+3 2011-sept2017":("2011","2017-09-04"),"T+2 sept2017-mai2024":("2017-09-05","2024-05-27"),"T+1 depuis mai2024":("2024-05-28","2026-11-30")}.items():
    x=spa[a_:b_]; x=x-x.mean(); print(f"{ep:22s}"," ".join(f"J-{k}:{1e4*x[reste[a_:b_]==k].mean():+5.0f}(t{x[reste[a_:b_]==k].mean()/x[reste[a_:b_]==k].std()*(reste[a_:b_]==k).sum()**.5:+.1f})" for k in range(8,-1,-1)))
js=clos(SP,"09:31"); rs=reste.reindex(J)
print("== séance seule 9h31-15h59")
for ep,(a_,b_) in {"T+3 2008-2010":("2008","2010"),"T+3 2011-sept2017":("2011","2017-09-04"),"T+2 sept2017-mai2024":("2017-09-05","2024-05-27"),"T+1 depuis mai2024":("2024-05-28","2026-11-12")}.items():
    x=js[a_:b_]; x=x-x.mean(); print(f"{ep:22s}"," ".join(f"J-{k}:{1e4*x[rs[a_:b_]==k].mean():+5.0f}(t{x[rs[a_:b_]==k].mean()/x[rs[a_:b_]==k].std()*(rs[a_:b_]==k).sum()**.5:+.1f})" for k in range(8,-1,-1)))
kk=pd.Series(np.where(J<"2017-09-05",3,np.where(J<"2024-05-28",2,1)),J)
ncl=nuit(SP,"15:59",A="15:59")[0].where(plein)
print("== règle 19, chaque jambe"); V19=J[(rs==kk).to_numpy()]; L19=pd.DatetimeIndex([J[jj[d]+1] for d in V19 if jj[d]+1<len(J)])
for n,x in (("vente séance",-js[est(V19)]),("achat clôture-clôture",ncl[est(L19)])):
    print(n,"| 2008-10",t(x[:"2010"]),"| 2011-18",t(x["2011":"2018"]),"| 2019-22",t(x["2019":"2022"]),"| 2023-26",t(x["2023":]))
def r19(dec,m=SP,F=FS,cible=.05,nom=None):
    n_=nuit(m,"15:59",A="15:59")[0].where(plein); y=clos(m,"09:31"); v=J[(rs==kk+dec).to_numpy()]; l=pd.DatetimeIndex([J[jj[d]+1] for d in v if jj[d]+1<len(J)])
    g=pd.Series(np.nan,J); g[est(v)]=-y[est(v)]; g=g.fillna(n_.where(est(l))); return go(nom,g,n_,.096,F,cible=cible)
for d in (-1,1,2,3): r19(d,nom=f"DIAG rdv19 décalée de {d} séance(s) plus tôt")
r19(0,NQ,FN,nom="DIAG rdv19 sur le Nasdaq"); r19(0,cible=.03,nom="DIAG rdv19 risque 3 %"); r19(0,cible=.02,nom="DIAG rdv19 risque 2 %")
print("== règle 1")
na,nv=nuit(SP,"09:30"); js=clos(SP,"09:30"); g=na-js
for n,x in (("nuit jeudi 16h -> vendredi 9h30",na),("séance du vendredi, vendeur",-js)):
    x=x[est(V3)]; print(n,"| 2008-10",t(x[:"2010"]),"| 2011-18",t(x["2011":"2018"]),"| 2019-22",t(x["2019":"2022"]),"| 2023-26",t(x["2023":]))
for k in (1,2,4): d=pd.DatetimeIndex([seance_le(nieme(m,4,k)) for m in MOIS if J[0]<nieme(m,4,k)<=J[-1]]); go(f"DIAG rdv01 {k}e vendredi (placebo)",g.where(est(d)),g,.048,FS,2)
a2=nuit(NQ,"09:30")[0]; g2=a2-clos(NQ,"09:30"); go("DIAG rdv01 sur le Nasdaq",g2.where(est(V3)),g2,.048,FN,2)
d=pd.DatetimeIndex([J[jj[x]+1] for x in V3 if jj[x]+1<len(J)]); go("DIAG rdv01 une séance plus tard",g.where(est(d)),g,.048,FS,2)
go("DIAG rdv01 risque 3 %",g.where(est(V3)),g,.048,FS,2,cible=.03)
x=(g-2*FS)[est(V3)]; print("par an",(1e4*x.groupby(x.index.year).mean()).round(0).to_dict()); x=(g2-2*FN)[est(V3)]; print("par an Nasdaq",(1e4*x.groupby(x.index.year).mean()).round(0).to_dict())
