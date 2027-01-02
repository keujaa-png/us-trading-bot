"""Vendre le VIX quand c'est calme (question de Jack, 2 janv. 2027). Règles écrites AVANT les résultats. Vente à découvert de VIXY (contrats VIX à 1 mois), emprunt 4 %/an, 5 pb par ordre, signal la veille au soir, gain le lendemain. Mêmes critères que neuf4.py, référence robot + Canada.
Signaux : VIX < 16 ; VIX < VIX 3 mois ; VIX < 90 % du VIX 3 mois ; les deux (VIX < 16 et < 90 %) ; VIX entre 16 et 25 et < 90 %. Tailles : 5 % d'agitation, puis 5 et 10 % du capital fixes. Variante protégée : couvert par VIXM (1 pour 1 en sensibilité)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf7 import *
sys.stdout=_o
v=VX.ffill().reindex(I); v3=V3.ffill().reindex(I); y=rn.VIXY-cash; ym=rn.VIXM-cash; rt=v/v3
SG={'VIX < 16':v<16,'VIX < VIX 3 mois':rt<1,'VIX < 90 % du VIX 3 mois':rt<.9,'VIX < 16 et < 90 % du 3 mois':(v<16)&(rt<.9),'VIX 16 à 25 et < 90 % du 3 mois':(v>=16)&(v<=25)&(rt<.9)}
def fixe(z,sg,t,f): w=-t*sg.astype(float); return (w.shift(1)*z.fillna(0)-w.diff().abs().fillna(0)*5*F1*f-w.shift(1).abs()*.04/252*f).fillna(0)
cq=calme.shift(1).fillna(0)
def dire(n,h):
    g=h(1); juge1(n,g,h(2)); a=g['2011':]; e=(1+a).cumprod(); z=add(BB+g,fut); print(f"{'':12s}seule : perte {100*(e/e.cummax()-1).min():.0f} %, pire jour {100*a.min():.1f} % le {a.idxmin().date()}, pire semaine {100*a.rolling(5).sum().min():.1f} % | calme {a[cq['2011':]>0].mean()*25200:+.1f} | 2016 {100*a['2016'].sum():+.1f} | fév 2018 {100*a['2018-02-01':'2018-02-09'].sum():+.1f}, août 2024 {100*a['2024-07-31':'2024-08-07'].sum():+.1f}, avr 2025 {100*a['2025-04-01':'2025-04-09'].sum():+.1f}")
if __name__=="__main__":
    print('VIXY, plus grosses hausses en un jour',(100*rn.VIXY).nlargest(6).round(0).to_dict()); print('référence',[f"{u[0]:+.1%} {u[2]:.1%}" for u in B1])
    for n,sg in SG.items():
        print('\n##',n,'allumé %.0f %% du temps'%(100*sg['2011':].mean())); dire('5 % d agitation',lambda f:pf(y,-sg.astype(float),f,cap=.3,roul=0.,pret=.04,cout=5*F1))
        for t in (.05,.10): dire(f'{t:.0%} du capital',lambda f,t=t:fixe(y,sg,t,f))
        b=(y.rolling(126).cov(ym)/ym.rolling(126).var()).shift(1).clip(0,4); dire('10 % du capital, couvert par VIXM',lambda f:fixe(y-b*ym,sg,.10,f))
    print('\n## et si le VIX double en une nuit : 5 % du capital vendu = -5 %, 10 % = -10 %, 20 % = -20 %'); T=pd.DataFrame({n:[ (z:=fixe(y,sg,.10,1)[a:b2]).mean()*25200 for a,b2 in (('2011','2014'),('2015','2018'),('2019','2022'),('2023','2026'))] for n,sg in SG.items()},index=['11-14','15-18','19-22','23-26']).round(1); print('gain par an, 10 % du capital'); print(T.T.to_string())
