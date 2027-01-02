import subprocess,os,sys,gzip,io,time
import pandas as pd
D="/tmp/nuit/agents/seance/hist/"
for s in sys.argv[1].split(","):
    if os.path.exists(D+s+".pkl"): continue
    L=[];miss=[]
    for y in range(2012,2027):
        for w in range(1,54):
            r=subprocess.run(["curl","-sL","-m","40",f"https://candledata.fxcorporate.com/m1/{s}/{y}/{w}.csv.gz"],capture_output=True).stdout
            try: d=pd.read_csv(io.BytesIO(gzip.decompress(r)))
            except Exception: miss.append((y,w)); continue
            d.index=pd.to_datetime(d.DateTime,format="%m/%d/%Y %H:%M:%S.%f")
            o=pd.DataFrame({"bid":d.BidClose,"ask":d.AskClose,"hi":(d.BidHigh+d.AskHigh)/2,"lo":(d.BidLow+d.AskLow)/2}).astype("float32"); L.append(o)
    d=pd.concat(L).sort_index(); d=d[~d.index.duplicated(keep="last")]; d.to_pickle(D+s+".pkl"); print(s,len(d),d.index[0],d.index[-1],"manque",miss,flush=True)
