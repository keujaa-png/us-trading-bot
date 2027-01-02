import sys,pickle,time,os,glob,io,contextlib; sys.path.insert(0,"/tmp/nuit/kit")
import pandas as pd
from juge import *
IV,C,T,t2c=pickle.load(open('data/univers.pkl','rb'))
nom=lambda t: f"{CACHE}/{t.replace('/', '_').replace('^', 'i_').replace('=', '-')}_1999.pkl"
vus=set(open('data/vus.txt').read().split()) if os.path.exists('data/vus.txt') else set()
S5=set(IV.t); T=sorted(T,key=lambda t:(t not in S5,t))
T=['SPY','MDY','IJR','IWM','RSP','CSD','XLB','XLC','XLE','XLF','XLI','XLK','XLP','XLRE','XLU','XLV','XLY','KRE','IWC']+T
T=[t for t in T if t not in vus and not os.path.exists(nom(t))]
print(len(T),'à télécharger',flush=True); t0=time.time()
for i in range(0,len(T),40):
    lot=T[i:i+40]
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try: brut(lot)
        except ValueError: pass
    ok=sum(os.path.exists(nom(t)) for t in lot)
    print(i,ok,round(time.time()-t0),flush=True)
    if ok or i>0: open('data/vus.txt','a').write('\n'.join(lot)+'\n')
    time.sleep(2)
