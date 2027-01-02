import subprocess,gzip,io,time,pandas as pd
D="/tmp/nuit/agents/monnaies/data/"; L=[];miss=[]
for y in range(2012,2027):
    for w in range(1,54):
        r=subprocess.run(["curl","-sL","-m","40",f"https://candledata.fxcorporate.com/m1/USDCHF/{y}/{w}.csv.gz"],capture_output=True).stdout
        try: d=pd.read_csv(io.BytesIO(gzip.decompress(r)))
        except Exception: miss.append((y,w)); continue
        d.index=pd.to_datetime(d.DateTime,format="%m/%d/%Y %H:%M:%S.%f"); L.append(pd.DataFrame({"bid":d.BidClose,"ask":d.AskClose}).astype("float32")); time.sleep(.15)
d=pd.concat(L).sort_index(); d=d[~d.index.duplicated(keep="last")]; d.to_pickle(D+"USDCHF_fxcm.pkl"); print(len(d),d.index[0],d.index[-1],"manque",miss,flush=True)
