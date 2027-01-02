"""Deuxième passage (écrit après neuf.py, donc plus suspect) : rééquilibrage au Canada et à l'étranger, momentum des 10 ans étrangers, pente. Question : vrai effet ou simple levier en plus ? Comparaison à PERTE MAX ÉGALE."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf import *
import yfinance as yf
sys.stdout=_o
PER=(('2002','2010'),('2011','2014'),('2015','2018'),('2019','2022'),('2023-04','2026'))
def li(n,g): print(f"{n:50s} "+' | '.join(f"{a[:4]}-{b[2:]} {sh(g[a:b]):+.2f}" for a,b in PER if g[a:b].abs().sum()>0 and len(g[a:b])>200),flush=True)
def egal(g,but=None):   # multiplie tout le robot pour revenir à la perte max de référence
    but=but or B1[0][2]; z=add(BB+g,fut)['2011':]; lo,hi=.3,1.5
    for _ in range(40):
        k=(lo+hi)/2; hi,lo=(k,lo) if m(z*k)[2]<but else (hi,k)
    return m(z*lo)[0],lo
def bil(n,g):
    z=add(BB+g,fut)['2011':]; q=m(z); e=egal(g); dd=(1+z).cumprod(); dd=dd/dd.cummax()-1; w=z.rolling(21).sum().min(); print(f"   {n:47s} robot {q[0]:+.1%} perte {q[2]:.1%} le {dd.idxmin().date()} S {q[1]:.2f} pire mois {w:.1%} | à perte égale {e[0]:+.1%} (x{e[1]:.2f}) | 2007-10 {m(add(BB+g,fut)['2007':'2010'])[2]:.1%}",flush=True)
if __name__=="__main__":
    bil('référence',0*BB); us=reeq(.5); li('US (déjà dans le robot)',us)
    PA={'CA':'^GSPTSE','AU':'^AXJO','DE':'^GDAXI','GB':'^FTSE','JP':'^N225'}; W={}
    def g_(p,k=.5,lag=0,f=1,a=None,b=None):
        a=rn[PA[p]] if a is None else a; b=L10[p] if b is None else b; w=W.setdefault((p,id(a)),reeq_l(a,b)).shift(lag).fillna(0)*k; return (w*(a.fillna(0)-b.fillna(0))-w.diff().abs().fillna(0)*2*F1*f).where(a.notna()&b.notna(),0).fillna(0)
    G={p:g_(p) for p in PA}
    for p in PA: li('rééquilibrage '+p,G[p]); li(f'   un jour de retard {p}',g_(p,lag=1))
    print('corrélations avec US et entre pays'); print(pd.DataFrame({'US':us,**G})['2011':].corr().round(2).to_string())
    d=yf.download(['XIU.TO','XGB.TO','XBB.TO'],start='2001-01-01',auto_adjust=True,progress=False)['Close']; d.index=pd.to_datetime(d.index).tz_localize(None); re_=d.reindex(d.index.union(I)).ffill(limit=3).reindex(I).pct_change(fill_method=None); re_=re_.where(re_.abs()<.2); a=re_['XIU.TO']; b=(re_['XBB.TO']*1.15)
    ge=g_('CA',a=a,b=b); li('Canada avec de vrais ETF (XIU contre XBB)',ge); ge1=g_('CA',lag=1,a=a,b=b); li('   un jour de retard',ge1)
    for k in (.25,.5,.75,1.): bil(f'+ Canada taille {k}',g_('CA',k))
    bil('+ Canada vrais ETF, taille 0.5',ge); bil('+ Canada frais x3, taille 0.5',g_('CA',.5,f=3)); bil('US 0.5 -> 0.25 et Canada 0.25',g_('CA',.25)-reeq(.25)); bil('US seul porté à 0.75',reeq(.25)); bil('US seul porté à 1.0',reeq(.5))
    for k in (.05,.1,.2): bil(f'+ 5 pays, taille {k} chacun',sum(g_(p,k) for p in PA))
    LL=regles(); n10=LL['B. PANIER 10 ans, 5 pays, momentum 9-12 mois']; pu=LL['C. Pente 2-10 ans US, tendance 12 mois']; pp=LL['C. PANIER pente 2-10 ans, 6 pays, tendance 12 mois']
    for n,h in (('10 ans 5 pays',n10),('pente US',pu),('pente 6 pays',pp)): li(n,h(1)); bil('+ '+n+' (5 % agitation)',h(1)); bil('+ '+n+' (2,5 %)',h(1)*.5)
    for p in ('CA','AU','DE','JP','GB'): li('   10 ans '+p,pf(L10[p],mo912(L10[p])))
    bil('Canada 0.25 + 10 ans 2,5 % + pente 2,5 %',g_('CA',.25)+.5*n10(1)+.5*pp(1)); bil('Canada 0.5 + 10 ans 2,5 %',g_('CA',.5)+.5*n10(1))
