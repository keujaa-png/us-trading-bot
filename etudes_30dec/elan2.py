import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from elan import *
sys.stdout=_o
b=(I>=A)&(I<=B); d=pd.DataFrame({'SMHx3':R.SMH*3,'SOXL':R.SOXL})[b]; print('SOXL contre 3 x SMH, corr',round(d.corr().iloc[0,1],3),'écart type',round((d.SOXL-d.SMHx3).std(),4),'pire écart',round((d.SOXL-d.SMHx3).abs().max(),3),'| cours SOXL',C.SOXL[A:B].iloc[[0,-1]].round(2).to_dict(),'SMH',C.SMH[A:B].iloc[[0,-1]].round(2).to_dict())
hors=lambda x:x[~((x.index>=A)&(x.index<=B))]
for n in ('1.','2.','7.'):
    k=[z for z in REG if z.startswith(n)][0]; l=REG[k]; x=sum(tenir(e,t)[0]-R.BIL.fillna(0) for e,t in l)+R.BIL.fillna(0); pos=sum(tenir(e,t)[1] for e,t in l); print(k,'| sans avril-juin 2026 :',f"{m(hors(x['2011':]))[0]:+.1%}",{int(a):f"{v:+.0%}" for a,v in Yr(x['2011':]).items()})
    for p in (.05,.1,.15):
        w=jouer(b=((1-p)*bon[0]+p*x.reindex(bon[0].index).fillna(0),bon[1]*(1-p)+p*.75*pos.reindex(bon[1].index).fillna(0)),zexpo=ZR); print(f"   poche {p:.0%} : {f(w)} | sans avril-juin 2026 {m(hors(w))[0]-m(hors(y))[0]:+.1%} | 2011-18 {m(w[:'2018'])[0]-mr[1][0]:+.1%} | AMJ {per(w):+.1%} | 2022 {(1+w['2022']).prod()-1:+.1%} (robot {(1+y['2022']).prod()-1:+.1%})")
for g in (1.15,1.5): print('robot actuel à',g,'x :',f(y*g-(g-1)*(R.BIL.reindex(y.index).fillna(0)+.025/252)))
