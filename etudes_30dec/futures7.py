"""Choix final pour Alpaca : TMF seulement (achat les 5 dernières séances). Voisins, décalage d'un jour, frais, taille, histoires rejouées, concentration."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures6 import *
sys.stdout=_o
rng=np.random.default_rng(7)
def rej(x,N=2000,L_=21):
    v=x['2011':].to_numpy(); n=len(v); k=n//L_+1; o=[]
    for _ in range(N): j=(rng.integers(0,n,k)[:,None]+np.arange(L_)).ravel()[:n]%n; e=np.cumprod(1+v[j]); o.append((e/np.maximum.accumulate(e)-1).min())
    return np.percentile(o,[50,5])
if __name__=="__main__":
    d=yf.download(['TMF','TMV'],start='2007-01-01',auto_adjust=True,progress=False)['Close'].reindex(I).pct_change(fill_method=None); tl=R.TLT; H_=d.TMF.fillna(3*tl-2*cash-.01/252); K_=d.TMV.fillna(-3*tl+4*cash-.01/252)
    def p(a,b,taille,f=5e-4,dec=0):
        j=jours(I,a,b,dec).shift(-1).fillna(0); wl,ws=(j>0)*taille/3,(j<0)*taille/3; return (wl.shift(1).fillna(0)*(H_-cash)-wl.astype(float).diff().abs().fillna(0)*f+ws.shift(1).fillna(0)*(K_-cash)-ws.astype(float).diff().abs().fillna(0)*f).fillna(0),(wl+ws)*.75
    def go(nm,g,mg,b=bon,rj=False):
        x=J2(b=(b[0]+g.reindex(b[0].index).fillna(0),b[1]+mg.reindex(b[1].index).fillna(0))); q=[m(x[i:k]) for i,k in (('2011','2026'),('2011','2018'),('2019','2026'))]; z=x['2011':]; h=rej(x) if rj else None
        print(f"{nm:46s} {q[0][0]:+.1%} ({' '.join('%+.1f'%(100*(q[k][0]-A0[k][0])) for k in range(3))}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(z).mean():.1%} | 2007-10 {m(x['2007':'2010'])[0]:+.1%} {m(x['2007':'2010'])[2]:.1%}"+(f" | rejouées {h[0]:.1%} {h[1]:.1%}" if rj else ''),flush=True); return x
    z0=p(5,0,0); r0=go('référence',*z0,rj=True); x=go('TMF 5 dernières, éq. 50 %',*p(5,0,.5),rj=True); go('TMF+TMV, éq. 50 %',*p(5,5,.5),rj=True); go('TMF éq. 75 %',*p(5,0,.75),rj=True); go('TMF éq. 30 %',*p(5,0,.3))
    for a in (3,4,6,7): go(f'TMF {a} dernières',*p(a,0,.5))
    go('entrée et sortie un jour plus tard',*p(5,0,.5,5e-4,1)); go('un jour plus tôt',*p(5,0,.5,5e-4,-1)); go('frais 0,10 %',*p(5,0,.5,1e-3)); go('frais 0,20 %',*p(5,0,.5,2e-3))
    an=lambda s:(1+s['2011':]).groupby(s['2011':].index.year).prod()-1; print('écart par an',{int(k):round(100*v,1) for k,v in (an(x)-an(r0)).items()})
    g=p(5,0,.5)[0]['2011':]; mm=g.resample('ME').sum(); print('mois gagnants %.0f %%, meilleur %.1f %%, pire %.1f %%, t=%.1f'%(100*(mm>0).mean(),100*mm.max(),100*mm.min(),g.mean()/g.std()*len(g)**.5)); print('dernière année',{str(k.date()):round(100*v,2) for k,v in mm.tail(12).items()}); print('100 k$ sur 2011-26 : %.2f M$ contre %.2f M$'%((1+x['2011':]).prod()/10,(1+r0['2011':]).prod()/10))
    print('dernières séances janvier 2027',[str(t.date()) for t in pd.bdate_range('2027-01-04','2027-01-29')[-6:]])
