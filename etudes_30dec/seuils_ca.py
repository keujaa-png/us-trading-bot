import sys,io as _io,json
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *; import marge_fut as MF_
sys.stdout=_o
rng=np.random.default_rng(4)
def rejeu(v,n,N=4000,L=21):
    k=n//L+1; j=(rng.integers(0,len(v)-L,(N,k))[:,:,None]+np.arange(L)).reshape(N,-1)[:,:n]; x=np.cumsum(v[j],1); return x[:,-1],(x-np.maximum(np.maximum.accumulate(x,1),0)).min(1)
for n,g in {'fonds US seul':reeq(.5),'fonds US + Canada':reeq(.5)+CA_['g'],'robot':Z0}.items():
    s=g['2011':]; v=s.to_numpy(); h=v-(v!=0)*v[v!=0].mean()/2; x=rejeu(v,252); y=rejeu(h,756); print(n,{'an':round(float(np.percentile(x[0],5)),3),'perte':round(-float(np.percentile(x[1],5)),3),'coupe':round(-float(np.percentile(y[1],5)),3)},'gain %.1f pts/an'%(s.mean()*25200))
an=lambda z:(100*((1+z).groupby(z.index.year).prod()-1)).round(0).astype(int).to_dict(); print('robot + Canada',[round(float(q),4) for q in m(Z0['2011':])],an(Z0['2011':]))
w=CA_['W1']['2011':]; print('pas plus d un contrat SXM (72 k$) sur 1 M$ : %.0f %% des jours à zéro'%(100*((w*1e6/72250).round()==0).mean()),'max',int((w*1e6/72250).round().abs().max()))
