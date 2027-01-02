import sys; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
T="STW.AX IAF.AX ISF.L IGLT.L EXX6.DE EXW1.DE CSBGC0.SW CSSMI.SW NOKSEK=X USL USO UNG UNL GSG USCI ANGL HYG CPER FXE FXY FXA FXC FXF FXB NXP MUB".split()
P=brut(T)["Close"]
for t in T:
    s=P[t].dropna(); r=s.pct_change(); z=r/r.rolling(63).std().shift(1)
    # pic suivi d'un retour : signe d'un prix faux
    k=(r.abs()>.03)&(r.shift(-1).abs()>.03)&((r+r.shift(-1)).abs()<.3*r.abs())
    print(t, "r=0:",round((r==0).mean(),3),"autocorr",round(r.autocorr(),2),"| pics retournés:",[(str(d.date()),round(r[d],3),round(r.shift(-1)[d],3)) for d in r.index[k]][:8], "| z>10:",[str(d.date()) for d in z.index[z.abs()>10]][:6])
# ETF de devises contre =X
Q=brut(["EURUSD=X","JPY=X","AUDUSD=X","CAD=X","GBPUSD=X","CHF=X"])["Close"]
for e,x,sg in (("FXE","EURUSD=X",1),("FXY","JPY=X",-1),("FXA","AUDUSD=X",1),("FXC","CAD=X",-1),("FXB","GBPUSD=X",1),("FXF","CHF=X",-1)):
    a=P[e].dropna().pct_change(); b=sg*Q[x].reindex(a.index).ffill(limit=2).pct_change()
    print(e, "corr même jour",round(a.corr(b),2),"décalé +1",round(a.corr(b.shift(-1)),2),"décalé -1",round(a.corr(b.shift(1)),2))
