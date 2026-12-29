"""Pousser les chiffres des 3 règles + nouvelles idées. Règles et critères fixés AVANT les résultats (30 déc. 2026).
Référence = version en ligne. Retenue si : perte max 2011-26 réduite d'au moins 2 points, moins de 1,5 point/an perdu sur CHACUNE des moitiés,
et perte max 2000-2010 pas pire de plus d'1 point."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from moinsdeperte import *
sys.stdout=_o
v=yf.download(["HYG","VWO","VWEHX","VEIEX"],start="1998-01-01",auto_adjust=True,progress=False).Close.reindex(I).ffill()
def suite(a,b): r=a.pct_change(); r=r.where(r.notna(),b.pct_change()).fillna(0); return (1+r).cumprod()
HY,EM=suite(v.HYG,v.VWEHX),suite(v.VWO,v.VEIEX); h=(HY>HY.rolling(200).mean()).fillna(True); e=(EM.pct_change(126)>0).fillna(True); U=lambda a,j:float(up[a].at[j])
def res(b,parts): r,mg=b; p=sum(parts.values()); return ((1-p)*r+sum(q*R[x].reindex(r.index).fillna(0) for x,q in parts.items()),mg*(1-p)+p*.5)
GI=lambda p:{"GLD":p/2,"IEF":p/2}
def B(nom,coupe=.5,extra=None,**k):
    """coupe : part du levier vendue par filtre en baisse. extra : filtres de plus (séries bool), chacun coupe autant."""
    F_=[h,e]+(extra or []); return V(nom,taux=lambda a,j:U(a,j)*max(0.,1-coupe*sum(not x.at[j] for x in F_)),**k)
b0=B('p0'); D={'EN LIGNE : 2 x 50 %, réserve 20 %':J(b=res(b0,GI(.2)))}
for p in (0,.3,.4,.5,.6): D[f'Réserve or + obligations à {p:.0%}']=J(b=res(b0,GI(p)) if p else b0)
D['Chaque filtre coupe 75 %']=J(b=res(B('c75',.75),GI(.2))); D['Un seul filtre en baisse coupe tout']=J(b=res(B('c100',1.),GI(.2)))
D['Tout plus fort : coupe tout + réserve 30 %']=J(b=res(B('c100',1.),GI(.3))); D['Tout plus fort : coupe tout + réserve 40 %']=J(b=res(B('c100',1.),GI(.4)))
D['Filtres aussi sur les secteurs (moitié chacun)']=J(b=res(B('sect',.5,sect=lambda j:1-.5*(not h.at[j])-.5*(not e.at[j])),GI(.2))); D['Filtres aussi sur les secteurs (quart chacun)']=J(b=res(B('sect4',.5,sect=lambda j:1-.25*(not h.at[j])-.25*(not e.at[j])),GI(.2)))
for n,x in (('or seul',{"GLD":.2}),('obligations seules',{"IEF":.2}),('obligations 20 ans',{"GLD":.1,"TLT":.1}),('cash',{"BIL":.2})): D[f'Réserve 20 % : {n}']=J(b=res(b0,x))
bon=res(b0,GI(.2)); D['VIXY 15 / 30 %']=J(b=bon,vixy=VX*1.5); D['VIXY 20 / 40 %']=J(b=bon,vixy=VX*2); D['VIXY 10 / 30 %']=J(b=bon,vixy=(.1*al.astype(float)).where(~fort,.3))
D['Zone de bruit limitée à 1x']=J(b=bon,zexpo=1.); D['Achat du soir à moitié']=J(b=bon,sexpo=.5); D['Sans achat du soir']=J(b=bon,s_on=False)
def soirf(cond,k=0.): y,d=jouer(depuis='2000',b=bon,det=True); c=cond.reindex(i).shift(1).fillna(True).astype(bool); return y-d.soir.where(~c,0)*(1-k)
D['Achat du soir coupé si les 2 filtres en baisse']=soirf(h|e); D['Achat du soir coupé si un filtre en baisse']=soirf(h&e); D['Achat du soir à moitié si un filtre en baisse']=soirf(h&e,.5)
iw=(C.IWM>C.IWM.rolling(200).mean()).where(C.IWM.rolling(200).mean().notna(),True).astype(bool); sm=(C.SMH>C.SMH.rolling(200).mean()).where(C.SMH.rolling(200).mean().notna(),True).astype(bool); larg=((C[bs.OFFENSIVE[:-1]]>C[bs.OFFENSIVE[:-1]].rolling(200).mean()).mean(axis=1)>=.5); vt=~al
for n,x in (('petites valeurs (IWM)',iw),('semi-conducteurs (SMH)',sm),('majorité de secteurs en baisse',larg),('alerte VIX en fin de semaine',vt)): D[f'3e filtre : {n}']=J(b=res(B('x'+n[:4],.5,[x]),GI(.2)))
D['Levier x1,5']=J(b=res(B('l15',lev=.1875),GI(.2))); D['5 secteurs au lieu de 3']=J(b=res(B('t5b',top=5),GI(.2)))
D['Risque total plafonné à 20 % par an']=ciblevol(D['EN LIGNE : 2 x 50 %, réserve 20 %'],.20); D['Frein : tout de moitié à -10 %']=frein(D['EN LIGNE : 2 x 50 %, réserve 20 %'],.10,.5,.05)
if __name__=="__main__":
    ref=D['EN LIGNE : 2 x 50 %, réserve 20 %']; P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010')); mr=[m(ref[a:b]) for a,b in P]; ul=lambda x:(lambda z:((z/z.cummax()-1)**2).mean()**.5)((1+x).cumprod())
    print(f"{'':52s} /an, perte (gain), S, ulcère | moitiés | 2000-10 | 2013 2015 2020 2022")
    for n,x in D.items():
        q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g1,g2=100*(q[1][0]-mr[1][0]),100*(q[2][0]-mr[2][0]); dv=100*(q[3][2]-mr[3][2]); ok='<<< RETENUE' if dp>=2 and g1>-1.5 and g2>-1.5 and dv>=-1 else ''
        print(f"{n:52s} {q[0][0]:+.1%} {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} U {ul(x['2011':]):.1%} | {g1:+.1f} {g2:+.1f} | {q[3][0]:+.1%} {q[3][2]:.0%} | "+" ".join(f"{(1+x[str(y_)]).prod()-1:+.0%}" for y_ in (2013,2015,2020,2022))+f" {ok}")
    y=ref['2011':]; z=(1+y).cumprod(); dd=z/z.cummax()-1; q=dd.copy(); yy,dt=jouer(b=bon,det=True)
    print('\npires baisses de la version en ligne, et qui les fait')
    for _ in range(6): b_=q.idxmin(); a_=z[:b_].idxmax(); r_=dd[b_:][dd[b_:]>=-1e-9].index; r_=r_[0] if len(r_) else dd.index[-1]; s=slice(a_,b_); k_=dt[s].iloc[1:]; print(' ',a_.date(),b_.date(),f"{q.min():.1%}",{c:f"{100*k_[c].sum():+.1f}" for c in ('base','zone','soir','vixy')}); q[a_:r_]=0
