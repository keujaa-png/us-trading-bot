import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import neuf; from neuf import *; import nouvelles as NV_
sys.stdout=_o
neuf.FOMC=NV_.fomc; L=neuf.regles()
for n,h in L.items():
    if 'cycle Fed' in n: juge1(n,h(1),h(2))
g_=reeq_l(rn['^GSPTSE'],L10['CA'])*.5; c=(g_*(rn['^GSPTSE'].fillna(0)-L10['CA'].fillna(0))-g_.diff().abs().fillna(0)*2*F1).fillna(0); z0,z1=Z0['2011':],add(BB+c,fut)['2011':]; k=z0.index.year!=2020
for n,z in (('sans',z0),('avec',z1)): print(n,'hors 2020 : %+.1f %%/an'%(100*((1+z[k]).prod()**(252/k.sum())-1)))
