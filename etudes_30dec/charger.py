import yfinance as yf,pandas as pd,warnings; warnings.filterwarnings('ignore')
T=["ZT=F","ZF=F","ZN=F","ZB=F","UB=F","GC=F","SI=F","HG=F","PL=F","PA=F","CL=F","BZ=F","NG=F","HO=F","RB=F","ZC=F","ZS=F","ZW=F","KC=F","SB=F","CT=F","CC=F","LE=F","HE=F","GF=F","6E=F","6J=F","6B=F","6A=F","6C=F","6S=F","6N=F","ES=F","NQ=F","RTY=F","YM=F","NKD=F","DX-Y.NYB"]
E_=["UNG","USO","DBA","DBB","DBE","DBP","GLD","SLV","CPER","UUP","FXE","FXY","FXB","FXA","FXC","FXF","TLT","IEF","IEI","SHY","TIP","LQD","HYG","BNDX","EMB","UGA","CORN","WEAT","SOYB","BOIL","KOLD","USL","UNL","BWX","IGOV","DBV","CEW","BIL","GDX","VNQ","SPY","QQQ","IWM","VIXM","VXZ","VIXY"]
for n,t in (("fut",T),("etf",E_)):
    d=yf.download(t,start="2000-01-01",auto_adjust=True,progress=False); d.to_pickle(f"/tmp/fut/{n}.pkl"); c=d["Close"]; print(n,c.shape); print({k:(str(c[k].first_valid_index())[:10],int(c[k].notna().sum())) for k in c})
