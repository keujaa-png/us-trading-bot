"""Perf depuis 2011 avec le code en ligne le 30 déc. 2026 : zone via TQQQ/SQQQ au maximum permis (2x au plus), soir 1x via TQQQ, VIXY 10/20, marges réelles du compte.
2016-02 -> : vrais cours à la minute de TQQQ/SQQQ. Avant : signal S&P 500 (2011) puis CFD Nasdaq (2012-2015), corrigé de l'écart mesuré. Frais : 0,03 % par ordre sur l'ETF x3."""
from moteur import *
import moteur as M_, gzip
l=[x for x in open('/tmp/x3.log',encoding='utf8',errors='ignore').read().split('\n') if 'SERIES X3 ' in x][0]; X3=pd.read_csv(io.StringIO(gzip.decompress(base64.b64decode(l.split('SERIES X3 ')[1].strip())).decode()),index_col=0,parse_dates=True)
q1=X3.index[0]; vr=X3.reindex(I); rl=pd.Series(I>=q1,I)&vr.zx.notna()
def monter(cout=3e-4):
    """cout : par ordre, sur le montant acheté en ETF x3."""
    z=zone.copy(); jt=(zone!=0); z=z+jt*2e-4*.85-jt*(.85*2*cout+1.15e-4)/3; z=z.where(~rl,vr.zx/3-vr.nz*2*cout/3); return z
def jouer(zexpo=2.,sexpo=1.,vixy=VX,cout=3e-4,fb=5e-4,depuis='2011',z_on=True,s_on=True,det=False,b=None):
    r,mg=b or base('B0',cible(),frais=fb); r=r.reindex(i).fillna(0); mg=mg.reindex(i).ffill().fillna(.5); w=vixy.reindex(i).fillna(0).where(i>='2011-01-10',0); q=w.shift(1).fillna(0); tx=bil.reindex(i).fillna(0)
    E=(1-mg-.5*w).clip(lower=0); cap=.95*E*4; ez=np.minimum(zexpo,cap.shift(1).fillna(1.))*z_on; es=np.minimum(sexpo,cap)*s_on
    fl=ibs.where(~rl,vr.soir==1).astype(bool); g=gap.copy(); dg=(O.TQQQ/C.TQQQ.shift(1)-1)/3; g=g.where(~((I>='2010-03-01')&dg.notna()),dg.clip(-.1,.1)); g=g.where(~rl.shift(1).fillna(False).astype(bool),(vr.sx/3).shift(1))
    h=(es*fl.reindex(i)).shift(1).fillna(0); d=nuits.reindex(i); gz=ez*monter(cout).reindex(i).fillna(0); gs=h*(g.reindex(i).fillna(0)-2*cout/3)-h/3*(tx+.025/360*d); gv=q*(R.VIXY.reindex(i).fillna(0)-tx-.025/252)-w.diff().abs().fillna(0)*fb
    y=(r+gz+gs+gv)[depuis:]; return (y,pd.DataFrame(dict(base=r,zone=gz,soir=gs,vixy=gv,ez=ez,h=h))[depuis:]) if det else y
f=lambda x:f"{m(x)[0]:+.1%} S {m(x)[1]:.2f} perte {m(x)[2]:.1%}"
if __name__=="__main__":
    y,d=jouer(det=True); av=total(B0(),vixy=VX)['2011':]; sp=R.SPY[i]['2011':]
    print('contrôle zone par exposition, 2016-26 : vrais cours',f"{(vr.zx/3-vr.nz*2e-4)[rl].mean()*1e4:+.2f} pb/j",'| ancienne série',f"{zone[rl].mean()*1e4:+.2f} pb/j",'corr',round((vr.zx/3)[rl].corr(zone[rl]),3))
    for n,x in (('NOUVEAU',y),('avant (QQQ)',av),('S&P',sp)): print(f"{n:12s} 2011-26 {f(x)} | 2011-18 {f(x[:'2018'])} | 2019-26 {f(x['2019':])} | 2016-02-> {f(x['2016-02-02':])}")
    T=pd.DataFrame({'nouveau':Yr(y),'avant':Yr(av),'S&P':Yr(sp)}); T['ecart']=T.nouveau-T['S&P']; print(T.map(lambda v:f"{v*100:+.1f}").to_string()); print('par stratégie, points/an',{c:round(d[c].mean()*25200,1) for c in ('base','zone','soir','vixy')}); print('expo zone',d.ez.groupby(d.index.year).mean().round(2).to_dict())
    print('années > S&P',int((T.ecart>0).sum()),'/',len(T),'| perdantes',[int(a) for a in T.index[T.nouveau<0]]); mo=(1+y).groupby(y.index.to_period('M')).prod()-1; print('mois perdants',f"{(mo<0).mean():.0%}",'pire mois',mo.idxmin(),f"{mo.min():+.1%}",'pire jour',y.idxmin().date(),f"{y.min():+.1%}")
    e=(1+y).cumprod(); dd=e/e.cummax()-1; x=dd.copy()
    for _ in range(5): b_=x.idxmin(); a_=e[:b_].idxmax(); r_=dd[b_:][dd[b_:]>=-1e-9].index; r_=r_[0] if len(r_) else None; print('  baisse',a_.date(),'->',b_.date(),f"{x.min():.1%}",'récupérée',r_.date() if r_ is not None else 'non'); x[a_:(r_ or dd.index[-1])]=0
    for n,k in (('frais ETF moitié',dict(cout=1.5e-4)),('frais ETF x2',dict(cout=6e-4)),('frais ETF x3',dict(cout=9e-4)),('zone limitée à 1x',dict(zexpo=1.)),('sans zone',dict(z_on=False)),('sans soir',dict(s_on=False)),('sans VIXY',dict(vixy=VX*0))): print(f"{n:20s} {f(jouer(**k))}")
    rng=np.random.default_rng(1); a=y.to_numpy()
    for n,dec in (('tel quel',0),('moitié du gain',a.mean()/2)): s=rng.integers(0,len(a)-63,(4000,21)); u=np.stack([a[s+j]-dec for j in range(63)],2).reshape(4000,-1)[:,:1260]; c=np.cumprod(1+u,1); g=c[:,-1]**.2-1; w_=(c/np.maximum.accumulate(np.maximum(c,1),1)-1).min(1); print(f"5 ans, {n} : médiane {np.median(g):+.0%} [{np.quantile(g,.1):+.0%} ; {np.quantile(g,.9):+.0%}] | perte > 30 % : {(w_<-.3).mean():.0%} | années négatives {(np.prod(1+u[:,:252],1)<1).mean():.0%}")
