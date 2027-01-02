"""Cours et volumes -> data/C.npy, data/V.npy (float32), data/axes.pkl"""
import sys,pickle,os,numpy as np; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
IV,C,T,t2c=pickle.load(open('data/univers.pkl','rb'))
nom=lambda t: f"{CACHE}/{t}_1999.pkl"
T=[t for t in T if os.path.exists(nom(t))]; A=np.full((len(I),len(T)),np.nan,np.float32); V=A.copy()
for k,t in enumerate(T):
    d=pd.read_pickle(nom(t)); d=d[~d.index.duplicated()]
    d=d[(d.Close>0)]
    A[:,k]=d.Close.reindex(d.index.union(I)).ffill(limit=3).reindex(I); V[:,k]=d.Volume.reindex(I).fillna(0)
    # pas de prix après la dernière cote
    A[I>d.index[-1],k]=np.nan
np.save('data/C.npy',A);np.save('data/V.npy',V);pickle.dump((I,T),open('data/axes.pkl','wb'))
R=A[1:]/A[:-1]-1; print(A.shape,I[0],I[-1]); print('sauts >+80%:',(R>.8).sum(),' <-60%:',(R<-.6).sum())
a=np.argwhere((R>1.5)|(R<-.75)); print(len(a)); print([(T[j],str(I[i+1].date()),round(float(R[i,j]),2)) for i,j in a if i>2800][:60])
