"""Combinaison finale honnête : seuls Canada et Australie (confirmés par les taux officiels) ; rééquilibrage à demi-taille ou quart. Décotes."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from science2 import *
sys.stdout=_o
CA=lambda k,f=1:etr('XGB.TO',k,f=f); AU=lambda k,f=1:etr('GOVT.AX',k,f=f)
def sans2023(g): h=g.copy(); z=h['2023-04':]; h['2023-04':]=z-z[z!=0].mean()*(z!=0); return h
if __name__=="__main__":
    z=g2*0; print('corrélation Canada/US %.2f'%etr('XGB.TO',1)['2012':].corr(f30['2012':]))
    CAS=(('IBKR codée aujourd hui',z,1.),('+ Canada 30 % + Australie 30 %',CA(.3)+AU(.3),1.),('+ Canada 60 % + Australie 60 %',CA(.6)+AU(.6),1.),('+ rééq 0,25',reeq(.25),1.),('+ rééq 0,5',reeq(.5),1.),('+ rééq 0,25 + CA/AU 60 %',reeq(.25)+CA(.6)+AU(.6),1.),('+ rééq 0,5 + CA/AU 30 %',reeq(.5)+CA(.3)+AU(.3),1.),('+ rééq 0,5 + CA/AU 60 %',reeq(.5)+CA(.6)+AU(.6),1.))
    for n,g,_ in CAS:
        x=add(base_ib+g,fut); h=rej(x); y=add(moitie(g2)+moitie(f30)+moitie(g),fut); t15=x['2012':]; e=(1+t15).cumprod(); an=(1+t15).groupby(t15.index.year).prod()-1
        print(f"{n:32s} {m(x['2011':])[0]:+.1%} perte {m(x['2011':])[2]:.1%} S {m(x['2011':])[1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} | moitiés {m(x['2011':'2018'])[0]:+.1%} {m(x['2019':])[0]:+.1%} | depuis 2023-04 {m(x['2023-04':])[0]:+.1%} | 2007-10 {m(x['2007':'2010'])[2]:.1%} | rejouées {h[0]:.1%} {h[1]:.1%} | gains futures divisés par 2 : {m(y['2011':])[0]:+.1%} {m(y['2011':])[2]:.1%} | 15 ans {m(t15)[0]:+.1%} perte {m(t15)[2]:.1%} {e.iloc[-1]/10:.1f} M$ pire année {an.min():+.1%} ({an.idxmin()})",flush=True)
    g=reeq(.5)+CA(.6)+AU(.6); print('frais x3',f(add(base_ib+reeq(.5,f=3)+CA(.6,3)+AU(.6,3),fut)['2011':]))
