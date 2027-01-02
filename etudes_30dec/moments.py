"""x2 à certains moments seulement (2 janv. 2027). Règles écrites AVANT les résultats, toutes connues la veille au soir. Le robot complet IBKR (N) est multiplié par 2 quand la condition est vraie, par 1 sinon.
Juge : à perte max égale, fait-il mieux qu'un levier constant ? (levier constant L tel que sa perte max 2011-26 = celle de la règle). Et sur chaque moitié, et avec la condition décalée au hasard (test de permutation circulaire)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science4 import *
sys.stdout=_o
N=pd.read_pickle('N.pkl')['N']; ca=cash.reindex(N.index).fillna(0); J=N.index; A='2011'
def levier(L): L=pd.Series(L,J) if np.isscalar(L) else L; return L*(N-ca)+ca-(L-1).clip(0)*.005/252-L.diff().abs().fillna(0)*.0004
def dd(x): e=(1+x).cumprod(); return (e/e.cummax()-1).min()
def ca_(x): return (1+x).prod()**(252/len(x))-1
GR=np.round(np.arange(.8,2.61,.02),2); CST={k:levier(float(k)) for k in GR}; DDC={k:dd(v[A:]) for k,v in CST.items()}
def egal(p):   # levier constant de même perte max
    return min(GR,key=lambda k:abs(DDC[k]-p))
px=lambda t:(1+R[t].fillna(0)).cumprod()
def serie(s): return s.reindex(J).ffill()
V=None
V=serie(C['^VIX'])
V3=serie(C['^VIX3M'])
q21=serie(R.QQQ.rolling(21).std()*252**.5); n21=N.rolling(21).std()*252**.5; eN=(1+N).cumprod(); ddn=eN/eN.cummax()-1; sp=serie(px('SPY')); qq=serie(px('QQQ'))
med=lambda s:s.rolling(756,min_periods=252).median()
mo=pd.Series(J.to_period('M'),J); un=pd.Series(1,J); rang=un.groupby(mo.to_numpy()).cumsum(); reste=un[::-1].groupby(mo.to_numpy()[::-1]).cumsum()[::-1]
CO={ # connu le soir t, appliqué à t+1
 'VIX sous 15':V<15,'VIX sous sa médiane 3 ans':V<med(V),'VIX au-dessus de sa médiane':V>med(V),'VIX au-dessus de 25':V>25,'VIX sous le VIX 3 mois':V<V3,'VIX au-dessus du VIX 3 mois':V>V3,'VIX entre 15 et 25':(V>=15)&(V<=25),
 'Nasdaq calme (21 j < médiane)':q21<med(q21),'Nasdaq agité (21 j > médiane)':q21>med(q21),
 'S&P au-dessus de sa moyenne 200 j':sp>sp.rolling(200).mean(),'Nasdaq au-dessus de sa moyenne 50 j':qq>qq.rolling(50).mean(),
 'robot calme (21 j < médiane)':n21<med(n21),'robot au plus haut (perte < 1 %)':ddn>-.01,'robot en perte de plus de 3 %':ddn<-.03,'robot en perte de plus de 5 %':ddn<-.05,
 'robot gagnant sur 21 j':N.rolling(21).sum()>0,'robot perdant sur 21 j':N.rolling(21).sum()<0,'robot gagnant sur 126 j, plus que sa médiane':N.rolling(126).sum()>med(N.rolling(126).sum())}
if __name__=="__main__":
    b=N[A:]; print(f"robot x1 {ca_(b):+.1%} perte {dd(b):.1%} | " + ' | '.join(f"x{k:g} {ca_(CST[k][A:]):+.1%} perte {DDC[k]:.1%}" for k in (1.26,1.5,2.0)))
    rng=np.random.default_rng(1); res=[]
    L0={k:(1+c.astype(float)).shift(1).fillna(1) for k,c in CO.items()}
    L0['jours de fin et début de mois (5+5)']=1+((reste<=5)|(rang<=5)).astype(float)                # calendrier connu d'avance
    L0['taille selon l agitation du robot (vise 30 %, 1 à 2)']=(.30/n21).clip(1,2).shift(1).fillna(1)
    L0['taille selon l agitation du robot (0,5 à 2, moyenne 1,5)']=(1.5*med(n21)/n21).clip(.5,2).shift(1).fillna(1)
    for k,L in L0.items():
        z=levier(L); p=dd(z[A:]); c=egal(p); g=100*(ca_(z[A:])-ca_(CST[c][A:])); h=[100*(ca_(z[a:e])-ca_(CST[c][a:e])) for a,e in (('2011','2018'),('2019','2026'))]
        # hasard : mêmes blocs de x2, placés ailleurs
        La=L[A:].to_numpy(); NA=(N-ca)[A:].to_numpy(); cA=ca[A:].to_numpy(); n=len(La); best=[]
        for _ in range(400):
            l=np.roll(La,rng.integers(60,n-60)); x=l*NA+cA-np.clip(l-1,0,None)*.005/252-np.abs(np.diff(l,prepend=l[0]))*.0004; e=np.cumprod(1+x); p_=(e/np.maximum.accumulate(e)-1).min(); best.append((e[-1]**(252/n)-1)-ca_(CST[egal(p_)][A:]))
        pv=np.mean(np.array(best)*100>=g); res.append(pv); d10=dd(z['2007':'2010']); 
        print(f"{k:58s} x2 {((L[A:]-1).mean()):.0%} du temps | {ca_(z[A:]):+.1%} perte {p:.1%} (2007-10 {d10:.0%}) | constant x{c:g} : {ca_(CST[c][A:]):+.1%} | écart {g:+.1f} pt [{h[0]:+.1f} {h[1]:+.1f}] hasard fait mieux {pv:.0%}",flush=True)
    print(len(res),'règles ; par pur hasard on attend',round(.05*len(res),1),'règle sous 5 %')
