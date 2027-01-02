# témoin positif : mon code retrouve-t-il le gotobi du yen ? (aucun appel au juge)
from regles import *
import jpholiday
U=M(pd.read_pickle(D+"USDJPY_long.pkl")); d=pd.date_range("2001-01-04","2026-12-25"); J=d[[x.dayofweek<5 and not jpholiday.is_holiday(x.date()) and not(x.month==12 and x.day==31) and not(x.month==1 and x.day<=3) for x in d]]
L=[T(y,m,k) for y,m in mois for k in(5,10,15,20,25)]+[fdm(y,m) for y,m in mois]; t=J[[max(J.searchsorted(x,"right")-1,0) for x in L]]; g=J.isin(t)
A=a(J,"00:00",TK); A=pd.DatetimeIndex(np.where(J.dayofweek==0,ns64(a(J,"07:15",TK).tz_convert("UTC")),ns64(A.tz_convert("UTC")))).tz_localize("UTC"); y=U.r(A,a(J,"09:55",TK)); an=J.year.to_numpy()
for n,k in(("gotobi",g),("autres",~g)): print(n," | ".join("%d-%d %+.1f (t %+.1f, n %d)"%((i,j)+tpb(y[k&(an>=i)&(an<=j)])) for i,j in PER))
