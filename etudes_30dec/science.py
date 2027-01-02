"""Recherche académique, version IBKR (2 janv. 2027). Règles écrites AVANT les résultats. Référence : futures Nasdaq + Trésor 2 ans 3x + fin de mois 30 %.
A. Rééquilibrage des fonds 60/40 (Harvey, Mazzoleni, Melone, NBER 2025, échantillon 1997-mars 2023) : S&P contre Trésor 10 ans. Vrai hors échantillon : avril 2023 - déc. 2026.
B. Fin de mois sur les obligations d'État étrangères, même règle que le Trésor US (5 dernières +, 5 premières -), jamais regardé avant : vrai hors échantillon géographique.
C. Veille de Fed et veille de jour férié, S&P. D. Retour à la moyenne sur 5 jours entre indices US. E. ETF à levier remplacés par des futures (frais).
RETENUE si +1 point/an, gain sur les deux moitiés, perte max pas pire de plus de 0,5 point, gain avec frais doublés, Sharpe propre > 0,2 sur chaque moitié."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures5 import *
import nouvelles as NV
sys.stdout=_o
g2=roc((189,252)).fillna(0); f30=fm('TLT',.3); fut=(bon[0],bon[1]*0); base_ib=g2+f30; IB=add(base_ib,fut); B0=[m(IB[p:q]) for p,q in (('2011','2026'),('2011','2018'),('2019','2026'))]
es,t10=R.SPY-cash,(R.IEF-cash).fillna(0)
DEL=[i/1000 for i in range(0,26)]
def seuil():
    r1,r2=R.SPY.fillna(0).to_numpy(),R.IEF.fillna(R.SHY).fillna(0).to_numpy(); out=np.zeros(len(I)); 
    for dl in DEL:
        w=.6
        for t in range(len(I)):
            w=w*(1+r1[t])/(w*(1+r1[t])+(1-w)*(1+r2[t])); d_=w-.6; out[t]+=d_/len(DEL)
            if abs(d_)>dl: w=.6
    return pd.Series(out,I)
def calend():
    r1,r2=R.SPY.fillna(0).to_numpy(),R.IEF.fillna(R.SHY).fillna(0).to_numpy(); f_=fin.to_numpy(); w=.6; o=[]
    for t in range(len(I)):
        w=w*(1+r1[t])/(w*(1+r1[t])+(1-w)*(1+r2[t])); o.append(w-.6)
        if f_[t]: w=.6
    return pd.Series(o,I)
S1,S2=seuil(),calend(); mo=pd.Series(I.to_period('M'),I).to_numpy(); un=pd.Series(1,I); rang=un.groupby(mo).cumsum(); reste=un[::-1].groupby(mo[::-1]).cumsum()[::-1]
def poids_cal():      # position tenue pendant la séance t
    p=pd.Series(0.,I); der=(reste<=5); p[der]=-np.sign(S2.shift(1))[der]; pr=(rang==1); p[pr]=np.sign(S2.shift(4))[pr]; return p
def reeq(k=1.,quoi='deux',f=1,maxi=3.,jambe='deux'):
    a=(-S1.shift(1)/.015).fillna(0); b=poids_cal().fillna(0); w=((a+b)/2 if quoi=='deux' else a if quoi=='seuil' else b).clip(-maxi,maxi)*k
    r=(es if jambe!='oblig' else 0*es)-(t10 if jambe!='actions' else 0*t10); return (w*r.fillna(0)-w.diff().abs().fillna(0)*2*F1*f).fillna(0)
def l2(n,g,gx2=None,ref=None,avant=True):
    g=g.fillna(0); s=g['2011':]; x=add(base_ib+g,fut); q=[m(x[p:k]) for p,k in (('2011','2026'),('2011','2018'),('2019','2026'))]; d=[100*(q[k][0]-B0[k][0]) for k in range(3)]; e_=(1+s).cumprod(); S_=(sh(s[:'2018']),sh(s['2019':])); h=g[:'2010']; h=h[h.ne(0).cumsum()>0]; f2=100*(m(add(base_ib+gx2.fillna(0),fut)['2011':])[0]-B0[0][0]) if gx2 is not None else float('nan')
    print(f"{n:54s} seule {s.mean()*25200:+.1f} pt S {sh(s):+.2f} [{S_[0]:+.2f} {S_[1]:+.2f}] avant 2011 {sh(h) if len(h)>250 else float('nan'):+.2f} perte {(e_/e_.cummax()-1).min():.0%} | robot {q[0][0]:+.1%} ({d[0]:+.1f} ; {d[1]:+.1f} {d[2]:+.1f}) perte {q[0][2]:.1%} S {q[0][1]:.2f} 5 pires {pires(x['2011':]).mean():.1%} 2007-10 {m(x['2007':'2010'])[2]:.1%} frais x2 {f2:+.1f} {'<<< RETENUE' if d[0]>=1 and d[1]>0 and d[2]>0 and min(S_)>.2 and 100*(q[0][2]-B0[0][2])>=-.5 and not f2<=0 else ''}",flush=True); return x
if __name__=="__main__":
    print('référence IBKR',f(IB['2011':]),'moitiés %.1f %% %.1f %%'%(100*B0[1][0],100*B0[2][0]),'2007-10 perte %.1f %%'%(100*m(IB['2007':'2010'])[2]))
    print('-- A. rééquilibrage'); g=reeq()
    for a,b in (('2002-08','2010'),('2011','2018'),('2019','2023-03-17'),('2023-03-18','2026')): print(f"   {a} -> {b} : deux {sh(reeq()[a:b]):+.2f} seuil {sh(reeq(quoi='seuil')[a:b]):+.2f} calendrier {sh(reeq(quoi='cal')[a:b]):+.2f} | actions seules {sh(reeq(jambe='actions')[a:b]):+.2f} obligations seules {sh(reeq(jambe='oblig')[a:b]):+.2f}",flush=True)
    for k in (.25,.5,1.): l2(f'les deux signaux, taille {k:g}',reeq(k),reeq(k,f=2))
    for q in ('seuil','cal'): l2(f'{q}, taille 0,5',reeq(.5,q),reeq(.5,q,2))
    l2('les deux, taille 0,5, plafond 1',reeq(.5,maxi=1.),reeq(.5,f=2,maxi=1.)); l2('les deux, obligations seules, 0,5',reeq(.5,jambe='oblig'),reeq(.5,f=2,jambe='oblig')); l2('les deux, actions seules, 0,5',reeq(.5,jambe='actions'),reeq(.5,f=2,jambe='actions'))
    print('   corrélation avec le robot %.2f, avec la fin de mois %.2f'%(g['2011':].corr(IB['2011':]),g['2011':].corr(f30['2011':]))); print('   par an',{int(k):round(50*v,1) for k,v in g['2003':].groupby(g['2003':].index.year).sum().items()})
    print('-- B. fin de mois à l étranger (calendrier local, devise locale)'); EU=pd.read_pickle('/tmp/fut/euro.pkl')
    for t in EU.columns:
        x=EU[t].dropna()
        if len(x)<1500: continue
        r=x.pct_change(); r=r.where(r.abs()<.08,0).fillna(0); q=jours(x.index,5,5)*1.; g_=(q-q.mean())*r; h=q*r-q.diff().abs().fillna(0)*F1; lo=(q>0)*r; n_=len(h)
        print(f"   {t:9s} depuis {x.index[0].date()} : S {sh(h):+.2f} t {h.mean()/h.std()*n_**.5:+.1f} | avant 2018 {sh(h[:'2017']):+.2f} après {sh(h['2018':]):+.2f} | achat seul {sh(lo):+.2f} | vol {r.std()*252**.5:.0%}")
    print('-- C. Fed et jours fériés'); F_=pd.Series(0.,I); [F_.__setitem__(d_,1.) for d_ in NV.fomc if d_ in I]; pf=(F_).clip(0,1); l2('S&P la séance de la Fed (veille à clôture), 50 %',(.5*pf*es-pf*F1).fillna(0)); pv=F_.shift(-1).fillna(0); l2('S&P la veille de la Fed, 50 %',(.5*pv*es-pv*F1).fillna(0))
    saut=pd.Series(I,I).shift(-1)-pd.Series(I,I); bd=pd.Series([np.busday_count(a.date(),b.date()) if b==b else 1 for a,b in zip(I,pd.Series(I).shift(-1))],I); l2('S&P la veille d un jour férié, 100 %',((bd>1)*es-(bd>1)*2*F1).fillna(0))
    print('-- D. indices US entre eux, 5 jours'); tt=[x for x in ('QQQ','SPY','IWM','DIA') if x in R]; r5=sum(R[x].shift(k).fillna(0) for k in range(0) for x in tt) if False else pd.DataFrame({x:R[x].rolling(5).sum() for x in tt}); z=-(r5.sub(r5.mean(axis=1),axis=0)); w=(z.div(z.abs().sum(axis=1),axis=0)).fillna(0)*.5; gg=(w.shift(1)*pd.DataFrame({x:R[x] for x in tt})).sum(axis=1)-w.diff().abs().sum(axis=1)*F1; l2('retour à la moyenne entre indices',gg)
