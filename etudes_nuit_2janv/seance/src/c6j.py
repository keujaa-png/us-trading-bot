from gotobi import *
import json
j=json.load(open("/tmp/nuit/agents/seance/yahoo/6J=F.json"))["chart"]["result"][0]; q=j["indicators"]["quote"][0]; s=pd.Series(q["close"],pd.to_datetime(j["timestamp"],unit="s",utc=True)).dropna(); s=s[~s.index.duplicated()]
print("6J=F",s.index[0],s.index[-1],len(s), s.index.minute.value_counts().head(3).to_dict())
F=M(s,stale=75); U=M(longue()); G=jours_gotobi(); q=(JP>=s.index[0].tz_localize(None))&(JP<=pd.Timestamp("2026-12-24"))&(JP.dayofweek!=0)
for h in ("09:00","10:00"):
    x=1/(1+F.r(a(JP,"00:00",TK),a(JP,h,TK)))-1; y=U.r(a(JP,"00:00",TK),a(JP,h,TK)); ok=q&~np.isnan(x)&~np.isnan(y)&(np.abs(x)<.03)
    print(h,"n",(ok&G).sum(),"gotobi 6J %.1f pb, comptant %.1f pb"%(1e4*x[ok&G].mean(),1e4*y[ok&G].mean()),"| autres 6J %.1f, comptant %.1f"%(1e4*x[ok&~G].mean(),1e4*y[ok&~G].mean()),"corr",round(np.corrcoef(x[ok],y[ok])[0,1],3))
