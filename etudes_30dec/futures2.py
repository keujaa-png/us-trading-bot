"""Deuxième tour : mise à l'épreuve du gaz, et pistes de la même famille (portage sur les échéances), adjudications aux vraies dates. Mêmes critères que futures.py."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures import *
from deuxans import roc
sys.stdout=_o
A0=[m(REF[p:q]) for p,q in (('2011','2026'),('2011','2018'),('2019','2026'))]
def l(n,g,g2=None):
    g=g.fillna(0); s=g['2011':]; x=add(g); q=[m(x[p:k]) for p,k in (('2011','2026'),('2011','2018'),('2019','2026'))]; d=[100*(q[k][0]-A0[k][0]) for k in range(3)]; S2=(sh(s[:'2018']),sh(s['2019':])); e_=(1+s).cumprod(); f2=100*(m(add(g2.fillna(0))['2011':])[0]-A0[0][0]) if g2 is not None else float('nan')
    print(f"{n:58s} seule {s.mean()*25200:+.1f} pt S {sh(s):+.2f} [{S2[0]:+.2f} {S2[1]:+.2f}] perte {(e_/e_.cummax()-1).min():.0%} pire jour {s.min():.1%} | robot {q[0][0]:+.1%} ({d[0]:+.1f} ; {d[1]:+.1f} {d[2]:+.1f}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} frais x2 {f2:+.1f} {'<<< RETENUE' if d[0]>=1 and d[1]>0 and d[2]>0 and min(S2)>.2 and 100*(q[0][2]-A0[0][2])>=-.5 and not f2<=0 else ''}",flush=True)
if __name__=="__main__":
    print('-- gaz : long 12 mois, court proche'); ga=lambda t,c=None,f=1: (lambda w:w.shift(1).fillna(0)*(RP.UNL-RP.UNG).fillna(0)-2*w*F3*f/21-w.diff().abs().fillna(0)*2*F3*f)((pd.Series(t,I) if c is None else c.astype(float)*t).where(P.UNL.notna(),0))
    for t in (.1,.2,.3,.5): l(f'{t:.0%}',ga(t),ga(t,f=3))
    rel=P.UNG/P.UNL; l('30 %, seulement si la courbe coûte (3 mois)',ga(.3,mens((rel/rel.shift(63)<1).astype(float)))); l('30 %, seulement si la courbe coûte (12 mois)',ga(.3,mens((rel/rel.shift(252)<1).astype(float)))); v=(.10/((RP.UNL-RP.UNG).rolling(60).std()*252**.5)).clip(upper=.6); l('taille selon agitation (10 % par an)',ga(1,mens(v))); hiver=pd.Series(~I.month.isin([11,12,1,2]),I); l('30 %, hors hiver',ga(.3,hiver.astype(float)))
    g=ga(.3); print('   par an',{int(k):round(100*v,1) for k,v in g['2010':].groupby(g['2010':].index.year).sum().items()}); w5=g.rolling(5).sum()['2011':].nsmallest(3); print('   pires semaines',{str(k.date()):f"{v:.1%}" for k,v in w5.items()})
    print('-- même idée ailleurs'); o=lambda t,f=1:(lambda w:w.shift(1).fillna(0)*(RP.USL-RP.USO).fillna(0)-2*w*F3*f/21)(pd.Series(t,I).where(P.USL.notna(),0)); l('pétrole : long 12 mois, court proche, 30 %',o(.3),o(.3,2))
    cal=(C["^VIX"]<C["^VIX3M"]); vx=lambda t,c,f=1:(lambda w:w.shift(1).fillna(0)*(2*(RP.VIXM-cash)-(RP.VIXY-cash)).fillna(0)-w.diff().abs().fillna(0)*3*5e-4*f)((c.astype(float)*t).where(P.VIXM.notna(),0)); l('VIX : court VIXY 15 %, long VIXM 30 %, VIX calme',vx(.15,cal),vx(.15,cal,2)); l('VIX : idem, en permanence',vx(.15,pd.Series(True,I)),vx(.15,pd.Series(True,I),2))
    print('-- adjudications, vraies dates'); ad=pd.read_csv('/tmp/fut/adjud.csv'); ad=ad[ad.security_type.isin(['Note','Bond'])&(ad.inflation_index_security!='Yes')]
    def adj(terms,t,lev,n,f=1,quoi=(-1,1)):
        s=np.zeros(len(I)); dts=sorted({pd.Timestamp(x) for x in ad[ad.security_term.isin(terms)].auction_date})
        for d in dts:
            if I[0]<d<=I[-1]: a=I.searchsorted(d); s[max(0,a-n):a]+=quoi[0]; s[a:a+n]+=quoi[1]
        return poc(pd.Series(np.clip(s,-1,1)*lev,I),t,F1*f)
    T10=["10-Year","9-Year 11-Month","9-Year 10-Month"]; T30=["30-Year","29-Year 11-Month","29-Year 10-Month"]
    for n in (3,5): l(f'10 ans : vendre {n} j avant, acheter {n} j après',adj(T10,'IEF',1,n),adj(T10,'IEF',1,n,2)); l(f'10 et 30 ans sur TLT, {n} j',adj(T10+T30,'TLT',.5,n),adj(T10+T30,'TLT',.5,n,2))
    l('10 ans : acheter 5 j après seulement',adj(T10,'IEF',1,5,1,(0,1)),adj(T10,'IEF',1,5,2,(0,1))); l('2, 5 et 7 ans sur IEI, 3 j',adj(["2-Year","5-Year","7-Year"],'IEI',1.5,3),adj(["2-Year","5-Year","7-Year"],'IEI',1.5,3,2))
    print('-- combinaisons avec le Trésor 2 ans'); g2=roc((189,252)); gz=ga(.3); g5=t5(1).fillna(0); go=or_tendance(1).fillna(0)
    l('Trésor 2 ans 3x',g2); l('Trésor 2 ans 2x + 5 ans 0,8x',roc((189,252),2.)+g5*.64); l('Trésor 2 ans + gaz 30 %',g2+gz); l('Trésor 2 ans + gaz 20 %',g2+ga(.2)); l('Trésor 2 ans + or tendance 30 %',g2+go); l('Trésor 2 ans + gaz 20 % + or 20 %',g2+ga(.2)+go*2/3)
    fut=(bon[0],bon[1]*0); 
    for n,g in (('futures Nasdaq + Trésor 2 ans',g2),('futures Nasdaq + Trésor 2 ans + gaz 20 %',g2+ga(.2)),('futures Nasdaq + Trésor 2 ans + gaz 20 % + or 20 %',g2+ga(.2)+go*2/3)): y=add(g.fillna(0),fut); print(f"IBKR {n:52s} {f(y['2011':])} | 5 pires {pires(y['2011':]).mean():.1%} | moitiés {m(y['2011':'2018'])[0]:+.1%} {m(y['2019':])[0]:+.1%}")
