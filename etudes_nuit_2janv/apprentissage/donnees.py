"""Données communes de la famille apprentissage. Long passé (avant 1999) par indices, puis ETF."""
import sys; sys.path.insert(0, "/tmp/nuit/kit")
from juge import *
import pickle
D = "/tmp/nuit/agents/apprentissage/"

def fred_brut(s):
    p = D + f"fred_{s}.csv"
    if not os.path.exists(p) or os.path.getsize(p) < 200:
        subprocess.run(["curl", "-sL", "-m", "60", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}", "-o", p])
    return pd.to_numeric(pd.read_csv(p, index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()

def clot(t, debut):
    return brut([t], debut)["Close"][t].dropna()
