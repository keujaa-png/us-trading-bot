from base import *
T={"JPXJPY":TK,"GRXEUR":PA,"HKXHKD":HKT,"AUXAUD":SY,"UKXGBP":LO,"FRXEUR":PA,"ETXEUR":PA}
for p in sys.argv[1:]:
    u=serie(p); l=u.index.tz_convert(T[p]); k=l.dayofweek<5; n=pd.DataFrame({"y":l.year[k],"h":l.hour[k]*2+l.minute[k]//30,"d":l.normalize()[k]})
    nd=n.groupby("y").d.nunique(); t=n.groupby(["y","h"]).size().unstack(fill_value=0).div(nd,axis=0).round(0).astype(int); t.columns=[f"{c//2}{'h' if c%2==0 else ':'}" for c in t.columns]
    print("##",p); print(t.to_string())
