"""Idées pour gagner plus en marché mou ou réduire les pertes. Règles fixées AVANT de voir les résultats (30 déc. 2026).
Référence : les 4 stratégies avec VIXY 10 / 20 %. Marché mou = mois où le S&P 500 fait entre -2 et +2 %.
Critère « plus de gain » : +1 point/an sur CHACUNE des deux moitiés, perte max pas pire de plus d'1 point.
Critère « moins de perte » : perte max réduite d'au moins 2 points, moins d'1 point/an perdu sur CHACUNE des deux moitiés.
"""
import sys; sys.path.insert(0,'/tmp/etudes2')
from vixy_fort import *
yf=k.yf; fort=(al&(S<k.s200)); wn=w0.where(~fort,.2); haut=(S>k.s200); bil=k.bil; emprunt=bil+.025/252
e_=yf.download(["SVXY","DBMF","WTMF","CTA","KMLM","XYLD","JEPI","USMV","SPLV"],start="2010-01-01",auto_adjust=True,progress=False).Close.pct_change().reindex(i)
def tot(f=5e-4,b=None,bp=0.0,plus=None,so_=None):
    """b : base modifiée ; bp : pouvoir d'achat pris par une poche de plus (part du capital, série décidée la veille) ; plus : gain de cette poche."""
    t=wn.shift(1).fillna(0); q=pd.Series(bp,i) if np.isscalar(bp) else bp.reindex(i).fillna(0)
    wz=.95*(1-2*t-q).clip(0,1); ws=.95*(1-2*t.shift(1).fillna(0)-q).clip(0,1); x=(base if b is None else b)+wz*zone+ws*(so if so_ is None else so_)+k.ajout(wn,vix,f)
    return x if plus is None else x+plus.reindex(i).fillna(0)
def poche(sig,part,r,f):                                      # achetée à la clôture du signal, à crédit
    w=(sig.astype(float)*part).reindex(i).fillna(0); q=w.shift(1).fillna(0); return q*(r-emprunt)-w.diff().abs().fillna(0)*f,q
