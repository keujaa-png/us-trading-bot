import sys; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
import warnings; warnings.filterwarnings("ignore")
def px(L): return prix(list(L))
def xr(L): return px(L).pct_change(fill_method=None)
M=pd.Series(I.month,I); J=pd.Series(I.day,I); ANNEE=pd.Series(I.year,I)
def demain(s): return s.shift(-1).fillna(0).astype(float)          # calendrier connu d'avance : position voulue pour la séance t+1, décidée à t
def mtd(P):                                                          # gain depuis la dernière clôture du mois précédent
    base=P[FIN.to_numpy()].reindex(P.index).ffill().shift(1)
    return P/base-1
def fige(sig,k):                                                     # position décidée à R-k, tenue de R-(k-1) à R-1
    return sig.where((RESTE==k).to_numpy()).ffill(limit=k-2).fillna(0)   # signal non nul de R-k à R-2, donc investi de R-(k-1) à R-1
def moy(poches): return pd.concat(poches,axis=1).fillna(0).mean(axis=1)

_juger=juger
def juger(nom,idee):                                                 # n'inscrit pas deux fois le même essai si le script est relancé
    import csv
    fait=[l for l in csv.reader(open("/tmp/nuit/journal.csv")) if len(l)>3 and l[1]=="flux" and l[3]==nom]
    if fait and "--refaire" not in sys.argv: print("déjà jugé :",nom,fait[0][4:]); return
    return _juger(nom,idee)
