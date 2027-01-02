import pandas as pd,numpy as np
D="/tmp/nuit/agents/seance/hist/"
sp=pd.read_pickle(D+"SPXUSD.pkl").c; ns=pd.read_pickle(D+"NSXUSD.pkl").c
spy=pd.read_pickle("/tmp/etudes2/spy1.pkl"); k=spy.t+pd.Timedelta(hours=2); s=pd.Series(spy.close.values,pd.to_datetime(k.values)); s=s[~s.index.duplicated()].sort_index()
nq=pd.read_pickle("/home/claude/data/nq.pkl").close["2023"]
def scan(ref,y,name):
    res={}
    for w,x in ref.groupby(ref.index.to_period("W")):
        if w.start_time.month not in (3,4,10,11): continue
        z=y[x.index[0]-pd.Timedelta(hours=3):x.index[-1]+pd.Timedelta(hours=3)]
        if len(z)<1000: continue
        r=x.resample("5min").last().pct_change(fill_method=None); b=(-9,0)
        for lag in (-120,-60,0,60):
            q=z.copy(); q.index=q.index+pd.Timedelta(minutes=lag); c=r.corr(q.resample("5min").last().pct_change(fill_method=None))
            if c>b[0]: b=(c,lag)
        res[w.start_time]=b
    r=pd.DataFrame(res,index=["c","lag"]).T
    from datetime import date
    # semaine en été US / EU
    def us(t): return bool(t.tz_localize("America/New_York").dst())
    def eu(t): return bool(t.tz_localize("Europe/London").dst())
    r["us"]=[us(t+pd.Timedelta(hours=12)) for t in r.index]; r["eu"]=[eu(t+pd.Timedelta(hours=12)) for t in r.index]
    print(name); print(r.groupby(["us","eu","lag"]).size()); print("corr mediane",r.c.median(), r[r.us!=r.eu].to_string())
scan(s["2011":"2020"],sp,"SPX"); scan(nq,ns,"NSX 2023")
for p in ("USDJPY","EURUSD","GBPUSD","AUDUSD"):
    try: f=pd.read_pickle(D+p+".pkl")
    except Exception as e: print(p,e); continue
    m=(f.bid+f.ask)/2; a=m.pct_change(fill_method=None).abs(); 
    for lab,mo in (("hiver",(12,1,2)),("ete",(6,7,8))):
        z=a[a.index.month.isin(mo)&(a.index.dayofweek==4)]; g=z.groupby(z.index.strftime("%H:%M")).mean().nlargest(3); print(p,lab,g.round(6).to_dict())
    print("ecart median pb",((f.ask/f.bid-1)*1e4).groupby(f.index.year).median().round(2).to_dict())