d=k.d; rs=S.diff(); u=rs.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); v=(-rs.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); rsi=100-100/(1+u/v)
repli=k.etat((rsi<10)&haut,S>S.rolling(5).mean()).astype(bool)
per=pd.Series(S.index,S.index).groupby(S.index.to_period('M')); rang=per.cumcount(); reste=per.transform('size')-1-rang; mois_=((reste<=1)|(rang<=1))           # tenu de l'avant-dernier jour au 3e jour du mois
calme=(k.V/k.V3<=.90)&haut; svxy=e_.SVXY.where(e_.index>='2018-02-28',e_.SVXY/2)                                                                                # avant 2018 : ramené au levier -0,5x d'aujourd'hui
A={}
def ajouter(n,g): A[n]=(g(5e-4),g(1e-3))
def P(sig,part,r): return lambda f:(lambda x:tot(f,bp=x[1],plus=x[0]))(poche(sig,part,r,f))
ajouter("+ Vendre la peur : 20 % SVXY, marché calme",P(calme,.2,svxy))
ajouter("+ Base x1,25 si VIX < 15 et S&P en hausse",P((k.V<15)&haut,.25,base))
ajouter("+ Achat des replis S&P (RSI 2 < 10), 50 %",P(repli,.5,k.r('SPY')))
ajouter("+ Fin/début de mois S&P, 50 %",P(mois_,.5,k.r('SPY')))
ajouter("- Achat du soir seulement si S&P en hausse",lambda f:tot(f,so_=so.where(haut.shift(1).reindex(i).fillna(False).astype(bool),0)))
ajouter("- Achat du soir jamais pendant alerte VIX",lambda f:tot(f,so_=so.where(~al.shift(1).reindex(i).fillna(False).astype(bool),0)))
R1,R2=k.regles(5e-4),k.regles(1e-3)
for n in ("Mise reduite quand ca s'agite (vol 20 %)","Levier reduit quand ca s'agite (vol 25 %)","Moyenne 200 j verifiee chaque jour","Sortie des ETF a levier sous la moyenne 50 j"): A["- "+n]=(tot(b=base+R1[n].reindex(i).fillna(0)),tot(1e-3,b=base+R2[n].reindex(i).fillna(0)))
for p in (.25,): ajouter("- 25 % du robot en or",lambda f:tot(f,b=(1-p)*base+p*k.r('GLD'))); ajouter("- 25 % du robot en obligations IEF",lambda f:tot(f,b=(1-p)*base+p*k.r('IEF')))
ajouter("- 80 % de tout, 20 % à l'abri",lambda f:.8*tot(f)+.2*bil)
ajouter("- Levier x1,5 au lieu de x2 (SSO/QLD)",lambda f:tot(f,b=base-.25*.5*(k.TR-bil)))
M=lambda x:(1+x).groupby(x.index.to_period('M')).prod()-1
if __name__=="__main__":
    ref=tot(); print('contrôle ref = rapport précédent',m(ref[D:'2026-12-29'])[0]); deb='2011-10-05'; r=ref[deb:]; mi=r.index[len(r)//2]; sp=M(k.r('SPY')[deb:]); mou=sp[sp.abs()<=.02].index; print('depuis',deb,'coupure',mi.date(),'mois mous',len(mou),'sur',len(sp))
    def l(n,x,x2=None):
        x=x[deb:]; a,b1,b2=m(x),m(x[x.index<mi]),m(x[x.index>=mi]); r0,r1,r2=m(r),m(r[r.index<mi]),m(r[r.index>=mi]); g1,g2=100*(b1[0]-r1[0]),100*(b2[0]-r2[0]); dp=100*(a[2]-r0[2]); Y=lambda z,y:(1+z[str(y)]).prod()-1
        ok="PLUS DE GAIN" if g1>=1 and g2>=1 and dp>=-1 else "MOINS DE PERTE" if dp>=2 and g1>-1 and g2>-1 else ""
        if x2 is not None and ok: x2=x2[deb:]; ok+=f" | frais x2 : {m(x2)[0]-r0[0]:+.1%}/an, perte {m(x2)[2]:.1%}"
        print(f"{n:48s} {a[0]:+6.1%} S {a[1]:.2f} perte {a[2]:6.1%} ({dp:+.1f}) | moitiés {g1:+5.1f} {g2:+5.1f} | mois mous {M(x)[mou].mean():+.2%} (réf {M(r)[mou].mean():+.2%}) | 2015 {Y(x,2015):+.0%} 2016 {Y(x,2016):+.0%} 2018 {Y(x,2018):+.0%} 2019 {Y(x,2019):+.0%} 2020 {Y(x,2020):+.0%} 2022 {Y(x,2022):+.0%} {ok}")
    l("RÉFÉRENCE",ref)
    for n,(x,x2) in A.items(): l(n,x,x2)
    print("\n-- fonds qui suivent les tendances (données courtes), 20 % du robot de base")
    for n in ("WTMF","DBMF","KMLM","CTA"):
        g=e_[n]; a0=g.first_valid_index(); x=tot(b=.8*base+.2*g.fillna(0))[a0:][1:]; z=ref[a0:][1:]; print(f"{n} depuis {a0.date()} : {m(x)[0]:+.1%} S {m(x)[1]:.2f} perte {m(x)[2]:.1%} | sans {m(z)[0]:+.1%} S {m(z)[1]:.2f} perte {m(z)[2]:.1%}")
    print("\n-- seules (sans le reste), part de la poche"); 
    for n,s,p,rr in (("SVXY 20 %",calme,.2,svxy),("Replis 50 %",repli,.5,k.r('SPY')),("Fin de mois 50 %",mois_,.5,k.r('SPY'))): x=poche(s,p,rr,5e-4)[0][deb:]; print(n,f"{m(x)[0]:+.1%} S {m(x)[1]:.2f} perte {m(x)[2]:.1%}",'actif',f"{s.reindex(i)[deb:].mean():.0%}",{int(a):f"{b:+.1%}" for a,b in ((1+x).groupby(x.index.year).prod()-1).items()})
