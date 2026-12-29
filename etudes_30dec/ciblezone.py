"""Les pires baisses restantes viennent de la zone de bruit. Règles fixées AVANT les résultats :
principale = taille selon l'agitation, risque de 2 % du capital par jour (valeur de l'étude d'origine, Zarattini 2024) : exposition = 2 % / écart type des 14 derniers jours de QQQ, jamais plus que le maximum permis.
Mêmes critères que plusfort.py."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from plusfort import *
sys.stdout=_o
s14=R.QQQ.rolling(14).std(); D2={'EN LIGNE':D['EN LIGNE : 2 x 50 %, réserve 20 %']}
ex=lambda c:(c/s14).clip(upper=2.).shift(1).reindex(i).fillna(1.)
for c in (.01,.015,.02,.025,.03,.04): D2[f'Zone : risque de {c*100:g} % par jour']=J(b=bon,zexpo=ex(c))
for c in (1.25,1.5,1.75): D2[f'Zone plafonnée à {c}x']=J(b=bon,zexpo=c)
D2['Zone à 0,5x si VIX > 40']=J(b=bon,zexpo=(2.-1.5*(C['^VIX']>40).astype(float)).shift(1).reindex(i).fillna(2.)); D2['Zone coupée si VIX > 40']=J(b=bon,zexpo=(2.*(C['^VIX']<=40).astype(float)).shift(1).reindex(i).fillna(2.))
y0,d0=jouer(depuis='2000',b=bon,det=True); g5=d0.zone.rolling(5).sum().shift(1).fillna(0); D2['Zone à moitié après -4 % en 5 jours']=y0-d0.zone.where(g5<-.04,0)*.5; g10=d0.zone.rolling(10).sum().shift(1).fillna(0); D2['Zone à moitié après -6 % en 10 jours']=y0-d0.zone.where(g10<-.06,0)*.5
D2['Soir : risque de 2 % par jour']=J(b=bon,sexpo=(.02/s14).clip(upper=1.).reindex(i).fillna(1.)); D2['Zone et soir : risque de 2 % par jour']=J(b=bon,zexpo=ex(.02),sexpo=(.02/s14).clip(upper=1.).reindex(i).fillna(1.)); D2['Zone 3 %, soir 2 %']=J(b=bon,zexpo=ex(.03),sexpo=(.02/s14).clip(upper=1.).reindex(i).fillna(1.))
D2['Zone 2 % + VIXY 10/30']=J(b=bon,zexpo=ex(.02),vixy=(.1*al.astype(float)).where(~fort,.3)); D2['Zone 2 % + réserve 30 %']=J(b=res(b0,GI(.3)),zexpo=ex(.02))
ref=D2['EN LIGNE']; P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010')); mr=[m(ref[a:b]) for a,b in P]; ul=lambda x:(lambda z:((z/z.cummax()-1)**2).mean()**.5)((1+x).cumprod())
for n,x in D2.items():
    q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g1,g2=100*(q[1][0]-mr[1][0]),100*(q[2][0]-mr[2][0]); dv=100*(q[3][2]-mr[3][2]); ok='<<< RETENUE' if dp>=2 and g1>-1.5 and g2>-1.5 and dv>=-1 else ''
    print(f"{n:44s} {q[0][0]:+.1%} {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} U {ul(x['2011':]):.1%} pire jour {x['2011':].min():.1%} | {g1:+.1f} {g2:+.1f} | {q[3][0]:+.1%} {q[3][2]:.0%} | 2008-10 {m(x['2008':'2010'])[0]:+.0%} ({m(x['2008':'2010'])[2]:.0%}) | "+" ".join(f"{(1+x[str(y_)]).prod()-1:+.0%}" for y_ in (2013,2015,2020,2022))+f" {ok}")
print('expo zone avec 2 % :',pd.Series(np.minimum(ex(.02),d0.ez.max()),i)['2011':].groupby(i[i>='2011-01-01'].year).mean().round(2).to_dict())
