import pandas as pd,numpy as np,zipfile,glob,sys
D="/tmp/nuit/agents/seance/hist/"
def hist(pair):
    L=[]
    for f in sorted(glob.glob(D+pair+"_20*.zip")):
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        d=pd.read_csv(z.open(n),sep=";",header=None,names=["t","o","h","l","c","v"]); d.index=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); L.append(d[["o","h","l","c"]].astype("float32"))
    d=pd.concat(L).sort_index(); d=d[~d.index.duplicated()]
    d.index=d.index.tz_localize("Etc/GMT+5").tz_convert("America/New_York").tz_localize(None)
    return d[~d.index.duplicated()]
if __name__=="__main__":
    for p in sys.argv[1:]:
        d=hist(p); d.to_pickle(D+p+".pkl"); print(p,len(d),d.index[0],d.index[-1])
        n=d.groupby([d.index.year,d.index.hour]).size().unstack(0); print(n.to_string())
