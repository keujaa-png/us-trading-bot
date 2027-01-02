import sys,pickle,os,numpy as np; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
B='/tmp/nuit/agents/entreprises/data/'
_I,T=pickle.load(open(B+'axes.pkl','rb')); assert len(_I)==len(I)
A=np.load(B+'C.npy'); V=np.load(B+'V.npy'); N=len(I); K=len(T); col={t:k for k,t in enumerate(T)}
R=np.full_like(A,np.nan); R[1:]=A[1:]/A[:-1]-1
MAUV=(R>3)|(R<-.9); R[MAUV]=np.nan                                            # erreurs de cours probables (comptées dans matrices.py)
IV,C,TT,t2c=pickle.load(open(B+'univers.pkl','rb'))
SOC=pd.read_pickle(B+'societes.pkl')
_dv=np.nan_to_num(A*V)
# volume médian 63 séances, calculé une fois
if not os.path.exists(B+'DV.npy') or np.load(B+'DV.npy',mmap_mode='r').shape!=A.shape:
    np.save(B+'DV.npy',pd.DataFrame(_dv).rolling(63,min_periods=40).median().to_numpy(np.float32))
DV=np.load(B+'DV.npy')
# une colonne par société : la classe la plus échangée
c2k={}
for r in SOC.itertuples():
    ks=[col[t] for t in r.t.split('|') if t in col]
    if ks: c2k[r.cik]=max(ks,key=lambda k:np.nanmedian(_dv[-500:,k]) if len(ks)>1 else 0)
k2c={k:c for c,k in c2k.items()}
U1=np.zeros(A.shape,bool); _tot=np.zeros(N)
for r in IV.itertuples():
    a,b=I.searchsorted(r.debut),I.searchsorted(r.fin); _tot[a:b]+=1
    if r.t in col: U1[a:b,col[r.t]]=True
U1&=~np.isnan(A)&(DV>1e7); PART1=U1.sum(1)/_tot                                # filtre de volume : écarte les sigles repris par une autre société
U2=(DV>1e7)&~np.isnan(A)
_u=np.zeros(K,bool); _u[list(k2c)]=True; U2&=_u                                 # une classe par société, CIK connu
FINs=np.flatnonzero(FIN.to_numpy()); MOIS=np.array(I.year*12+I.month)
def panier_eq(U):
    X=np.where(U[:-1],R[1:],np.nan); return np.append(0,np.nan_to_num(np.nanmean(X,axis=1)))
import warnings; warnings.filterwarnings('ignore')
B1,B2=panier_eq(U1),panier_eq(U2)
def pf(S,Sn=None,base=None,c=5e-4,pret=.005,f=1,mini=10,pretn=None):
    """Gain quotidien (jambe 1) : S acheté, Sn vendu, solde couvert par le panier `base`. S[t] connu à la clôture t, gagne en t+1."""
    W=np.zeros(A.shape,np.float32)
    n=np.maximum(S.sum(1),mini); W+=S/n[:,None]
    if Sn is not None: m=np.maximum(Sn.sum(1),mini); W-=Sn/m[:,None]
    net=W.sum(1); g=np.zeros(N); g[1:]=(W[:-1]*np.nan_to_num(R[1:])).sum(1)-net[:-1]*base[1:]
    tour=np.append(0,np.abs(np.diff(W,axis=0)).sum(1)); court=np.append(0,np.where(W<0,-W,0).sum(1)[:-1]); couv=np.append(0,np.abs(net)[:-1])
    g-=f*(tour*c+couv*pret/252+court*(pretn if pretn is not None else pret)/252)
    return pd.Series(g,I),W
def echelle(g,cible=.05,maxi=2.):
    v=g.where(g.ne(0).cumsum()>0).rolling(252,min_periods=120).std()*252**.5
    return (g*mensuel((cible/v.replace(0,np.nan)).clip(upper=maxi)).shift(1)).fillna(0)
def essai(nom,fab):
    """fab(f) -> gain brut de la jambe ; juge à l'échelle et imprime la statistique brute"""
    r=juger('[entreprises] '+nom,lambda f:echelle(fab(f)))
    g=fab(1)
    for a,b in (('2005','2010'),('2011','2018'),('2019','2026')):
        x=g[a:b]; print(f"      brut {a}-{b[2:]}: {252*x.mean()*100:+.2f} %/an, agitation {x.std()*252**.5*100:.1f} %, t {x.mean()/x.std()*len(x)**.5 if x.std()>0 else float('nan'):+.2f}",end=' |')
    print(flush=True); return r
def sess(d): return I.searchsorted(pd.to_datetime(d))
