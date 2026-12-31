"""La liquidité nette (bilan de la Fed - compte du Trésor - reverse repo) est la seule piste macro qui gagne sur les deux moitiés sans plus de perte. Solide ou hasard ?
Fixé avant : 1) toutes les fenêtres voisines (1 à 6 mois) doivent gagner sur les deux moitiés ; 2) encore vrai avec une semaine de retard en plus ; 3) faire mieux que 95 % de signaux placebo (la même série décalée au hasard dans le temps)."""
import sys,io as _io,time
_o=sys.stdout; sys.stdout=_io.StringIO()
import macro as M_; from macro import *
sys.stdout=_o
from multiprocessing import Pool
P3=(('2011','2026'),('2011','2018'),('2019','2026')); r3=[m(ref[a:b]) for a,b in P3]
def un(a):
    nom,sig,coupe=a; x=JJ(res(B(nom,coupe,[sig]),GI(.2))); q=[m(x[a:b]) for a,b in P3]; return nom,[100*(q[k][0]-r3[k][0]) for k in range(3)],100*q[0][2],q[0][1]
bon_=lambda w,ret=0:oui((liq>=liq.shift(w)).shift(ret).fillna(True).astype(bool),liq.shift(w+ret))
T=[(f'{w} séances',bon_(w),.5) for w in (21,42,63,84,105,126)]+[('63 séances, 1 semaine de retard en plus',bon_(63,5),.5),('63 séances, coupe 25 %',bon_(63),.25),('63 séances, coupe tout',bon_(63),1.)]
T+=[('bilan seul '+str(w),oui(bilan>=bilan.shift(w),bilan.shift(w)),.5) for w in (42,126)]
s0=bon_(63); deb=I.get_loc(I[I>='2011-01-03'][0]); z=s0.to_numpy()[deb:]; rng=np.random.default_rng(3); L_=len(z); dec=rng.integers(126,L_-126,int(sys.argv[1]) if len(sys.argv)>1 else 60); pl=[]
for k,d_ in enumerate(dec): a_=s0.to_numpy().copy(); a_[deb:]=np.roll(z,int(d_)); pl.append((f'placebo{k}',pd.Series(a_,I),.5))
if __name__=="__main__":
    t0=time.time(); print('liquidité en baisse :',f"{(~s0['2011':]).mean():.0%} du temps",'par an',{int(k):f"{v:.0%}" for k,v in (~s0['2011':]).groupby(s0['2011':].index.year).mean().items()})
    with Pool() as p: Z=p.map(un,T+pl,chunksize=1)
    for n,g,pp,s in Z[:len(T)]: print(f"{n:42s} {g[0]:+.1f} pt/an | {g[1]:+.1f} {g[2]:+.1f} | perte {pp:.1f} S {s:.2f}")
    g=np.array([x[1][0] for x in Z[len(T):]]); s=np.array([x[3] for x in Z[len(T):]]); v=[x for x in Z if x[0]=='63 séances'][0]; print(f"placebo ({len(g)}) : gain moyen {g.mean():+.1f} [{np.quantile(g,.05):+.1f} ; {np.quantile(g,.95):+.1f}] | font au moins aussi bien : {(g>=v[1][0]).mean():.0%} (gain), {(s>=v[3]).mean():.0%} (Sharpe) | {time.time()-t0:.0f} s")
