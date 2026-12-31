import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from egal2 import *
sys.stdout=_o
MARGE['UPRO']=1.      # lu chez Alpaca le 31 déc. 2026 : 100 % (et non 75 %)
def Bpar(nom,etfs):
    """etfs : indice -> (titre, part). Mêmes filtres, mêmes jours que la version en ligne ; la part non investie va en BIL (ETF x3 plus petit) ou en obligations quand le levier est coupé."""
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3; b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126))
    def f(j,sem,mois,e_):
        ch=False
        if mois:
            x=sc.loc[j]; w={}
            for a in x[bs.OFFENSIVE].dropna().nlargest(3).index: d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+.5/3
            e_['dm']=w; ch=True
        if sem:
            n={a:round(F2_(a,j),2) for a in etfs}
            if n!=e_.get('t'): e_['t']=n; ch=True
        if not ch or 'dm' not in e_ or 't' not in e_: return None
        w=dict(e_['dm'])
        for a,(etf,pt) in etfs.items(): p=e_['t'][a]; w[etf]=w.get(etf,0)+pt*p; d="IEF" if b126.at[j] else "BIL"; w[d]=w.get(d,0)+pt*(1-p)
        r=1-sum(w.values()); w["BIL"]=w.get("BIL",0)+max(0,r)
        return {a:p for a,p in w.items() if p>1e-9}
    return res(base(nom,f),GI(.2))
s_=1/6
V_={'EN LIGNE':bon,'UPRO 17 % + QLD 25 %':Bpar('mx1',{"SPY":("UPRO",s_),"QQQ":("QLD",.25)}),'UPRO 17 % + TQQQ 17 %':Bpar('mx2',{"SPY":("UPRO",s_),"QQQ":("TQQQ",s_)}),'UPRO 33 % à la place des deux':Bpar('mx3',{"SPY":("UPRO",s_),"QQQ":("UPRO",s_)}),'SSO 25 % + TQQQ 17 %':Bpar('mx5',{"SPY":("SSO",.25),"QQQ":("TQQQ",s_)})}
D={}; 
for n,b in V_.items():
    D[n]=JJ(b); y_,d_e=jouer(depuis='2011',b=b,zexpo=ZR,det=True); jz=d_e.zone!=0; print(f"{n:44s} zone obtenue {d_e.ez[jz].mean():.2f}x")
for c in (6e-4,): D['UPRO 17 % + QLD 25 %, frais x2']=JJ(V_['UPRO 17 % + QLD 25 %'],cout=c); D['EN LIGNE, frais x2']=JJ(cout=c)
D['IBKR futures']=JJ(sansm(bon)); med,q95=tirage(list(D.values()))
for (n,x),a,b in zip(D.items(),med,q95):
    q=[m(x[c:d]) for c,d in P]; k=egaliser(x); z=m(echelle(x,k)['2011':]); print(f"{n:44s} {q[0][0]:+.1%} ({100*(q[0][0]-r_[0][0]):+.1f} ; {100*(q[1][0]-r_[1][0]):+.1f} {100*(q[2][0]-r_[2][0]):+.1f}) p {q[0][2]:.1%} S {q[0][1]:.2f} | 5 pires {pires(x['2011':]).mean():.1%} | rejoué {a:.1%} / {b:.1%} | à perte égale {z[0]:+.1%} | 2000-10 p {m(x[:'2010'])[2]:.0%}")
