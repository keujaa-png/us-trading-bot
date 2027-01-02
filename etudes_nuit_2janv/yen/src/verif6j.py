from outils import *
import json
def yah(t):
    j=json.load(open(f"/tmp/nuit/agents/seance/yahoo/{t}.json"))["chart"]["result"][0]; q=j["indicators"]["quote"][0]; s=pd.Series(q["close"],pd.to_datetime(j["timestamp"],unit="s",utc=True)).dropna(); return s[~s.index.duplicated()]
s=yah("6J=F"); print(s.index[0],s.index[-1]); F=M(s,stale=75); U=prix_m("USDJPY")
W=pd.bdate_range("2024-08-12","2026-12-24")
for lab,h1,h2,dj in (("nuit 16h->20h NY","16:00","20:00",0),("journee 9h->16h NY (pas de bascule)","09:00","16:00",0)):
    A,B=a(W,h1,NY),a(W,h2,NY,dj); f=1/(1+F.r(A,B))-1; u=U.r(A,B); d=1e4*(f-u); ok=~np.isnan(d)&(np.abs(d)<25)
    n=nuits(A,B); c=1e4*finance(A,B)
    print(lab,"exclus (roulement/trou)",(np.abs(d)>=25).sum())
    for k in range(5):
        q=ok&(W.dayofweek==k); print("   jour",k,"n",q.sum(),"6J - comptant %.2f pb (+- %.2f), attendu %.2f"%(d[q].mean(),d[q].std()/max(q.sum(),1)**.5,c[q].mean()))
