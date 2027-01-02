"""Vérification hors échantillon, aucun réglage : la même bascule sur 1975-2026 en données mensuelles (pays de Ken French, en dollars ; secteurs US de Ken French). Dual Momentum seul : 3 plus forts sur 3, 6 et 12 mois, sinon cash. Frais 0,1 % par changement."""
import pandas as pd,numpy as np,glob,re,os,warnings; warnings.filterwarnings('ignore')
def dat(f):
    o={}
    for l in open(f,encoding='latin1').read().split('\n'):
        q=l.split()
        if len(q)<2 or not re.match(r'^(19|20)\d{4}$',q[0]):
            if o: break
            continue
        o[pd.Period(q[0],'M')]=float(q[1])
    s=pd.Series(o); return s.where(s>-99)/100
def csv(f):
    L=open(f,encoding='latin1').read().split('\n'); i=[k for k,l in enumerate(L) if l.startswith(',')][0]; o={}
    for l in L[i+1:]:
        q=l.split(',')
        if not re.match(r'^\s*\d{6}\s*$',q[0]): break
        o[pd.Period(q[0].strip(),'M')]=[float(x) for x in q[1:]]
    d=pd.DataFrame(o,index=[x.strip() for x in L[i].split(',')][1:]).T; return d.where(d>-99)/100
D='/tmp/pays/d_F-F_International_Countries/'; P=pd.DataFrame({n:dat(D+n+'.Dat') for n in ('Japan','Germany','UK','France','HongKong','Austrlia','Canada','Swtzrlnd','Spain','Italy','Nethrlnd','Sweden','Singapor')})
i=csv('/tmp/pays/d_12_Industry_Portfolios_CSV/12_Industry_Portfolios.csv'); f=csv('/tmp/pays/d_F-F_Research_Data_Factors_CSV/F-F_Research_Data_Factors.csv'); U=pd.DataFrame({'XLK':i.BusEq,'XLF':i.Money,'XLV':i.Hlth,'XLE':i.Enrgy,'XLI':i.Manuf,'XLP':i.NoDur,'XLU':i.Utils,'XLY':(i.Durbl+i.Shops)/2,'XLB':i.Chems})
K=P.index[P.Japan.notna()]; K=K[K>=pd.Period('1975-01','M')]; fin=K[-1]; P,U,rf=P.reindex(K),U.reindex(K),f.RF.reindex(K); us=(f['Mkt-RF']+f.RF).reindex(K); monde=.45*P.Japan+.55*P[['UK','Germany','France','Swtzrlnd','Nethrlnd']].mean(axis=1)
X=pd.concat([U,P],axis=1); cum=lambda s,n:(1+s).rolling(n).apply(np.prod,raw=True)-1; sc=sum(cum(X,n) for n in (3,6,12))/3; sr=sum(cum(rf,n) for n in (3,6,12))/3; R=X.fillna(0)
def dm(noms):
    x=sc[noms]; w=((x.where(x.gt(sr,axis=0)).rank(axis=1,ascending=False)<=3).astype(float)/3).reindex(columns=X.columns).fillna(0); return w
def perf(w):
    h=w.shift(1).fillna(0); return (h*R).sum(axis=1)+(1-h.sum(axis=1))*rf-w.diff().abs().sum(axis=1).fillna(0)*.001
m=lambda s:((1+s).prod()**(12/len(s))-1,((1+s).cumprod()/(1+s).cumprod().cummax()-1).min(),(s-rf.reindex(s.index)).mean()/s.std()*12**.5)
wu,wt=dm(list(U)),dm(list(X)); S={'secteurs US seuls (aujourd hui)':wu,'secteurs + pays, toujours':wt}
for n in (12,36):
    s=(cum(monde,n)>cum(us,n)).astype(float).where(cum(monde,n).notna(),0); S[f'secteurs + pays si le monde bat les US sur {n} mois']=wt.mul(s,axis=0)+wu.mul(1-s,axis=0)
    print(f"monde devant sur {n} mois, part du temps :",{f'{a}-{b}':round(float(s[a:b].mean()),2) for a,b in (('1978','1989'),('1990','2002'),('2003','2010'),('2011',str(fin.year)))})
print('données jusqu\'à',fin); pe=(('1978','1989'),('1990','2002'),('2003','2010'),('2011',str(fin.year)),('1978',str(fin.year)))
print(f"{'':52s}"+' | '.join(f'{a}-{b}' for a,b in pe)); print(f"{'Bourse US':52s}"+' | '.join(f"{m(us[a:b])[0]:+.1%} p {m(us[a:b])[1]:.0%}" for a,b in pe)); print(f"{'Reste du monde':52s}"+' | '.join(f"{m(monde[a:b])[0]:+.1%} p {m(monde[a:b])[1]:.0%}" for a,b in pe))
for n,w in S.items(): g=perf(w); print(f"{n:52s}"+' | '.join(f"{m(g[a:b])[0]:+.1%} p {m(g[a:b])[1]:.0%} S {m(g[a:b])[2]:.2f}" for a,b in pe))
