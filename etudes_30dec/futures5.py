"""Cinquième tour : mise à l'épreuve de l'effet fin de mois du Trésor (acheter TLT les 5 dernières séances, vendre les 5 premières).
(1) Placebo : mêmes règles, dates décalées dans le mois. (2) 1977-2001, jamais vu : rendement du 30 ans et du 10 ans reconstitué à partir des taux (FRED). (3) Autres échéances. (4) Par an. (5) Version Alpaca avec marges. (6) Histoires rejouées. (7) Frais x5."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures4 import *
sys.stdout=_o
def jours(idx,a,b,dec=0):
    mo=pd.Series(idx.to_period('M'),idx).to_numpy(); u=pd.Series(1,idx); rang=u.groupby(mo).cumsum(); reste=u[::-1].groupby(mo[::-1]).cumsum()[::-1]; return ((reste<=a).astype(float)-(rang<=b).astype(float)).shift(dec).fillna(0)
def fm(t,lev,a=5,b=5,f=1,dec=0): return poc(jours(I,a,b,dec).shift(-1).fillna(0)*lev,t,F1*f).fillna(0)
if __name__=="__main__":
    for n in (3,5): print(f'placebo {n}/{n}, décalage -10 à +10 :',' '.join('%+.2f'%sh(fm('TLT',.5,n,n,1,k)['2003':]) for k in range(-10,11)))
    print('-- avant 2002, obligation reconstituée depuis les taux')
    for s,D in (('DGS30',None),('DGS10',None),('DGS20',None)):
        y=pd.to_numeric(pd.read_csv(f'/tmp/fut/long_{s}.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').dropna()/100; n=int(s[3:]); D=(1-(1+y/2)**(-2*n))/y; dy=y.diff(); gap=y.index.to_series().diff().dt.days
        r=-D.shift(1)*dy+.5*D.shift(1)**2*dy**2; r=r.where(gap<=7,0).fillna(0); q=jours(r.index,5,5)*.5; g=q*r-q.diff().abs().fillna(0)*F1
        print(s,' | '.join(f"{a}-{b} {g[a:b].mean()*25200:+.1f} pt S {sh(g[a:b]):+.2f}" for a,b in (('1962','1976'),('1977','1989'),('1990','2001'),('2002','2010'),('2011','2018'),('2019','2026')) if len(g[a:b])>500))
    print('-- autres échéances, même risque'); vT=xs('TLT')['2011':].std()
    for t in ('TLT','IEF','IEI','SHY','TIP','LQD','HYG','EMB'): l_=.5*vT/xs(t)['2011':].std(); g=fm(t,l_); print(f"{t} {l_:.1f}x : 2003-10 {sh(g['2003':'2010']):+.2f} | 2011-18 {sh(g['2011':'2018']):+.2f} | 2019-26 {sh(g['2019':]):+.2f} | robot {100*(m(add(g)['2011':])[0]-A0[0][0]):+.1f} perte {m(add(g)['2011':])[2]:.1%}",flush=True)
    g=fm('TLT',.5); print('par an',{int(k):round(100*v,1) for k,v in g['2003':].groupby(g['2003':].index.year).sum().items()}); e_=(1+g['2003':]).cumprod(); print('seule : %.1f pt/an, perte max %.0f %%, mois gagnants %.0f %%, t = %.1f'%(g['2003':].mean()*25200,100*(e_/e_.cummax()-1).min(),100*(g['2003':].resample('ME').sum()>0).mean(),g['2003':].mean()/g['2003':].std()*len(g['2003':])**.5))
    for f in (3,5): print('frais x',f,f"{100*(m(add(fm('TLT',.5,5,5,f))['2011':])[0]-A0[0][0]):+.1f}")
    for lev in (.25,.5,.75,1.): x=add(fm('TLT',lev)); print(f"taille {lev:.0%} : {f_(x['2011':]) if 'f_' in globals() else m(x['2011':])}")
    print('-- Alpaca : marge bloquée'); w=jours(I,5,5).shift(-1).fillna(0)
    for nm,g,w_ in (('TLT 50 %, marge 50 %',fm('TLT',.5),w.abs()*.25),('TLT 50 %, prêt de titres 1 %/an en plus à la vente',fm('TLT',.5)-(w.shift(1)<0)*.5*.01/252,w.abs()*.25),('achat seulement, 5 dernières',fm('TLT',.5,5,0),(w>0)*.25),('IEF 100 %, marge 50 %',fm('IEF',1.),w.abs()*.5)):
        x=J2(b=(bon[0]+g.reindex(bon[0].index).fillna(0),bon[1]+w_.reindex(bon[1].index).fillna(0))); q=[m(x[p:k]) for p,k in (('2011','2026'),('2011','2018'),('2019','2026'))]; print(f"{nm:52s} {q[0][0]:+.1%} ({' '.join('%+.1f'%(100*(q[k][0]-A0[k][0])) for k in range(3))}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} | 2007-10 {m(x['2007':'2010'])[0]:+.1%} {m(x['2007':'2010'])[2]:.1%}",flush=True)
    print('-- combinaisons IBKR'); g2=roc((189,252)).fillna(0); au=adj('TLT',.5,5,5); fut=(bon[0],bon[1]*0); rng=np.random.default_rng(7)
    def rejoue(x,N=2000,L_=21):
        v=x['2011':].to_numpy(); n=len(v); k=n//L_+1; out=[]
        for _ in range(N): j=(rng.integers(0,n,k)[:,None]+np.arange(L_)).ravel()[:n]%n; e=np.cumprod(1+v[j]); out.append((e/np.maximum.accumulate(e)-1).min())
        return np.percentile(out,[50,5])
    for n,g,b_ in (('référence Alpaca',g2*0,bon),('Nasdaq futures + 2 ans',g2,fut),('Nasdaq futures + fin de mois 50 %',fm('TLT',.5),fut),('Nasdaq futures + 2 ans + fin de mois 30 %',g2+fm('TLT',.3),fut),('Nasdaq futures + 2 ans + fin de mois 50 %',g2+fm('TLT',.5),fut),('   idem + adjudications 20 %',g2+fm('TLT',.5)+au*.4,fut),('   idem, 2 ans à 2x',g2*2/3+fm('TLT',.5),fut)):
        y=add(g,b_); h=rejoue(y); print(f"{n:44s} {m(y['2011':])[0]:+.1%} perte {m(y['2011':])[2]:.1%} S {m(y['2011':])[1]:.2f} 5 pires {pires(y['2011':]).mean():.1%} | moitiés {m(y['2011':'2018'])[0]:+.1%} {m(y['2019':])[0]:+.1%} | 2007-10 {m(y['2007':'2010'])[0]:+.1%} {m(y['2007':'2010'])[2]:.1%} | rejouées {h[0]:.1%} {h[1]:.1%}",flush=True)
