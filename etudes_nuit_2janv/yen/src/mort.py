# Descriptif : le gotobi est-il mort ? (aucun essai de stratégie)
from outils import *
import pickle
Z_=pickle.load(open(Y+"data/A.pkl","rb")); r,G,F=Z_["r"],Z_["G"],Z_["F"]; an=JP.year; U=prix_m("USDJPY"); y=r+F; rng=np.random.default_rng(1)
# 1 gain / agitation
v=pd.Series(r,JP)[~lun].rolling(63,min_periods=40).std().shift(1).reindex(JP).ffill().to_numpy(); z=y/v
print("1. gain par opération en nombre d'écarts-types de la fenêtre (x100)")
for i,j in PER: 
    q=G&(an>=i)&(an<=j)&~np.isnan(z); q2=~G&(an>=i)&(an<=j)&~np.isnan(z); print("  ",i,j,"gotobi %.1f (t %.1f) autres %.1f | agitation fenetre %.0f pb"%(100*z[q].mean(),z[q].mean()/z[q].std()*q.sum()**.5,100*z[q2].mean(),1e4*np.nanmean(v[q])))
# 2 2023-26 contre avant
ok=~np.isnan(y)
def d(u,w): e=u.mean()-w.mean(); s=(u.var()/len(u)+w.var()/len(w))**.5; return 1e4*e,1e4*s,e/s
for lab,Q1,Q2 in (("2023-26 moins 2001-22",an>=2023,an<2023),("2019-26 moins 2001-18",an>=2019,an<2019)):
    print("2.",lab,"gotobi %+.1f pb (+- %.1f, t %+.1f)"%d(y[G&ok&Q1],y[G&ok&Q2]),"| exces sur les autres jours : %+.1f (+-%.1f) contre %+.1f (+-%.1f)"%(d(y[G&ok&Q1],y[~G&ok&Q1])[:2]+d(y[G&ok&Q2],y[~G&ok&Q2])[:2]))
# exces par periode
for i,j in PER: q=ok&(an>=i)&(an<=j); print("   exces gotobi - autres jours",i,j,"%+.1f pb (+- %.1f, t %+.1f)"%d(y[G&q],y[~G&q]))
# 3 rupture inconnue, rendements standardisés
g=z[G&~np.isnan(z)]; dg=JP[G&~np.isnan(z)]; n=len(g); lo,hi=int(.1*n),int(.9*n)
def sup(x): 
    c=np.cumsum(x); k=np.arange(1,n+1); m1=c/k; m2=(c[-1]-c)/np.maximum(n-k,1); s=x.std()*(1/k+1/np.maximum(n-k,1))**.5; t=np.abs(m1-m2)/s; return t[lo:hi].max(),lo+t[lo:hi].argmax()
