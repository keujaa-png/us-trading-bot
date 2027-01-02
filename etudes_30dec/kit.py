import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf4 import *; import marge_fut as MF_
sys.stdout=_o
q0=lambda s:s.reindex(I).fillna(0); d=MF_.df_
K=pd.DataFrame({'robot':Z0.reindex(I),'cash':cash.reindex(I),'dual_momentum':q0(d.base),'zone':q0(d.zone),'soir':q0(d.soir),'krach':q0(d.vixy),'deux_ans':poc2(ex_,fi,None,.08).reindex(I),'fin_de_mois':(f30+CA(.6)+AU(.6)).reindex(I),'pensions':(reeq(.5)+CA_['g']).reindex(I)}); K.index.name='jour'
print(K.index[0].date(),K.index[-1].date(),len(K)); K.round(7).to_csv('/tmp/kit/robot.csv.gz')
L={**regles2(),**neuf.regles()}
for n in ('C. matières : momentum 12 mois','B. fin de mois inflation (TIP)','A. rééquilibrage US contre développés (EFA)','D. secteurs : même mois des années passées','B. PANIER 10 ans, 5 pays, momentum 9-12 mois'):
    g=L[n](1); a=m(add(BB+g,fut)['2011':]); b=m((Z0+g)['2011':]); print(n,'exact %+.1f %.1f | addition %+.1f %.1f'%(100*a[0],100*a[2],100*b[0],100*b[2]))
