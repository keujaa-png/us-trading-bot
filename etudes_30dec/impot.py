"""Ce que coûte la retenue US de 30 % sur les dividendes au robot IBKR, et ce qu'on gagnerait avec des ETF irlandais (15 %) ou des futures (0 %)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from monde import *
import yfinance as yf
sys.stdout=_o
T=[t for t in U0 if t!='GLD']+['SSO','QLD']; dv={}
for t in T: d=yf.Ticker(t).dividends; d.index=pd.to_datetime(d.index).tz_localize(None).normalize(); dv[t]=d
px=yf.download(T,start='2010-01-01',auto_adjust=False,progress=False)['Close']; px.index=pd.to_datetime(px.index).tz_localize(None)
y=pd.DataFrame({t:(dv[t].reindex(px.index).fillna(0)/px[t].shift(1)) for t in T}).reindex(I).fillna(0)['2011':]; print('rendement par an, 2022-26 :',{t:round(100*y[t]['2022':].mean()*252,2) for t in T})
sd=sum(C[U0+['SHY']].pct_change(n) for n in bs.LOOKBACKS)/3; rk=sd[U0].rank(axis=1,ascending=False)<=3; w=mens((rk&sd[U0].gt(sd.SHY,axis=0)).astype(float)/3*.4).fillna(0)
up={'SSO':1-off['S'],'QLD':1-off['Q']}; 
for t in up: w[t]=up[t]*.2
w=w['2011':]; tot=lambda c,a='2011':float((w[c].shift(1)[a:]*y[c][a:]).sum(axis=1).mean()*252*100); S1=[t for t in T if t not in('SSO','QLD')]
for a in ('2011','2022'): print(f"depuis {a} : dividendes reçus, secteurs {tot(S1,a):.2f} % du capital par an, ETF x2 {tot(['SSO','QLD'],a):.2f} % | impôt à 30 % : {.3*tot(T,a):.2f} %, à 15 % : {.15*tot(T,a):.2f} %")
r=w[S1].diff().abs().sum(axis=1).mean()*252; print(f"rotation des secteurs : {r:.1f} fois le capital par an ; écart d'achat-vente de Londres en plus (0,04 % par ordre) : {r*.04:.2f} %/an")
# exécution décalée d'une séance pour Londres
g=lambda lag:(w[S1].shift(lag)*R[S1].reindex(w.index)).sum(axis=1); print('effet d\'un jour de retard sur les secteurs (pts/an)',round((g(2)-g(1)).mean()*25200,2))
# x2 : futures au lieu de SSO/QLD
for e,i_ in (('SSO','SPY'),('QLD','QQQ')):
    a=R[e]['2011':]; b_=2*R[i_]['2011':]-cash.reindex(I).fillna(0)['2011':]; print(f"{e} réel {m(a)[0]:+.2%} | 2x l'indice, financé au cash {m(b_)[0]:+.2%} | écart par point de part 20 % : {(b_-a).mean()*25200*.2:+.2f} pt/an")
