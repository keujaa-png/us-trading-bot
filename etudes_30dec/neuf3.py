"""Canada : dernières vérifications avant de le proposer (taille 0,5, la même que la version US, pas optimisée)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf2 import *
sys.stdout=_o
d=yf.download(['XIU.TO','XBB.TO','CAD=X'],start='2001-01-01',auto_adjust=True,progress=False)['Close']; d.index=pd.to_datetime(d.index).tz_localize(None); print('ETF depuis',{c:str(d[c].first_valid_index().date()) for c in d}); d=d[d.index.dayofweek<5]
re_=d.reindex(d.index.union(I)).ffill(limit=3).reindex(I).pct_change(fill_method=None); re_=re_.where(re_.abs()<.2); aE,bE=re_['XIU.TO'],re_['XBB.TO']*1.15
def gca(a,b,k=.5,f=1,w=None): w=reeq_l(a,b)*k if w is None else w; return (w*(a.fillna(0)-b.fillna(0))-w.diff().abs().fillna(0)*2*F1*f).where(a.notna()&b.notna(),0).fillna(0),w
g,w=gca(rn['^GSPTSE'],L10['CA']); ge,we=gca(aE,bE); us=reeq(.5)
import numpy.linalg as la
for n,h in (('taux officiels',g),('ETF réels',ge)):
    for a,b in (('2003','2010'),('2011','2018'),('2019','2026'),('2023-04','2026'),('2003','2026')):
        y,x_=h[a:b].to_numpy(),us[a:b].to_numpy(); X=np.c_[np.ones(len(y)),x_]; c=la.lstsq(X,y,rcond=None)[0]; e=y-X@c; se=(e.var()*la.inv(X.T@X)[0,0])**.5; print(f"{n} {a}-{b} gain {y.mean()*25200:+.1f} pt/an t {y.mean()/y.std()*len(y)**.5:+.1f} | une fois retiré ce qui vient des US : {c[0]*25200:+.1f} pt/an t {c[0]/se:+.1f}")
s=w['2011':]; print('taille moyenne %.2f, max %.2f (%s), rotation par an %.0f x'%(s.abs().mean(),s.abs().max(),s.abs().idxmax().date(),s.diff().abs().mean()*252),'| pire jour %.1f %% pire mois %.1f %%'%(100*g['2011':].min(),100*g['2011':].rolling(21).sum().min()))
e=(1+g['2011':]).cumprod(); print('perte max seule %.1f %%'%(100*(e/e.cummax()-1).min())); print('par an',(100*((1+g['2011':]).groupby(g['2011':].index.year).prod()-1)).round(1).to_dict())
z0=Z0['2011':]; z1=add(BB+g,fut)['2011':]; an=lambda z:(100*((1+z).groupby(z.index.year).prod()-1)).round(0).astype(int).to_dict(); print('robot',an(z0)); print('avec ',an(z1)); print('rejouées : pire recul médian / 95e, actuel puis avec')
rng=np.random.default_rng(1)
def rej(zs,n=2000,L=21):
    A=np.stack([z.to_numpy() for z in zs]); T=A.shape[1]; o=[]
    for _ in range(n):
        st=rng.integers(0,T-L,T//L+1); ix=(st[:,None]+np.arange(L)).ravel()[:T]; c=np.cumsum(np.log1p(A[:,ix]),1); o.append((np.maximum.accumulate(c,1)-c).max(1))
    return 100*(1-np.exp(-np.array(o)))
q=rej([z0,z1]); print(np.percentile(q,[50,95],axis=0).round(1).tolist(),'avec Canada pire que sans dans %.0f %% des cas'%(100*(q[:,1]>q[:,0]).mean()))
def ok(n,g,g2_): print(n,juge1(n,g,g2_)[0])
ok('Canada 0.5, taux officiels',g,gca(rn['^GSPTSE'],L10['CA'],f=2,w=w)[0]); ok('Canada 0.5, ETF réels',ge,gca(aE,bE,f=2,w=we)[0]); h=g*.5; bil('gain du Canada : deux fois moins de gain, même risque',g-max(g['2011':].mean(),0)/2)
for a,b in (('2007','2010'),('2020-02-19','2020-04-15')): x,y=[add(BB+k,fut)[a:b] for k in (0*g,g)]; print(a,b,'robot %.1f %% perte %.1f | avec %.1f %% perte %.1f'%(100*((1+x).prod()-1),100*m(x)[2],100*((1+y).prod()-1),100*m(y)[2]))
