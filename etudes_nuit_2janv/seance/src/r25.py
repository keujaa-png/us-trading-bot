import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from base import *
Q,_=nq(); L=[pd.read_parquet(f"/home/claude/data/coder_{y}.parquet")[["open","close","volume","delta"]] for y in range(2023,2027)]; d=pd.concat(L); d=d[~d.index.duplicated()]
m=(d.index.hour*60+d.index.minute); q=(m>=570)&(m<630); g=d[q].groupby(d.index[q].normalize())[["delta","volume"]].sum(); x=(g.delta/g.volume).reindex(J)
rk=x.abs().rolling(63,min_periods=40).apply(lambda z:(z[:-1]<z[-1]).mean(),raw=True); y=S(Q.r(a(J,"10:31"),a(J,"15:59"))).where(~COURT); c=pd.Series(frais_nq(a(J,"09:00")),J)
f=final(np.sign(x)*(rk>2/3),y,y,c,.33); g1=f(1); g1=g1["2023-04":]; print("seance25 delta du matin 2023-26 : Sharpe",round(sharpe(g1),2),"gain %/an",round(25200*g1.mean(),1),"par an",(100*g1.groupby(g1.index.year).sum()).round(1).to_dict()); print(stat(lambda k:f(k)))
