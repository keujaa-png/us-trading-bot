"""Marge nécessaire chez IBKR, version complète x1,25. mg = marge des ETF de base comptée comme chez Alpaca (SSO/QLD à 100 %, autres 50 %) : prudent, IBKR demande moins."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import marge_fut as MF_
from moments import *
sys.stdout=_o
mg=bon[1].reindex(J)['2011':]; w=MF_.VX.reindex(J).fillna(0)['2011':]; z=MF_.df_.ez.reindex(J).fillna(0)['2011':]
f=(((-S1.shift(1)/.015)+poids_cal())/2).clip(-3,3).abs().mul(.5).reindex(J).fillna(0)['2011':]; fin_=jours(J,5,5).abs()['2011':]
print('base: marge moyenne %.0f %% max %.0f %% | VIXY max %.0f %% | zone max %.2f | fonds : moyenne %.2f, 99e centile %.2f, max %.2f'%(100*mg.mean(),100*mg.max(),100*w.max(),z.max(),f.mean(),f.quantile(.99),f.max()))
for nom,bm,(q,zt,mes,zn) in (('ETF x2 à 100 %, futures normales',1,(.08,.01,.075,.02)),('ETF x2 à 100 %, futures doublées (panique)',1,(.16,.02,.15,.04)),('ETF x2 à 75 %, futures normales',.8,(.08,.01,.075,.02)),('ETF x2 à 75 %, futures doublées',.8,(.16,.02,.15,.04))):
  for vx in (.5,1.):
    fut_=z.clip(lower=1.0)*q+3*zt+fin_*(.3*3*zn+.65*1.5*zn+.43*1.5*zn)+f*(mes+1.25*zn); o=[]
    for k in (1.,1.25,1.5):
        n=k*(bm*mg+vx*w+fut_); o.append(f"x{k:g} moyenne {n.mean():.0%} 99e {n.quantile(.99):.0%} max {n.max():.0%}, au-dessus de 100 % {(n>1).mean():.1%} des jours")
    print(f"{nom}, VIXY {vx:.0%} :",' | '.join(o))
