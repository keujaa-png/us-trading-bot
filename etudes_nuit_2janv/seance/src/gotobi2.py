from gotobi import *
c=longue(); U=M(c); G=jours_gotobi(); an=JP.year
def ligne(nom,r,g,cout=1e-4):
    f=idee(r,g,1,cout); ok,d_,s=juger("CONTROLE gotobi "+nom,f,montrer=False); x=pd.Series(r,JP)[g].dropna(); o=f(1); av=sharpe(o[pd.Timestamp("2001-04-01"):pd.Timestamp("2010-12-31")])
    pb=[1e4*x[(x.index.year>=i)&(x.index.year<=j)].mean() for i,j in ((2001,2010),(2011,2018),(2019,2026))]
    print(f"{nom:42s} pb/trade {pb[0]:+5.1f} {pb[1]:+5.1f} {pb[2]:+5.1f} | S 2001-10 {av:+.2f} 2011-18 {s[0]:+.2f} 2019-26 {s[1]:+.2f} | ajoute {d_[0]:+.1f} ({d_[1]:+.1f} {d_[2]:+.1f})",flush=True); return f
r=rend(U); ligne("regle",r,G)
for h,dj in (("22:00",-1),("23:00",-1),("02:00",0),("04:00",0)):
    ligne("entree "+h,rend(U,h1=h,dj=dj),G)
for h in ("09:30","09:45","10:05","10:15"): ligne("sortie "+h,rend(U,h2=h),G)
ligne("execution 5 min plus tard (entree+sortie)",rend(U,retard=6),G)
ligne("lendemain ouvre",r,np.r_[False,G[:-1]]); ligne("veille ouvree",r,np.r_[G[1:],False])
ligne("placebo 3-8-13-18-23-28",r,jours_gotobi((3,8,13,18,23,28),False)&~G)
ligne("sans fin de mois",r,jours_gotobi(fin=False)); ligne("fin de mois seule",r,jours_gotobi((),True))
ligne("report au jour suivant",r,jours_gotobi(suivant=True))
# par jour de chute du calendrier
print("par date :",{k:round(1e4*np.nanmean(r[jours_gotobi(k2,f2)]),1) for k,k2,f2 in (("5",(5,),0),("10",(10,),0),("15",(15,),0),("20",(20,),0),("25",(25,),0),("fin",(),1))})
print("par jour de semaine :",{d:(round(1e4*np.nanmean(r[G&(JP.dayofweek==d)]),1),int((G&(JP.dayofweek==d)).sum())) for d in range(5)})
# décalés (week-end/férié -> plusieurs échéances d'un coup) contre date exacte
ex=np.array([d.day in (5,10,15,20,25) for d in JP]); print("date exacte",round(1e4*np.nanmean(r[G&ex]),1),"avancee ou fin de mois",round(1e4*np.nanmean(r[G&~ex]),1))
# profil horaire
b=["00:01","02:00","04:00","06:00","07:15","08:00","09:00","09:30","09:55","10:30","12:00","15:00","18:00"]; lun=JP.dayofweek==0
print("profil (hors lundi) gotobi / autres, pb :")
for i in range(len(b)-1):
    z=U.r(a(JP,b[i],TK),a(JP,b[i+1],TK)); print("  ",b[i],b[i+1],*[f"{1e4*np.nanmean(z[G&~lun&q]):+.1f}/{1e4*np.nanmean(z[~G&~lun&q]):+.1f}" for q in (an<=2010,(an>2010)&(an<2019),an>=2019)])
# EURUSD placebo, EURJPY controle (2012-2026)
e=fx("EURUSD")[0]; ME=M(e); re=rend(ME); print("EURUSD gotobi",round(1e4*np.nanmean(re[G]),1),"autres",round(1e4*np.nanmean(re[~G]),1)); rj=(1+r)*(1+re)-1; print("EURJPY gotobi",round(1e4*np.nanmean(rj[G]),1),"autres",round(1e4*np.nanmean(rj[~G]),1))
# vrais bid/ask FXCM
_,f=fx("USDJPY"); f.index=f.index.tz_localize("UTC"); MA,MB=M(f.ask.astype(float)),M(f.bid.astype(float)); A=pd.DatetimeIndex(np.where(lun,ns64(a(JP,"07:15",TK).tz_convert("UTC")),ns64(a(JP,"00:01",TK).tz_convert("UTC")))).tz_localize("UTC"); B=a(JP,"09:55",TK)
rb=MB.p(B)/MA.p(A)-1; q=G&~np.isnan(rb)&~np.isnan(r); print("FXCM bid/ask : ecart paye pb",round(1e4*np.mean(r[q]-rb[q]),2),"net",round(1e4*np.mean(rb[q]),1)); ligne("vrai bid/ask FXCM + 0,4 pb de commission",rb,G,.4e-4)
# sans les 5 meilleurs jours ; par an
o=idee(r,G)(1); h=o.copy(); h[h.nlargest(5).index]=0; juger("CONTROLE gotobi sans les 5 meilleurs jours",lambda k:h)
print("gain %/an",(100*o[o.index.year>=2001].groupby(o[o.index.year>=2001].index.year).sum()).round(1).to_dict()); print("correlations",ROBOT["2011":].corrwith(o["2011":]).round(2).to_dict())
w=(o/ pd.Series(1,I)); 
for cible in (.02,.03,.04): juger(f"CONTROLE gotobi risque {cible:.0%}",idee(r,G,cible=cible))
o.to_pickle("/tmp/nuit/agents/seance/gotobi.pkl")
