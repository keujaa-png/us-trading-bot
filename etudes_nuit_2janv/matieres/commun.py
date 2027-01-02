import sys; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
S=pd.read_pickle("/tmp/nuit/agents/matieres/data/signaux.pkl").reindex(I)
RAF=["VLO","DINO","MPC","PSX","PBF","DK","CVI"]
P=prix(["USO","BNO","USL","UNG","UNL","UGA","CPER","DBB","CORN","WEAT","SOYB","CANE","FCG","XLE","XOP","SPY","XLU","XLP","CRAK","GLD","DBA","CL=F","HO=F","RB=F","NG=F"]+RAF)
X=P.pct_change(fill_method=None).where(lambda d:d.abs()<.6)
X=X.where(P.notna()&P.shift(1).notna())
E=X.sub(CASH,axis=0)                                # en plus du cash
RAFF=X[RAF].mean(axis=1)                            # parts égales, chaque titre dès son entrée en bourse
def sans_echeance(t):
    """gain du contrat continu, 3 séances autour du changement d'échéance retirées"""
    r=X[t].copy(); j=pd.Series(range(len(I)),I)
    for m in pd.period_range(I[0],I[-1],freq="M"):
        s=I[(I>=m.start_time)&(I<=m.end_time)]
        if len(s)<15: continue
        if t=="CL=F":
            a=s[s<=m.start_time+pd.Timedelta(days=24)]; e=a[-4] if (a[-1].day==25) else a[-3]
        elif t in("HO=F","RB=F"): e=s[-1]
        elif t=="NG=F": e=s[-3]
        k=j[e]; r.iloc[max(0,k):k+3]=0.              # jour d'expiration, lendemain (le saut), surlendemain
    return r
def sg(s): return np.sign(s).fillna(0)
EN=dict(cout=3e-4,pret=.01); CE=dict(cout=4e-4,pret=.01); PA=dict(cout=4e-4,pret=.01)
GR=["CORN","SOYB","WEAT"]
