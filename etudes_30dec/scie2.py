"""Suite : « fin de panique » gagne en 2011, 2015 et 2016 mais creuse la perte max (17,1 %). Version sans exposition de plus : la poche ne fait que remplacer le levier que les filtres ont coupé.
Fixé avant : mêmes critères que scie.py ; en plus, toutes les durées voisines (10 à 40 jours) doivent garder le même signe, et le signal doit battre 95 % de signaux placebo (dates décalées au hasard)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from scie import *
sys.stdout=_o
ex=pd.Series(0.,I)          # part du levier réellement détenue (0 à 1), mise à jour en fin de semaine comme le robot
tx_={a:pd.Series([F2_(a,j) for j in I],I) for a in ('SPY','QQQ')}; ven_=pd.Series(ven,I); part=((tx_['SPY']+tx_['QQQ'])/2).where(ven_).ffill().fillna(0); manque=1-part
def panique(n,taille=.8,plein=False,fin=fin_al,titre='SPY',f=5e-4):
    on=duree_(fin,n)*(~al).astype(float); w=on*(taille if plein else taille*manque); return poche(w,r(titre),f)
vx50=VX.where(S<m50,0)
def V2(p,p2,vixy=VX): return tuple(JJ((bon[0]+x[0].reindex(bon[0].index).fillna(0),bon[1]+.5*x[1].reindex(bon[1].index).fillna(0)),vixy=vixy) for x in (p,p2))
D2={}
D2['Fin de panique 50 %, en plus du reste (déjà vu)']=V2(*[panique(20,.5,True,f=f) for f in (5e-4,1e-3)]); D2['idem à 25 %']=V2(*[panique(20,.25,True,f=f) for f in (5e-4,1e-3)])
for n in (10,15,20,30,40): D2[f'Fin de panique, remplace le levier coupé, {n} jours']=V2(*[panique(n,f=f) for f in (5e-4,1e-3)])
D2['idem 20 jours + VIXY seulement sous la moyenne 50 j']=V2(*[panique(20,f=f) for f in (5e-4,1e-3)],vixy=vx50); D2['25 % en plus + VIXY seulement sous la moyenne 50 j']=V2(*[panique(20,.25,True,f=f) for f in (5e-4,1e-3)],vixy=vx50)
for k in (30,75,100): D2[f'VIXY seulement sous la moyenne {k} j']=(JJ(vixy=VX.where(S<ma(S,k),0)),)*2
D2['VIXY seulement sous la moyenne 50 j']=(JJ(vixy=vx50),)*2
def lig(n,x,x2_):
    q=[m(x[a:b]) for a,b in P]; d_=100*(Yr(x['2011':])-yr); a=d_[list(A_)].mean(); b=d_.drop(list(A_)).mean(); g=[100*(q[k][0]-r_[k][0]) for k in range(3)]; dp=100*(q[0][2]-r_[0][2]); g2=100*(m(x2_['2011':])[0]-r_[0][0]); av=100*(m(x['2007':'2010'])[0]-m(ref['2007':'2010'])[0])
    ok='<<< RETENUE' if a>=2 and b>=0 and g[1]>=0 and g[2]>=0 and dp>=-.5 and g2>0 else ''
    print(f"{n:60s} dents de scie {a:+.1f} ({d_[2011]:+.0f} {d_[2015]:+.0f} {d_[2016]:+.0f}) autres {b:+.1f} | {q[0][0]:+.1%} ({g[0]:+.1f} ; {g[1]:+.1f} {g[2]:+.1f}) perte {q[0][2]:.1%} S {q[0][1]:.2f} | frais x2 {g2:+.1f} | 2007-10 {av:+.1f} {ok}")
if __name__=="__main__":
    print('fins de panique depuis 2011 :',int(fin_al['2011':].sum()),'| jours avec la poche',f"{(duree_(fin_al,20)['2011':]*(~al['2011':])).mean():.0%}",'| levier manquant ces jours-là',f"{manque['2011':][(duree_(fin_al,20)>0)&~al].mean():.0%}")
    for n,(x,x2_) in D2.items(): lig(n,x,x2_)
    x=D2['Fin de panique 50 %, en plus du reste (déjà vu)'][0]['2011':]; e_=(1+x).cumprod(); dd=e_/e_.cummax()-1; b_=dd.idxmin(); print('pire baisse de la version à 50 % :',e_[:b_].idxmax().date(),b_.date(),f"{dd.min():.1%}")
    rng=np.random.default_rng(2); z=fin_al['2011':].to_numpy(); out={}
    for nom,kw in (('50 % en plus',dict(taille=.5,plein=True)),('remplace le levier',dict())):
        g=[]
        for _ in range(200): s=fin_al.copy(); s['2011':]=np.roll(z,int(rng.integers(40,len(z)-40))); p_=panique(20,fin=s,**kw); y=JJ((bon[0]+p_[0].reindex(bon[0].index).fillna(0),bon[1]+.5*p_[1].reindex(bon[1].index).fillna(0))); g.append((m(y['2011':])[0]-r_[0][0])*100)
        vrai=100*(m(V2(panique(20,**kw),panique(20,**kw))[0]['2011':])[0]-r_[0][0]); print(f"placebo {nom} : vrai {vrai:+.1f}, hasard {np.mean(g):+.1f} [{np.quantile(g,.05):+.1f} ; {np.quantile(g,.95):+.1f}], battu {np.mean(np.array(g)>=vrai):.0%} du temps")
