# contrôles du pic du 3e vendredi, S&P et Nasdaq (calendrier seul, aucun signal)
from outils import *
plein=~COURT
def t(z): z=z.dropna(); return f"{1e4*z.mean():+6.1f} (t {z.mean()/z.std()*len(z)**.5:+.1f}, n {len(z)})"
PER=(("2008-10",None,"2010"),("2011-18","2011","2018"),("2019-22","2019","2022"),("2023-26","2023",None))
def ligne(nom,x): print(f"   {nom:46s}"," | ".join(f"{k} {t(x[a_:b_])}" for k,a_,b_ in PER))
def g01(m,he="09:30",hs="15:59",A="16:00",retard=0):
    """gains des deux jambes, tous les jours"""
    if A>="15:00": n=nuit(m,he,A=A,plusA=retard,plus=retard)[0]
    else: n=R(m,T(A,retard),T(he,retard))                                          # entrée le jour même (2h du matin)
    return n, R(m,T(he,retard),T(hs,retard if hs<"15:50" else 0)).where(plein)
if __name__=="__main__":
    for nm,m,F in (("S&P",SP,FS),("Nasdaq",NQ,FN)):
        print("#####",nm); n,s=g01(m)
        ligne("nuit jeudi 16h -> vendredi 9h30",n[est(V3)]); ligne("séance vendredi (vendeur)",-s[est(V3)]); 
        h=["16:00","18:05","20:00","02:00","03:00","08:00","09:00","09:25","09:30"]
        print("   chemin moyen, pb (cumul depuis jeudi 16h), 2011-22 / 2023-26 :"," ".join(f"{b}:{1e4*nuit(m,b)[0][est(V3)]['2011':'2022'].mean():+.0f}/{1e4*nuit(m,b)[0][est(V3)]['2023':].mean():+.0f}" for b in h[3:]))
        print("   puis depuis 9h30 :"," ".join(f"{b}:{1e4*R(m,T('09:30'),T(b))[est(V3)]['2011':'2022'].mean():+.0f}/{1e4*R(m,T('09:30'),T(b))[est(V3)]['2023':].mean():+.0f}" for b in ("09:31","09:35","09:45","10:00","10:30","11:00","12:00","13:00","14:00","15:00","15:59")))
        au=pd.Series(J.dayofweek==4,J)&~est(V3); ligne("PLACEBO nuit - séance, tous les autres vendredis",(n-s)[au]); ligne("PLACEBO nuit - séance, tous les autres jours",(n-s)[~est(V3)])
        tr=pd.DatetimeIndex([d for d in V3 if d.month%3==0]); au3=V3.difference(tr); ligne("mois trimestriels (règle)",(n-s)[est(tr)]); ligne("autres mois (règle)",(n-s)[est(au3)])
    for nm,m,F in (("Nasdaq",NQ,FN),("S&P",SP,FS)):
        def c(lab,he="09:30",hs="15:59",A="16:00",retard=0,cible=.05,jours=V3,ote=0):
            n,s=g01(m,he,hs,A,retard); g=n-s; x=g.where(est(jours))
            if ote: x=x.drop(x["2011":].nlargest(ote).index).reindex(J)
            return go(f"CTRL rdv01 {nm} {lab}",x,g,.048,F,2,cible=cible)
        c("règle"); c("exécution 1 min plus tard (9h31)",retard=1); c("exécution 5 min plus tard",retard=5)
        c("bascule à 9h00",he="09:00"); c("bascule à 9h15",he="09:15"); c("bascule à 9h45",he="09:45"); c("bascule à 10h00",he="10:00")
        c("sortie 12h",hs="12:00"); c("sortie 14h",hs="14:00"); c("sortie 15h",hs="15:00")
        c("entrée 15h jeudi",A="15:00"); c("entrée 18h05 jeudi",A="18:05"); c("entrée 2h vendredi",A="02:00")
        c("2e vendredi",jours=pd.DatetimeIndex([seance_le(nieme(k,4,2)) for k in MOIS if J[0]<nieme(k,4,2)<=J[-1]])); c("4e vendredi",jours=pd.DatetimeIndex([seance_le(nieme(k,4,4)) for k in MOIS if J[0]<nieme(k,4,4)<=J[-1]]))
        c("une séance plus tard",jours=pd.DatetimeIndex([J[jj[x]+1] for x in V3 if jj[x]+1<len(J)])); c("sans les 5 meilleurs",ote=5); c("risque 3 %",cible=.03); c("risque 2 %",cible=.02)
    k="CTRL rdv01 Nasdaq risque 3 %"; g=GAINS[k]
    print("corrélations quotidiennes",{c:round(g["2011":].corr(ROBOT[c]["2011":]),2) for c in ROBOT}); d=est(V3).reindex(I).fillna(False); print("les seuls jours joués",{c:round(g[d]["2011":].corr(ROBOT[c][d]["2011":]),2) for c in ("zone","soir","dual_momentum","pensions","robot")})
    for k in ("CTRL rdv01 Nasdaq règle","CTRL rdv01 S&P règle"): x=BRUT[k]; print(k,"par an",(1e4*x.groupby(x.index.year).mean()).round(0).to_dict(),"réussite",round((x["2011":]>0).mean(),2)); print("   pires",(1e4*x.nsmallest(5)).round(0).to_dict(),"meilleurs",(1e4*x.nlargest(5)).round(0).to_dict())
    print("commun S&P et Nasdaq 2023-26"); a_=pd.concat([BRUT["CTRL rdv01 S&P règle"],BRUT["CTRL rdv01 Nasdaq règle"]],axis=1).dropna(); print({p:(1e4*a_[b:c_].mean()).round(1).tolist() for p,b,c_ in PER}, "corr",round(a_.iloc[:,0].corr(a_.iloc[:,1]),2))
    pd.to_pickle((GAINS,BRUT),ICI+"data/ctrl01.pkl")
