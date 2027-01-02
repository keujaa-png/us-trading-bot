import pandas as pd,numpy as np
D="/tmp/nuit/agents/seance/hist/"
ns=pd.read_pickle(D+"NSXUSD.pkl").c; sp=pd.read_pickle(D+"SPXUSD.pkl").c
spy=pd.read_pickle("/tmp/etudes2/spy1.pkl"); k=spy.t+pd.Timedelta(hours=2); s=pd.Series(spy.close.values,pd.to_datetime(k.values)); s=s[~s.index.duplicated()].sort_index()
print("SPY",s.index[0],s.index[-1],s.groupby(s.index.year).apply(lambda x: x.index.normalize().nunique()).to_dict())
h=s.groupby(s.index.time).size(); print(h.index[0],h.index[-1],len(h))
nq=pd.read_pickle("/home/claude/data/nq.pkl"); nqc=nq.close
def best(a,b):
    out={}
    for m,x in a.groupby(a.index.to_period("Q")):
        y=b[x.index[0]:x.index[-1]]
        if len(y)<2000: continue
        r=x.resample("5min").last().pct_change(fill_method=None); best=(-9,None)
        for lag in range(-180,181,5):
            q=y.copy(); q.index=q.index+pd.Timedelta(minutes=lag); c=r.corr(q.resample("5min").last().pct_change(fill_method=None))
            if c>best[0]: best=(c,lag)
        out[str(m)]=(round(best[0],2),best[1])
    return out
print("NSX vs SPY",best(s["2010-11":],ns)); print("SPX vs SPY",best(s["2010-11":],sp)); print("NSX vs NQ 2023",best(nqc[:"2023-12"],ns))
# 1-min lag
r=nqc["2023-02":"2023-11"].pct_change(fill_method=None); q=ns["2023-02":"2023-11"].pct_change(fill_method=None)
print("lag minute",{l:round(r.corr(q.shift(l)),2) for l in (-2,-1,0,1,2)})
r=s["2012"].pct_change(fill_method=None); q=sp["2012"].pct_change(fill_method=None); print("lag SPY",{l:round(r.corr(q.shift(l)),2) for l in (-2,-1,0,1,2)})
c=nq.contract; i=np.flatnonzero((c!=c.shift()).values)[1:]
print([(str(nq.index[j]),c.iloc[j-1],c.iloc[j],nqc.iloc[j-1],nq.open.iloc[j]) for j in i][:40])
