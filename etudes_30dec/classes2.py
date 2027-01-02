"""Mise à l'épreuve des deux survivantes de classes.py : Bitcoin en tendance, yen et franc pendant le stress."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from classes import *
sys.stdout=_o
import yfinance as yf,os
def l(n,g,g2_=None): return juge(n,g,g if g2_ is None else g2_)
rng=np.random.default_rng(3)
def hasard(y,sig,lag,cout,N=300,deb='2011'):
    """Même signal, décalé au hasard dans le temps : part des tirages au moins aussi bons (Sharpe)."""
    k=y[deb:].dropna().index; s=sig.reindex(k).fillna(0).to_numpy(); ref=sh(poche(y,sig,1,lag=lag,cout=cout)[k[0]:]); o=[]
    for _ in range(N): o.append(sh(poche(y,pd.Series(np.roll(s,rng.integers(60,len(s)-60)),k).reindex(I).fillna(0),1,lag=lag,cout=cout)[k[0]:]))
    return np.mean(np.array(o)>=ref)
if __name__=="__main__":
    print('--- YEN ET FRANC'); J_,F_=x.FXY,x.FXF; mj=(J_+F_)/2
    l('avec les ETF (coût de portage compris)',poche(mj,stress),poche(mj,stress,2)); l('yen seul, ETF',poche(J_,stress)); l('franc seul, ETF',poche(F_,stress)); l('un jour de retard',poche(mj,stress,lag=2)); l('toujours',poche(mj,un)); l('VIX > 25',poche(mj,(VX>25).astype(float))); l('VIX > 1,05 x VIX 3 mois',poche(mj,(VX>1.05*V3).astype(float))); l('S&P sous sa moyenne 200 j',poche(mj,(C.SPY<C.SPY.rolling(200).mean()).astype(float)))
    g=poche(mj,stress); print('par an',{int(k):round(100*v,1) for k,v in g['2008':].groupby(g['2008':].index.year).sum().items()},'| hasard',hasard(mj,stress,1,F1),'| 5 meilleurs jours font',round(g['2011':].nlargest(5).sum()/g['2011':].sum(),2))
    print('--- BITCOIN'); bt=poche(btc,td(btc),1,lag=2,cout=.001)
    for n in (10,21,42,63,90,126,189,252): l(f'durée {n} séances',poche(btc,td(btc,n),1,lag=2,cout=.001))
    l('acheter et garder, même agitation',poche(btc,un*btc.notna(),1,lag=2,cout=.001)); l('63 j, lag 1',poche(btc,td(btc),1,lag=1,cout=.001)); l('63 j, achat et vente',poche(btc,td(btc,63,True),1,lag=2,cout=.001)); l('63 j, taille 2,5 %',poche(btc,td(btc),1,cible=.025,lag=2,cout=.001)); l('63 j, taille 10 %',poche(btc,td(btc),1,cible=.10,lag=2,cout=.001)); l('63 j, frais x5',poche(btc,td(btc),5,lag=2,cout=.001))
    print('par an',{int(k):round(100*v,1) for k,v in bt['2014-09':].groupby(bt['2014-09':].index.year).sum().items()}); print('par période : ',{a+'-'+b:round(sh(bt[a:b]),2) for a,b in (('2014-12','2017'),('2018','2019'),('2020','2021'),('2022','2023'),('2024','2026'))},'| garder ',{a+'-'+b:round(sh(btc[a:b]),2) for a,b in (('2014-12','2017'),('2018','2019'),('2020','2021'),('2022','2023'),('2024','2026'))})
    print('hasard',hasard(btc,td(btc),2,.001,deb='2014-12')); w=(.05/(btc.rolling(63,min_periods=40).std()*252**.5)); print('taille médiane du capital %.1f %%, max %.1f %%'%(100*w['2015':].median(),100*w['2015':].max()))
    b=yf.download('BTC=F',start='2017-12-01',auto_adjust=True,progress=False)['Close'].squeeze(); b.index=pd.to_datetime(b.index).tz_localize(None); y=(b.reindex(I).ffill(limit=3).pct_change(fill_method=None)); print('contrat CME depuis',b.index[0].date()); l('CME : signal et gain sur le contrat (raccords non corrigés)',poche(y,td(y),1,lag=1,cout=.001)); print('   2018-2026 : CME',round(sh(poche(y,td(y),1,lag=1,cout=.001)['2018-04':]),2),'| comptant',round(sh(bt['2018-04':]),2))
    ib=x.IBIT; print('ETF IBIT depuis 2024 :',round(sh(poche(ib,td(btc),1,lag=1)['2024-04':]),2),'| même période comptant',round(sh(bt['2024-04':]),2))
    for n,g in (('Bitcoin',bt),('yen+franc ETF',poche(mj,stress)),('les deux',bt+poche(mj,stress))):
        for q,h in (('',g),(' gain divisé par 2',moitie(g))): z=add(base_ib+g0+h,fut); e=rej(z); print(f"{n+q:36s} robot {m(z['2011':])[0]:+.1%} perte {m(z['2011':])[2]:.1%} | 2017-26 {m(z['2017':])[0]:+.1%} | depuis 2022 {m(z['2022':])[0]-m(N0['2022':])[0]:+.1%} | 2007-10 {m(z['2007':'2010'])[2]:.1%} | rejouées {e[0]:.1%} {e[1]:.1%}",flush=True)
    e=rej(N0); print('référence rejouée',e, '2017-26',f"{m(N0['2017':])[0]:+.1%}")
