"""Outils communs du dossier bourses. Aucune lecture de gain de stratégie ici."""
import sys,os,glob,zipfile; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
import numpy as np, pandas as pd
B="/tmp/nuit/agents/bourses/"; H=B+"hist/"; S_="/tmp/nuit/agents/seance/hist/"
NY="America/New_York"; LO="Europe/London"; PA="Europe/Paris"; TK="Asia/Tokyo"; HKT="Asia/Hong_Kong"; SY="Australia/Sydney"
ns64=lambda x: np.asarray(pd.DatetimeIndex(x).as_unit("ns").asi8)
def brut_hist(pair):
    L=[]
    for f in sorted(glob.glob(H+pair+"_20*.zip")):
        if os.path.getsize(f)<5000: continue
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
        d=pd.read_csv(z.open(n),sep=";",header=None,names=["t","o","h","l","c","v"]); d.index=pd.to_datetime(d.t,format="%Y%m%d %H%M%S"); L.append(d.c.astype("float64"))
    d=pd.concat(L).sort_index(); return d[~d.index.duplicated()]
def en_utc(d,regle=None):
    """heure du fichier -> UTC. regle(annee) in ('NY','LO5','EST')"""
    regle=regle or (lambda y: "NY" if y<=2018 else "LO5"); L=[]
    for y,x in d.groupby(d.index.year):
        r=regle(y)
        if r=="NY": i=x.index.tz_localize(NY,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
        elif r=="EST": i=(x.index+pd.Timedelta(hours=5)).tz_localize("UTC")
        else: i=(x.index+pd.Timedelta(hours=5)).tz_localize(LO,ambiguous="NaT",nonexistent="NaT").tz_convert("UTC")
        L.append(x.set_axis(i))
    d=pd.concat(L); d=d[d.index.notna()]; d=d[~d.index.duplicated()].sort_index(); return d
def serie(pair,force=False):
    f=H+pair+".pkl"
    if os.path.exists(f) and not force: return pd.read_pickle(f)
    d=en_utc(brut_hist(pair)); d.to_pickle(f); return d
