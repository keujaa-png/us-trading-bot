# lecture descriptive de N1 (essai déjà inscrit) : par an, profil, signature d'un flux forcé
from outils import *
U=prix_m("USDJPY"); G=jours_gotobi(); an=JP.year; A,B=bornes(); y=U.r(A,B)+np.nan_to_num(finance(A,B)); mm=np.asarray(JP.to_period("M").astype(str)); rang=pd.Series(1,JP).groupby(mm).cumsum().to_numpy(); g=(rang<=2)&~G
for k in range(2021,2027): print(k,"%.1f pb (t %.1f, n %d)"%tpb(y[g&(an==k)]),"| 2e jour ouvre %.1f (n %d)"%(tpb(y[g&(rang==2)&(an==k)])[0],(g&(rang==2)&(an==k)).sum()))
n=an>=2024; lo=~lun
for lab,q in (("debut de mois 2024-26",g&n),("2e jour ouvre 2024-26",g&n&(rang==2)),("debut de mois 2001-23",g&~n),("autres jours 2024-26",~g&~G&n)):
    o=[lab]
    for h1,h2 in (("00:01","07:15"),("07:15","09:00"),("09:00","09:55"),("09:55","10:30"),("09:55","11:55")): o.append(f"{h1}-{h2} {tpb(U.r(a(JP,h1,TK),a(JP,h2,TK))[q&lo])[0]:+.1f}")
    print("  ".join(o))
u,v=y[g&n],y[g&~n]; u=u[~np.isnan(u)]; v=v[~np.isnan(v)]; w=y[~g&~G&n]; w=w[~np.isnan(w)]; print("2024-26 contre 2001-23 : %+.1f pb (+- %.1f) ; contre autres jours 2024-26 : %+.1f (+- %.1f)"%(1e4*(u.mean()-v.mean()),1e4*(u.var()/len(u)+v.var()/len(v))**.5,1e4*(u.mean()-w.mean()),1e4*(u.var()/len(u)+w.var()/len(w))**.5)); s=np.sort(u); print("sans les 3 meilleurs",round(1e4*s[:-3].mean(),1),"mediane",round(1e4*np.median(u),1))
