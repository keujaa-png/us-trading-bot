"""Canada : peut-on décider avec les seuls prix déjà reçus par le robot (EWC et FXC pour les actions canadiennes, IEF pour les obligations) et couvrir avec le contrat ZN au lieu de CGB (déjà pris par la fin de mois) ?"""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf2 import *
sys.stdout=_o
d=yf.download(['XIU.TO','XBB.TO','EWC','FXC','CAD=X'],start='2001-01-01',auto_adjust=True,progress=False)['Close']; d.index=pd.to_datetime(d.index).tz_localize(None); d=d[d.index.dayofweek<5]; d.to_pickle('/tmp/fut/canada.pkl')
q=d.reindex(d.index.union(I)).ffill(limit=3).reindex(I); e=q.pct_change(fill_method=None); e=e.where(e.abs()<.2); xiu,xbb=e['XIU.TO'],e['XBB.TO']*1.15; ief=R.IEF.fillna(R.SHY); ewc=(1+e['EWC'])/(1+e['FXC'])-1
print('EWC/FXC contre XIU, corrélation par jour %.3f'%ewc['2011':].corr(xiu['2011':]),'| IEF contre XBB %.2f'%ief['2011':].corr(xbb['2011':]))
W0=reeq_l(xiu,xbb)*.5; W1=reeq_l(ewc.fillna(xiu),ief)*.5; W2=reeq_l(xiu,ief)*.5; W3=W0*1.; print('écart moyen de poids, signal US contre signal canadien %.3f (poids moyen %.3f), corrélation %.3f'%((W1-W0)['2011':].abs().mean(),W0['2011':].abs().mean(),W1['2011':].corr(W0['2011':])))
def jeu(w,b,f=1): a=xiu; return (w*(a.fillna(0)-b.fillna(0))-w.diff().abs().fillna(0)*2*F1*f).where(a.notna()&b.notna(),0).fillna(0)
V={'A. étude : signal et couverture canadiens':(W0,xbb),'B. signal EWC et IEF, couverture canadienne':(W1,xbb),'C. signal EWC et IEF, couverture ZN (IEF)':(W1,ief),'D. signal canadien, couverture ZN (IEF)':(W0,ief)}
G={}
for n,(w,b) in V.items(): G[n]=jeu(w,b); li(n,G[n]); juge1('   ',G[n],jeu(w,b,2))
w=W1; print('SXM seul, sans couverture :'); g_s=(w*xiu.fillna(0)-w.diff().abs().fillna(0)*F1).fillna(0); li('',g_s); juge1('   ',g_s,(w*xiu.fillna(0)-w.diff().abs().fillna(0)*2*F1).fillna(0))
us_=reeq(.5); both=((W1+((-S1.shift(1)/.015).fillna(0)+poids_cal().fillna(0)).div(2).clip(-3,3)*.5)); print('ZN total : moyenne %.2f max %.2f fois le capital (avant x1,25)'%(both['2011':].abs().mean(),both['2011':].abs().max()),both['2011':].abs().idxmax().date(), '| Canada seul max %.2f'%W1['2011':].abs().max())
pd.to_pickle({'xiu':xiu,'xbb':xbb,'ewc':ewc,'ief':ief,'W1':W1,'g':G['C. signal EWC et IEF, couverture ZN (IEF)']},'/tmp/etudes2/canada.pkl')
