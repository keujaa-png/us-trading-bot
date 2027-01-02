# règle 1 refaite avec de vrais ETF (Yahoo, ouverture et clôture officielles, dividendes compris), aucune donnée minute
from ctrl01 import *
from outils import _cash
from juge import brut
B=brut(["SPY","QQQ"]); V3i=pd.DatetimeIndex([x for x in V3]); 
for k,tk in (("SPY","S&P"),("QQQ","Nasdaq")):
    o,c=B["Open"][k].reindex(J),B["Close"][k].reindex(J); n=o/c.shift(1)-1-_cash; s=c/o-1; g=n-s
    print("#####",k); ligne("nuit",n[est(V3)]["2011":]); ligne("séance (vendeur)",-s[est(V3)]["2011":]); ligne("règle, brut",g[est(V3)]["2011":]); ligne("autres vendredis, brut",g[pd.Series(J.dayofweek==4,J)&~est(V3)]["2011":]); ligne("2008-2010 (ouvertures Yahoo douteuses)",g[est(V3)][:"2010"])
    x=g[est(V3)]["2011":]; print("   par an",(1e4*x.groupby(x.index.year).mean()).round(0).to_dict()); print("   depuis oct. 2023",t(x["2023-10":]),"tout",t(x))
    F=pd.Series(1e-4,J); go(f"CTRL rdv01 vrai ETF {k}, ouverture et clôture officielles, risque 3 %",g.where(est(V3))["2011":].reindex(J),g,.048,F,2,cible=.03)
    go(f"CTRL rdv01 vrai ETF {k}, ouverture et clôture officielles, risque 5 %",g.where(est(V3))["2011":].reindex(J),g,.048,F,2)
