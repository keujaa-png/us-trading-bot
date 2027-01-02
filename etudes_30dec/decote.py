"""Pourquoi 35 %/an et pas 59 % : chaque décote, l'une après l'autre (2021-26 et 2012-26)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *; import marge_fut as MF_
sys.stdout=_o
q0=lambda s:s.reindex(I).fillna(0); d=MF_.df_; S=pd.DataFrame({'dm':q0(d.base),'zone':q0(d.zone),'soir':q0(d.soir),'krach':q0(d.vixy),'2ans':poc2(ex_,fi,None,.08),'mois':f30+CA(.6)+AU(.6),'pens':reeq(.5)+CA_['g']}).fillna(0)
for a in ('2012','2021'):
    Z=Z0[a:].fillna(0); s=S[a:]; print('\ndepuis',a,'brut %+.1f %%'%(100*m(Z)[0]),'| points par an et stratégie',{k:round(s[k].mean()*25200,1) for k in s}); f=[('pensions à zéro, comme aux US depuis 2023',{'pens':1.}),('zone, soir, 2 ans, fin de mois : moitié moins de gain',{'zone':.5,'soir':.5,'2ans':.5,'mois':.5}),('Dual Momentum : un tiers de moins',{'dm':1/3})]; cut=pd.Series(0.,Z.index)
    for n,c in f:
        for k,x in c.items(): cut=cut+x*max(s[k].mean(),0)
        z=Z-cut; print('   ',n,'-> %+.1f %%/an, perte %.1f %%'%(100*m(z)[0],100*m(z)[2]))
    print('    multiplicateurs sur 6 ans : 59 %% = x%.1f, 35 %% = x%.1f, 45 %% = x%.1f'%(1.591**5.98,1.35**5.98,1.45**5.98))
