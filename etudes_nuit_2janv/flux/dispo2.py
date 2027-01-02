from outils import *
d=brut("PFF AMLP BIZD IWC GDXJ VNQ TIP LQD EPI EWU EZA EWY IITB.MI BTP10.MI ITB.MI IFRB.AS IFRB.L IFRB.DE IFRF.MI XFRB.DE EMIT.PA CNB.PA X710.DE IBGM.AS CBE7.AS".split())["Close"]
for t in d:
    s=d[t].dropna(); r=s.pct_change(); k=(r.abs()>.02)&((r+r.shift(-1)).abs()<.3*r.abs())
    print(t,s.index[0].date(),s.index[-1].date(),len(s),"max",round(r.abs().max(),3),"pics",k.sum(),"r=0",round((r==0).mean(),3),"vol",round(r.std()*252**.5,3))
