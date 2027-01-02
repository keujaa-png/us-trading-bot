from base import *
u=serie("GRXEUR"); l=u.index.tz_convert(PA); j=l.tz_localize(None).normalize()
y=brut(["^GDAXI","^STOXX50E","^FCHI"],"2009-01-01")["Close"]
q=pd.DataFrame({"min":u.groupby(j).min(),"max":u.groupby(j).max(),"der":u.groupby(j).last(),"n":u.groupby(j).size()}).join(y.reindex(columns=["^GDAXI","^STOXX50E"])).ffill()
q["dax"]=q.der/q["^GDAXI"]; q["estx"]=q.der/q["^STOXX50E"]; q["etat"]=np.where((q.dax-1).abs()<.03,"DAX",np.where((q.estx-1).abs()<.03,"ESTX","?"))
c=q["2018":]; ch=c[c.etat!=c.etat.shift()]; print(ch[["min","max","der","n","^GDAXI","^STOXX50E","etat"]].to_string())
mix=q[(q["max"]/q["min"]>1.5)]; print("jours mélangés",len(mix)); print(mix[["min","max","n"]].head(20))
r=u.pct_change(fill_method=None).abs(); print("minutes avec saut > 50 % :",int((r>.5).sum())); print("jours par an",q.groupby(q.index.year).size().to_dict()); print(q["2023-06":"2023-12"].groupby(pd.Grouper(freq="MS")).agg(n=("n","sum"),j=("n","size")))
