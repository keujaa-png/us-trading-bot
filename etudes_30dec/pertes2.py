"""Réduire les grosses baisses à leur source : empilement de l'achat du soir sur le levier, et levier coupé trop tard. Règles écrites AVANT les résultats.
RETENUE si : perte max 2011-26 réduite d'au moins 1,5 point, moyenne des 5 pires réduite, perte max 2007-10 pas pire, et moins de 0,5 point/an perdu sur CHACUNE des périodes 2007-10, 2011-18, 2019-26."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from pertes import *
from egal import egaliser,echelle
sys.stdout=_o
tx_={a:pd.Series([F2_(a,j) for j in I],I) for a in ('SPY','QQQ')}; vendredi=pd.Series(ven,I); lev=((tx_['SPY']+tx_['QQQ'])/2).where(vendredi).ffill().fillna(0); beta=.4+.8*lev      # secteurs 0,4x + levier 0 à 0,8x
def J2(b=bon,vixy=vx50,**k): return jouer(depuis='2007',b=b,vixy=vixy,**{'zexpo':ZR,**k})
def se(s): return s.reindex(i).fillna(0)
def Bj(nom,coupe):
    """Base en ligne, plus : chaque jour, `coupe` (0 à 1) = part du levier vendue le jour même du signal (à l'ouverture suivante ici), rachetée quand il s'éteint."""
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3; b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126)); co=coupe.reindex(I).fillna(0).astype(float)
    def f(j,sem,mois,e_):
        ch=False
        if mois:
            x=sc.loc[j]; w={}
            for a in x[bs.OFFENSIVE].dropna().nlargest(3).index: d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+.5/3
            e_['dm']=w; ch=True
        if sem: e_['s']={a:round(F2_(a,j),2) for a in x2}
        if 'dm' not in e_ or 's' not in e_: return None
        n={a:round(v*(1-co.at[j]),2) for a,v in e_['s'].items()}
        if n!=e_.get('t'): e_['t']=n; ch=True
        if not ch: return None
        w=dict(e_['dm'])
        for a,etf in x2.items(): p=n[a]; w[etf]=w.get(etf,0)+.25*p; d="IEF" if b126.at[j] else "BIL"; w[d]=w.get(d,0)+.25*(1-p)
        return {a:p for a,p in w.items() if p>1e-9}
    return res(base(nom,f),GI(.2))
sig=ibs.where(~rl,vr.soir==1).astype(bool); deja=sig&sig.shift(1).fillna(False).astype(bool)
panq=(al&(S<m50)); chute=vu((S<m50)&(S.pct_change(5)<-.04)); tient=lambda x:pd.Series(np.where(vendredi&~x,0,np.where(x,1,np.nan)),I).ffill().fillna(0)
v20=R.SPY.rolling(20).std()*252**.5
D={'(contrôle, sans changement)':dict(b=Bj('j0',pd.Series(0.,I)))}
for c in (.015,.02): D[f'Soir : taille selon agitation, {c:.1%} de risque']=dict(sexpo=se((c/s14).clip(upper=1.)))
D['Soir : pas deux soirs de suite']=dict(sexpo=se((~deja).astype(float)))
for c in (1.5,1.75,2.): D[f'Soir : plafond de {c:g}x au total la nuit']=dict(sexpo=se((c-beta).clip(0,1)))
D['Soir : moitié']=dict(sexpo=.5)
D['Levier coupé le jour même : alerte VIX et S&P sous moyenne 50 j']=dict(b=Bj('j1',panq.astype(float))); D['idem, moitié du levier']=dict(b=Bj('j2',.5*panq.astype(float)))
D['Levier coupé le jour même : -4 % en 5 jours, jusqu\'au vendredi calme']=dict(b=Bj('j3',tient(chute))); D['Levier réduit selon agitation du S&P (20 %)']=dict(b=Bj('j4',(1-(.20/v20).clip(upper=1)).where(vendredi).ffill().fillna(0).round(1)))
D['Levier x0,75 en permanence']=dict(b=Bj('j5',pd.Series(.25,I)))
def lig(n,x):
    PP=(('2011','2026'),('2007','2010'),('2011','2018'),('2019','2026')); a=[m(REF[p:q]) for p,q in PP]; q_=[m(x[p:q]) for p,q in PP]; g=[100*(q_[k][0]-a[k][0]) for k in range(4)]; p5,r5=pires(x['2011':]).mean(),pires(REF['2011':]).mean(); k=egaliser(x,a[0][2]); z=m(echelle(x,k)['2011':])[0]
    ok='<<< RETENUE' if 100*(q_[0][2]-a[0][2])>=1.5 and p5>r5 and q_[1][2]>=a[1][2]-1e-4 and min(g[1:])>-.5 else ''
    print(f"{n:66s} {q_[0][0]:+.1%} ({g[0]:+.1f}) perte {q_[0][2]:.1%} S {q_[0][1]:.2f} | 5 pires {p5:.1%} | périodes {g[1]:+.1f} {g[2]:+.1f} {g[3]:+.1f} | 2007-10 perte {q_[1][2]:.1%} | à perte égale {z:+.1%} {ok}")
if __name__=="__main__":
    print(f"EN LIGNE {f(REF['2011':])}, 5 pires {pires(REF['2011':]).mean():.1%}, 2007-10 perte {m(REF['2007':'2010'])[2]:.1%}")
    for n,k in D.items(): lig(n,J2(**k))
