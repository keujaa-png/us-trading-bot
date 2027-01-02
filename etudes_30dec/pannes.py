"""Ce que coûtent une exécution moins bonne et des jours ratés."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *; import marge_fut as MF_
sys.stdout=_o
Z=Z0['2012':].fillna(0); d=MF_.df_; zo=d.zone.reindex(Z.index).fillna(0); b=cash.reindex(Z.index).fillna(0); r=m(Z); print('sans panne %+.1f %% perte %.1f'%(100*r[0],100*r[2])); rng=np.random.default_rng(7)
for n in (3,6,12):
    o=[]
    for _ in range(600): k=rng.random(len(Z))<n/252; x=Z.where(~k,b); o.append(m(x)[0]-r[0])
    print(f"{n} séances ratées par an (rien détenu ce jour-là) : {100*np.mean(o):+.1f} pt/an en moyenne, 1 fois sur 20 pire que {100*np.percentile(o,5):+.1f}")
act=(zo!=0).mean(); print('jours où la zone est en position %.0f %%'%(100*act)); q=R.QQQ.reindex(Z.index).fillna(0); print('si une position Nasdaq de 1,8x restait ouverte une nuit et un jour : 1 fois sur 100 pire que %.1f %%, pire cas %.1f %%'%(100*1.8*np.percentile(q,1),100*1.8*q.min()))
