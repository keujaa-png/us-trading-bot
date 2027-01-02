"""Suite : panier étranger de fin de mois en futures (Canada 10 ans CGB, Allemagne Buxl/Bund, Royaume-Uni Gilt, Australie 10 ans XT), rééquilibrage, adjudications, ETF remplacés par des futures. Combinaisons à perte max égale. Décote : gains des nouvelles poches divisés par deux."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science import *
sys.stdout=_o
EU=pd.read_pickle('/tmp/fut/euro.pkl')
def etr(t,taille,a=5,b=5,f=1):      # calendrier local, rendement local moins le taux moyen de la poche (achat et vente se compensent), ramené au calendrier US
    x=EU[t].dropna(); r=x.pct_change(); r=r.where(r.abs()<.08,0).fillna(0); q=jours(x.index,a,b)*taille; g=q*r-q.diff().abs().fillna(0)*F1*f; g=g.groupby(I[np.minimum(I.searchsorted(g.index),len(I)-1)]).sum(); return g.reindex(I).fillna(0)
PAN={'XGB.TO':('Canada 10 ans',.6),'EXX6.DE':('Allemagne long',.35),'GLTL.L':('Royaume-Uni long',.3),'GOVT.AX':('Australie',.6)}
def panier(k=1.,f=1): return sum(etr(t,w*k,f=f) for t,(_,w) in PAN.items())/1.
rng=np.random.default_rng(11)
def rej(x,N=1500,L_=21):
    v=x['2011':].to_numpy(); n=len(v); k=n//L_+1; o=[]
    for _ in range(N): j=(rng.integers(0,n,k)[:,None]+np.arange(L_)).ravel()[:n]%n; e=np.cumprod(1+v[j]); o.append((e/np.maximum.accumulate(e)-1).min())
    return np.percentile(o,[50,5])
def moitie(g): a=g[g!=0]; return g-(g!=0)*a.mean()/2      # même agitation, gain moyen divisé par deux
def etfs():      # gain à remplacer SSO et QLD par des futures : frais et financement des ETF
    out={}
    for t,u_,l_ in (('SSO','SPY',2),('QLD','QQQ',2)): e=(l_*(R[u_]-cash)+cash-R[t]).dropna(); e=e[e.abs()<.03]; out[t]=e['2011':].mean()*252
    return out
if __name__=="__main__":
    print('surcoût des ETF x2 par an',{k:f'{v:.2%}' for k,v in etfs().items()})
    J=pd.DataFrame({PAN[t][0]:etr(t,PAN[t][1]) for t in PAN}|{'US':fm('TLT',.3)})['2012-07':]; print('corrélations\n',J.corr().round(2).to_string()); print({c:f"S {sh(J[c]):+.2f} vol {J[c].std()*252**.5:.1%}" for c in J})
    for t,(n,w) in PAN.items(): l2(f'fin de mois {n}, {w:.0%}',etr(t,w),etr(t,w,f=3))
    l2('panier des quatre, tailles pleines',panier(),panier(f=3)); l2('panier des quatre, demi',panier(.5),panier(.5,3)); l2('panier sans Canada',panier(.5)-etr('XGB.TO',.3))
    for d_ in (-8,-4,-1,0,1,4,8):
        g=0
        for t,(_,w) in PAN.items():
            x=EU[t].dropna(); r=x.pct_change(); r=r.where(r.abs()<.08,0).fillna(0); q=jours(x.index,5,5,d_); h=q*r; g=g+h.groupby(I[np.minimum(I.searchsorted(h.index),len(I)-1)]).sum().reindex(I).fillna(0)*w
        print(f'   placebo décalage {d_:+d} j : S {sh(g["2012-07":]):+.2f}',end='')
    print()
    au=adj('TLT',.5,5,5); R5,P5=reeq(.5),panier(.5); V={}
    print('-- combinaisons'); z=g2*0
    for n,g in (('référence IBKR',z),('+ rééquilibrage 0,25',reeq(.25)),('+ rééquilibrage 0,5',R5),('+ panier étranger 0,5',P5),('+ rééq 0,25 + panier 0,5',reeq(.25)+P5),('+ rééq 0,5 + panier 0,5',R5+P5),('+ rééq 0,5 + panier 0,5 + adjud 20 %',R5+P5+au*.4),('+ rééq 0,5 + panier 1',R5+panier()),('+ rééq 0,75 + panier 1',R5*1.5+panier()),('+ rééq 1 + panier 1',R5*2+panier())):
        x=V[n]=add(base_ib+g,fut); h=rej(x); y=add(moitie(g2)+moitie(f30)+moitie(g),fut) if n!='référence IBKR' else add(moitie(g2)+moitie(f30),fut)
        print(f"{n:40s} {m(x['2011':])[0]:+.1%} perte {m(x['2011':])[2]:.1%} S {m(x['2011':])[1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} | moitiés {m(x['2011':'2018'])[0]:+.1%} {m(x['2019':])[0]:+.1%} | 2023-04 à 2026 {m(x['2023-04':])[0]:+.1%} | 2007-10 {m(x['2007':'2010'])[0]:+.1%} {m(x['2007':'2010'])[2]:.1%} | rejouées {h[0]:.1%} {h[1]:.1%} | poches en futures à moitié gain {m(y['2011':])[0]:+.1%} {m(y['2011':])[2]:.1%}",flush=True)
    pd.to_pickle({k:v for k,v in V.items()},'/tmp/etudes2/V2.pkl')
