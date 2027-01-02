# DIAGNOSTIC 2 (après coup, hors juge) : solidité du 17 mexicain et répétition dans les autres pays
from vague1 import *
import zoneinfo
print("décalage Mexico", [pd.Timestamp(x,tz=TZ["MX"]).utcoffset().total_seconds()/3600 for x in("2015-07-01","2021-07-01","2023-07-01","2024-01-10")])
m=mm("USDMXN"); J,g=jours("D01"); an=J.year.to_numpy(); r=m.r(a(J,"09:00",TZ["MX"]),a(J,"12:00",TZ["MX"])); i=np.flatnonzero(g); i=i[(i+1<len(J))&(an[i]>=2010)]
T1=pd.DataFrame(dict(D=-1e4*r[i],L=1e4*r[i+1]),J[i]).dropna(); T1["tot"]=T1.D+T1.L
print("n",len(T1),"réussite jour D %.0f %%, lendemain %.0f %%, ensemble %.0f %%"%tuple(100*(T1[c]>0).mean() for c in T1),"| médianes %.1f %.1f %.1f"%tuple(T1.median()))
print("10 plus gros mois",T1.tot.nlargest(10).round(0).to_dict()); print("10 pires",T1.tot.nsmallest(6).round(0).to_dict())
for k in(5,10): z=T1.tot.sort_values()[:-k]; print(f"sans les {k} meilleurs mois : {z.mean():+.1f} pb (t {z.mean()/z.std()*len(z)**.5:+.2f})")
z=T1.tot.clip(-100,100); print("écrêté à 100 pb : %+.1f (t %+.2f)"%(z.mean(),z.mean()/z.std()*len(z)**.5))
q=T1[T1.index.day==17]; print("seulement quand le 17 est ouvré : n %d D %+.1f L %+.1f t ensemble %+.2f"%(len(q),q.D.mean(),q.L.mean(),q.tot.mean()/q.tot.std()*len(q)**.5)); q=T1[T1.index.day!=17]; print("échéance reportée (18, 19, 20) : n %d D %+.1f L %+.1f t ensemble %+.2f"%(len(q),q.D.mean(),q.L.mean(),q.tot.mean()/q.tot.std()*len(q)**.5))
t17=pd.DatetimeIndex([T(y,mo,17) for y,mo in mois]); J0=J.searchsorted(t17); 
for c in(10,20,30,40): pass
# heures : placebo sur la même journée
print("même règle (vendre D, racheter D+1), autres fenêtres de 3 h :"," ".join(f"{h:02d}-{h+3:02d}h {tpb(-x[i]+x[i+1])[0]:+.1f}({tpb(-x[i]+x[i+1])[1]:+.1f})" for h in(0,3,6,9,12) for x in [m.r(a(J,f"{h:02d}:00",TZ["MX"]),a(J,f"{h+3:02d}:00" if h<12 else "14:55",TZ["MX"]))]))
print("retard de 5 et 15 min à l'entrée et à la sortie :"," ".join(f"{k}:{tpb(-x[i]+x[i+1])[0]:+.1f}({tpb(-x[i]+x[i+1])[1]:+.1f})" for k in(5,15) for x in [m.r(a(J,"09:00",TZ["MX"],0,k),a(J,"12:00",TZ["MX"],0,k))]))
# est-ce le dollar ou le peso ? même fenêtre, USDCAD et EURUSD
for p,s_ in(("USDCAD",1),("EURUSD",-1),("USDZAR",1)):
    x=mm(p).r(a(J,"09:00",TZ["MX"]),a(J,"12:00",TZ["MX"])); print(f"témoin {p} (dollar) : vendre D {tpb(-s_*x[i])[0]:+.1f} (t {tpb(-s_*x[i])[1]:+.1f}), racheter le lendemain {tpb(s_*x[i+1])[0]:+.1f} (t {tpb(s_*x[i+1])[1]:+.1f})")
# répétition : même figure (jour D moins lendemain) dans les autres pays, règles et heures de la vague 1 inchangées
RES=pickle.load(open(S,"rb")); print("répétition ailleurs, jour de l'impôt moins lendemain (sens de la règle, 2011-26 ; puis 2001-10)")
tt=[]
for q_ in("D11","D12","D13","D14","D15","D03","D05","D06","D09","D16","D17"):
    x=RES[q_]; JJ,y,gg=x["J"],x["y"],x["g"]; ii=np.flatnonzero(gg); ii=ii[ii+1<len(JJ)]; d=y[ii]-y[ii+1]; yy=JJ.year.to_numpy()[ii]; z=tpb(d[yy>=2011]); z0=tpb(d[yy<2011]); tt.append(z[1]); print(f"   {q_} {R[q_][0]} {z[0]:+.1f} pb (t {z[1]:+.2f}, n {z[2]}) ; avant 2011 {z0[0]:+.1f} (t {z0[1]:+.1f})")
print("   somme des t / racine(n) : %+.2f"%(np.sum(tt)/len(tt)**.5))
x=RES["D11"]; JJ,y=x["J"],x["y"]; o={}
for k in range(1,29):
    d=dates("PL",[T(y_,mo,k) for y_,mo in mois if y_>=2011],"suiv"); p_=JJ.searchsorted(d); p_=p_[p_<len(JJ)-1]; o[k]=tpb(y[p_]-y[p_+1])
print("   Pologne, placebo par date (t) :"," ".join(f"{k}:{v[1]:+.1f}" for k,v in o.items())); print("   Pologne par période :",ligne(np.r_[[y[a_]-y[a_+1] for a_ in np.flatnonzero(x["g"]) if a_+1<len(JJ)]],np.ones(len([1 for a_ in np.flatnonzero(x["g"]) if a_+1<len(JJ)]),bool),np.array([JJ[a_].year for a_ in np.flatnonzero(x["g"]) if a_+1<len(JJ)])))
