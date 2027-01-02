import sys; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
d=brut(["SHY","IEI","IEF","TLH","TLT","EDV","TIP","VTIP","MBB","LQD","HYG","SPY","^MOVE","^VIX","ZT=F","ZF=F","ZN=F","ZB=F","UB=F","RB=F"])
c=d["Close"]
for t in c: 
    s=c[t].dropna(); print(t,s.index[0].date(),s.index[-1].date(),len(s), round(s.iloc[-1],2))
