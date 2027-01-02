"""Dans quel marché le robot gagne-t-il le moins ? (question de Jack, 2 janv. 2027)"""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *; import marge_fut as MF_
sys.stdout=_o
q0=lambda s:s.reindex(I).fillna(0); d=MF_.df_; S={'Dual Momentum':q0(d.base),'zone':q0(d.zone),'soir':q0(d.soir),'krach':q0(d.vixy),'2 ans':poc2(ex_,fi,None,.08),'fin de mois':f30+CA(.6)+AU(.6),'pensions':reeq(.5)+CA_['g']}; S=pd.DataFrame(S).fillna(0)['2011':]; z=Z0['2011':].fillna(0)
v=VX.ffill().reindex(z.index); sp=(1+R.SPY.fillna(0)).cumprod().reindex(z.index)
def an(x): return ((1+x).prod()**(252/max(len(x),1))-1) if len(x) else float('nan')
def tab(t,g):
    print('\n'+t)
    for k,i in z.groupby(g,observed=True).groups.items(): print(f"  {str(k):34s} {100*len(i)/len(z):3.0f} % du temps | rythme {100*z[i].mean()*252:+5.0f} %/an | S&P {100*R.SPY.reindex(i).mean()*252:+4.0f} | "+' '.join(f"{c} {100*S.loc[i,c].mean()*252:+.0f}" for c in S))
tab('VIX de la veille',pd.cut(v.shift(1).bfill(),[0,12,14,16,20,25,30,100]))
m3=(sp/sp.shift(63)-1).fillna(0); rv=(R.SPY.reindex(z.index).rolling(63).std()*252**.5).bfill()
# trimestres, pour décrire le marché pendant qu'on y est
T=pd.DataFrame({'rob':(1+z).groupby(z.index.to_period('Q')).prod()-1,'sp':(1+R.SPY.reindex(z.index).fillna(0)).groupby(z.index.to_period('Q')).prod()-1,'vix':v.groupby(v.index.to_period('Q')).mean(),'ag':R.SPY.reindex(z.index).groupby(z.index.to_period('Q')).std()*252**.5,'ten':(R.SPY.reindex(z.index).fillna(0).groupby(z.index.to_period('Q')).sum().abs()/R.SPY.reindex(z.index).fillna(0).abs().groupby(z.index.to_period('Q')).sum())}).iloc[:-0 or None]
T=T[T.index<'2027Q1']; print('\ntrimestres négatifs',int((T.rob<0).sum()),'sur',len(T)); print((100*T.nsmallest(12,'rob')[['rob','sp','vix','ag']].assign(vix=lambda x:x.vix/100)).round(1).to_string())
T['sens']=pd.cut(T.sp,[-1,-.05,.02,.06,1],labels=['S&P baisse > 5 %','S&P à plat (-5 à +2 %)','S&P +2 à +6 %','S&P > +6 %']); T['calme']=np.where(T.ag<.12,'calme (<12 %)','agité'); print('\nmédiane et moyenne du trimestre'); print((100*T.groupby(['sens','calme'],observed=True).rob.agg(['median','mean','min'])).round(1).join(T.groupby(['sens','calme'],observed=True).size().rename('n')).to_string())
Y=z.index.year; print('\nannées'); print(pd.DataFrame({'robot':100*((1+z).groupby(Y).prod()-1),'sp':100*((1+R.SPY.reindex(z.index).fillna(0)).groupby(Y).prod()-1),'vix':v.groupby(Y).mean(),**{c:100*S[c].groupby(Y).sum() for c in S}}).round(0).astype(int).sort_values('robot').head(6).to_string())
e=(1+z).cumprod(); mm=e.cummax(); long=(e<mm).astype(int); g=(long==0).cumsum(); k=long.groupby(g).sum().nlargest(4); 
for a,n in k.items(): i=long.index[(g==a)&(long==1)]; print('sous son plus haut',i[0].date(),'->',i[-1].date(),n,'séances, pire recul %.1f %%'%(100*((e/mm-1)[i].min())),'VIX moyen %.0f'%v[i].mean())
i=z['2015-09':'2017-02'].index; print('\n2016 élargi',100*((1+z[i]).prod()-1),{c:round(100*S.loc['2016',c].sum(),1) for c in S})