s0,k0=sup(g); p=np.mean([sup(rng.permutation(g))[0]>=s0 for _ in range(4000)]); print("3. rupture la plus forte",dg[k0].date(),"t %.2f, p par permutation %.2f ; avant %.1f après %.1f (x100)"%(s0,p,100*g[:k0].mean(),100*g[k0:].mean()))
# pente linéaire dans le temps
x=np.arange(n)/n; X=np.c_[np.ones(n),x]; b=np.linalg.lstsq(X,g,rcond=None)[0]; e=g-X@b; se=(e.var()*np.linalg.inv(X.T@X)[1,1])**.5; print("   pente lineaire sur 26 ans : %.1f (x100, t %.1f)"%(100*b[1],b[1]/se))
# 4 estimation actuelle : moyenne récente mélangée au passé. L'écart-type de la dérive entre périodes de 4 ans est estimé sur les blocs
bl=[(2001,2004),(2005,2008),(2009,2012),(2013,2016),(2017,2019),(2020,2022),(2023,2026)]; M_=np.array([y[G&ok&(an>=i)&(an<=j)].mean()*1e4 for i,j in bl]); S_=np.array([1e4*y[G&ok&(an>=i)&(an<=j)].std()/(G&ok&(an>=i)&(an<=j)).sum()**.5 for i,j in bl]); print("4. blocs",dict(zip([f"{i}-{str(j)[2:]}" for i,j in bl],[f"{m:.1f}+-{s:.1f}" for m,s in zip(M_,S_)])))
Q=(((M_-np.average(M_,weights=1/S_**2))/S_)**2).sum(); w=1/S_**2; t2=max(0,(Q-len(bl)+1)/(w.sum()-(w**2).sum()/w.sum())); print("   test d'homogeneite Q %.1f pour %d degres, tau %.1f pb"%(Q,len(bl)-1,t2**.5))
for tau in (1.,2.,3.): mu=np.average(M_[:-1],weights=1/(S_[:-1]**2+tau**2)); k=tau**2/(tau**2+S_[-1]**2); print("   si l'effet vrai varie de +-%.0f pb d'un bloc à l'autre : estimation 2023-26 = %.1f pb (+- %.1f)"%(tau,mu+k*(M_[-1]-mu),(k)**.5*S_[-1]))
# 5 profil
b=["00:01","02:00","04:00","06:00","07:15","08:00","08:30","09:00","09:30","09:45","09:55","10:05","10:30","12:00","15:00"]; vp=pd.DatetimeIndex(np.r_[JP[:1],JP[:-1]])
print("5. profil hors lundi, comptant, pb : gotobi moins autres jours"); pre=U.r(a(vp,"15:00",TK),a(JP,"00:01",TK)); m=~lun
print("   %-14s"%"15h v.->0h",*["%+5.1f"%(1e4*(np.nanmean(pre[G&m&(an>=i)&(an<=j)])-np.nanmean(pre[~G&m&(an>=i)&(an<=j)]))) for i,j in PER])
for k in range(len(b)-1):
    zz=U.r(a(JP,b[k],TK),a(JP,b[k+1],TK)); print("   %-14s"%(b[k]+"-"+b[k+1]),*["%+5.1f"%(1e4*(np.nanmean(zz[G&m&(an>=i)&(an<=j)])-np.nanmean(zz[~G&m&(an>=i)&(an<=j)]))) for i,j in PER],"| gotobi seul",*["%+5.1f"%(1e4*np.nanmean(zz[G&m&(an>=i)&(an<=j)])) for i,j in PER])
# 6 pic absolu du fixing, rapporté à la fenêtre calme 10h30-10h36
k=np.abs(U.r(a(JP,"09:50",TK),a(JP,"09:56",TK))); k2=np.abs(U.r(a(JP,"10:30",TK),a(JP,"10:36",TK))); print("6. mouvement absolu 9h50-9h56 / 10h30-10h36 : gotobi",{f"{i}-{str(j)[2:]}":round(np.nanmean(k[G&(an>=i)&(an<=j)])/np.nanmean(k2[G&(an>=i)&(an<=j)]),2) for i,j in PER},"autres",{f"{i}-{str(j)[2:]}":round(np.nanmean(k[~G&(an>=i)&(an<=j)])/np.nanmean(k2[~G&(an>=i)&(an<=j)]),2) for i,j in PER})
# 7 par an, par date
s=pd.Series(1e4*y[G&ok],JP[G&ok]); print("7. par an",s.groupby(s.index.year).mean().round(1).to_dict())
for nom,js,f in (("5",(5,),0),("10",(10,),0),("15",(15,),0),("20",(20,),0),("25",(25,),0),("fin",(),1)):
    gg=jours_gotobi(js,f); print("   date",nom,*["%+5.1f (n %d)"%(1e4*np.nanmean(y[gg&(an>=i)&(an<=j)]),(gg&ok&(an>=i)&(an<=j)).sum()) for i,j in PER])
# 8 bruit enlevé : régression sur les mouvements mondiaux de la même fenêtre (EURUSD, AUDUSD, Nasdaq), 2012-2026
A,B=bornes(); q0=pd.read_pickle(D+"NQ_long.pkl"); NQm=M(q0.close,q0.k); X=np.c_[np.ones(len(JP)),prix_m("EURUSD").r(A,B),prix_m("AUDUSD").r(A,B),NQm.r(A,B)]; del q0
for i,j in ((2011,2018),(2019,2022),(2023,2026)):
    q=ok&(an>=i)&(an<=j)&~np.isnan(X).any(1); XX=np.c_[X[q],G[q].astype(float)]; b=np.linalg.lstsq(XX,y[q],rcond=None)[0]; e=y[q]-XX@b; iv=np.linalg.inv(XX.T@XX); se=(iv@(XX.T*(e**2))@XX@iv)[-1,-1]**.5
    b2=np.linalg.lstsq(XX[:,[0,-1]],y[q],rcond=None)[0]; print("8. exces gotobi, bruit mondial enleve",i,j,"%+.1f pb (+- %.1f, t %.1f), brut %+.1f, R2 %.2f"%(1e4*b[-1],1e4*se,b[-1]/se,1e4*b2[-1],1-e.var()/y[q].var()))
