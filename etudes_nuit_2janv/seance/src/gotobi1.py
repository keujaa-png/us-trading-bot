from gotobi import *
U=M(longue()); G=jours_gotobi(); r=rend(U); an=JP.year
t=pd.DataFrame({"gotobi pb":1e4*pd.Series(r[G]).groupby(an[G]).mean(),"n":pd.Series(r[G]).groupby(an[G]).count(),"autres pb":1e4*pd.Series(r[~G]).groupby(an[~G]).mean()}); print(t.round(1).T.to_string())
for lab,q in (("2001-2011",an<=2011),("2012-2018",(an>2011)&(an<2019)),("2019-2026",an>=2019)):
    x=r[G&q]; y=r[~G&q]; x=x[~np.isnan(x)]; y=y[~np.isnan(y)]; print(lab,"gotobi %.1f pb (t %.1f, n %d) autres %.1f pb (t %.1f)"%(1e4*x.mean(),x.mean()/x.std()*len(x)**.5,len(x),1e4*y.mean(),y.mean()/y.std()*len(y)**.5))
f=idee(r,G); juger("seance04b gotobi donnees completees",f); print(stat(f)); g=f(1); print("Sharpe 2001-2010",sharpe(g[pd.Timestamp("2001-04-01"):pd.Timestamp("2010-12-31")]))
r2=U.r(a(JP,"09:55",TK,0,1),a(JP,"15:00",TK)); juger("seance26 gotobi le retour",idee(r2,G,-1)); print("   retour pb",-1e4*np.nanmean(r2[G]),"autres",-1e4*np.nanmean(r2[~G]))
