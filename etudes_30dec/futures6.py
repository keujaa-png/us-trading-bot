"""Fin de mois du Trésor sur Alpaca : TMF (3x hausse) les 5 dernières séances, TMV (3x baisse) les 5 premières, pas de vente à découvert. Marge 75 %. Frais 0,05 % par ordre."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures5 import *
import yfinance as yf
sys.stdout=_o
if __name__=="__main__":
    d=yf.download(['TMF','TMV','UBT','TBT'],start='2007-01-01',auto_adjust=True,progress=False)['Close'].reindex(I).pct_change(fill_method=None); print(d.apply(lambda s:s.first_valid_index()).to_dict())
    for t,lev in (('TMF',3),('UBT',2)): q=pd.concat([d[t],R.TLT],axis=1).dropna(); print(t,'pente contre TLT %.2f'%(q.cov().iloc[0,1]/q.iloc[:,1].var()))
    w=jours(I,5,5).shift(-1).fillna(0); tl=R.TLT
    def vers(up,dn,lev,mg,taille=.5,b=5,f=5e-4):
        h=d[up].fillna(lev*tl-(lev-1)*cash-.01/252); k=d[dn].fillna(-lev*tl+(lev+1)*cash-.01/252) if dn else None
        wl=(jours(I,5,b).shift(-1).fillna(0)>0)*taille/lev; ws=(jours(I,5,b).shift(-1).fillna(0)<0)*taille/lev if dn else wl*0
        g=wl.shift(1).fillna(0)*(h-cash)-wl.diff().abs().fillna(0)*f+((ws.shift(1).fillna(0)*(k-cash)-ws.diff().abs().fillna(0)*f) if dn else 0); return g.fillna(0),(wl+ws)*mg
    for nm,a in (('TMF/TMV, équivalent 50 %',('TMF','TMV',3,.75)),('TMF/TMV, équivalent 75 %',('TMF','TMV',3,.75,.75)),('TMF/TMV, équivalent 30 %',('TMF','TMV',3,.75,.3)),('TMF seulement',('TMF',None,3,.75)),('UBT/TBT, équivalent 50 %',('UBT','TBT',2,1.)),('TMF/TMV 50 %, frais 0,10 %',('TMF','TMV',3,.75,.5,5,1e-3))):
        g,mg=vers(*a); x=J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1]+mg.reindex(bon[1].index).fillna(0))); q=[m(x[p:k]) for p,k in (('2011','2026'),('2011','2018'),('2019','2026'))]
        print(f"{nm:34s} seule S {sh(g['2011':]):+.2f} | robot {q[0][0]:+.1%} ({' '.join('%+.1f'%(100*(q[k][0]-A0[k][0])) for k in range(3))}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} | 2007-10 {m(x['2007':'2010'])[0]:+.1%} {m(x['2007':'2010'])[2]:.1%}",flush=True)
    # si la marge manque, le robot réduit quoi ? comparaison sans marge
    g,mg=vers('TMF','TMV',3,.75); x=J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1])); print('même chose sans contrainte de marge %.1f %%'%(100*m(x['2011':])[0]))
    # remplacer les 10 % IEF fixes par la poche fin de mois
    ie=(bon[0]-.10*(R.IEF-cash).reindex(bon[0].index).fillna(0),bon[1]-.05); x=J2(b=(ie[0]+g.reindex(ie[0].index).fillna(0),ie[1]+mg.reindex(ie[1].index).fillna(0))); q=[m(x[p:k]) for p,k in (('2011','2026'),('2011','2018'),('2019','2026'))]; print(f"TMF/TMV 50 % à la place des 10 % IEF : {q[0][0]:+.1%} ({' '.join('%+.1f'%(100*(q[k][0]-A0[k][0])) for k in range(3))}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} | 2007-10 {m(x['2007':'2010'])[0]:+.1%} {m(x['2007':'2010'])[2]:.1%}")
