"""Quatrième tour. (1) Gaz et pétrole, vrais contrats NYMEX 1 à 4 (EIA, depuis les années 90) : vendre le 1er contrat, acheter le 4e, en permanence. Années 1994-2009 jamais vues dans l'étude.
(2) Trésor, fin de mois : acheter TLT les 5 dernières séances du mois, vendre les 5 premières (règle connue), 50 %. (3) Combinaisons finales et histoires rejouées."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from futures3 import *
import xlrd
sys.stdout=_o
def ga(t): w=pd.Series(t,I).where(P.UNL.notna(),0); return w.shift(1).fillna(0)*(RP.UNL-RP.UNG).fillna(0)-2*w*F3/21
def eia(k):
    b=xlrd.open_workbook(f'/tmp/fut/eia/{k}.xls'); s=b.sheet_by_name('Data 1'); d,v=[],[]
    for i in range(3,s.nrows):
        a,c=s.cell_value(i,0),s.cell_value(i,1)
        if a!='' and c!='': d.append(xlrd.xldate_as_datetime(a,b.datemode)); v.append(float(c))
    return pd.Series(v,pd.DatetimeIndex(d)).sort_index()
def courbe(p,regle):
    c=pd.concat({i:eia(f'{p}{i}') for i in (1,2,3,4)},axis=1).dropna(); c=c[(c>0).all(axis=1)]; idx=c.index; bd=pd.bdate_range(idx[0]-pd.Timedelta(days=40),idx[-1]+pd.Timedelta(days=40)); bd=bd.union(idx); exp=set()
    for per in pd.period_range(idx[0],idx[-1],freq='M'):
        q=[x for x in idx if x.to_period('M')==per] if False else idx[(idx.year==per.year)&(idx.month==per.month)]
        if len(q)<10: continue
        if regle=='gaz': exp.add(q[-3])                                   # 3 séances avant le 1er du mois de livraison
        else: d25=pd.Timestamp(per.year,per.month,25); d25=d25 if d25.weekday()<5 else idx[idx<d25][-1]; b=idx[idx<d25]; exp.add(b[-3])      # 3 séances avant le 25
    saut=pd.Series([x in exp for x in idx],idx).shift(1).fillna(False).astype(bool); r1=(c[1]/c[1].shift(1)-1).where(~saut,c[1]/c[2].shift(1)-1); r4=(c[4]/c[4].shift(1)-1).where(~saut,c[3]/c[4].shift(1)-1); return r1,r4,c,saut
def finmois(t,lev,a,b,f=1):
    mo=pd.Series(I.to_period('M'),I); rang=pd.Series(1,I).groupby(mo.to_numpy()).cumsum(); reste=pd.Series(1,I)[::-1].groupby(mo.to_numpy()[::-1]).cumsum()[::-1]; jour=(reste<=a).astype(float)-(rang<=b).astype(float)      # jour visé = séance t ; décidé la veille
    return poc((jour.shift(-1).fillna(0))*lev,t,F1*f).fillna(0)
if __name__=="__main__":
    for p,rg,nm in (('RNGC','gaz','Gaz'),('RCLC','pet','Pétrole')):
        r1,r4,c,saut=courbe(p,rg); d=(r4-r1).fillna(0)*.2-.4*F3/21; print(nm,c.index[0].date(),c.index[-1].date(),'coût annuel du 1er contrat %.0f %%, du 4e %.0f %%'%(r1.mean()*25200,r4.mean()*25200)); d=d.clip(-.2,.2)
        for a,b in (('1990','1999'),('2000','2009'),('1994','2009'),('2010','2017'),('2018','2026')):
            s=d[a:b]; e_=(1+s).cumprod(); print(f"   {a}-{b}: {s.mean()*25200:+.1f} pt/an à 20 % | Sharpe {sh(s):+.2f} | perte {(e_/e_.cummax()-1).min():.0%} | pire jour {s.min():.1%} | pire semaine {s.rolling(5).sum().min():.1%}")
        if rg=='gaz': j=pd.concat([d,ga(.2)],axis=1).dropna()['2010':'2023']; print('   contrôle ETF contre vrais contrats, corrélation 2010-23 %.2f'%j.corr().iloc[0,1])
        print('   par an',{int(k):round(100*v,1) for k,v in d.groupby(d.index.year).sum().items()})
    print('-- Trésor fin de mois')
    for a,b in ((5,5),(3,3),(4,4),(7,7),(5,0),(0,5)): g=finmois('TLT',.5,a,b); x=m(add(g)['2011':]); x2_=m(add(finmois('TLT',.5,a,b,2))['2011':]); print(f"achat {a} dernières, vente {b} premières : S 2002-10 {sh(g['2002-09':'2010']):+.2f} | 2011-18 {sh(g['2011':'2018']):+.2f} | 2019-26 {sh(g['2019':]):+.2f} | robot {100*(x[0]-A0[0][0]):+.1f} perte {x[2]:.1%} frais x2 {100*(x2_[0]-A0[0][0]):+.1f}",flush=True)
    g2=roc((189,252)).fillna(0); gz=ga(.2).fillna(0); au=adj('TLT',.5,5,5); fm=finmois('TLT',.5,5,5); print('corrélations',pd.concat({'2 ans':g2,'gaz':gz,'adjud':au,'fin mois':fm},axis=1)['2011':].corr().round(2).to_dict())
    print('-- combinaisons, Alpaca impossible, IBKR avec Nasdaq en futures'); fut=(bon[0],bon[1]*0)
    for n,g in (('Nasdaq futures seul',g2*0),('+ 2 ans',g2),('+ 2 ans + adjudications',g2+au),('+ 2 ans + gaz',g2+gz),('+ 2 ans + adjudications + gaz',g2+au+gz),('+ 2 ans + adjudications + fin de mois',g2+au+fm),('tout',g2+au+gz+fm)):
        y=add(g,fut); print(f"{n:40s} {f(y['2011':])} | 5 pires {pires(y['2011':]).mean():.1%} | moitiés {m(y['2011':'2018'])[0]:+.1%} {m(y['2019':])[0]:+.1%} | 2007-10 {m(y['2007':'2010'])[0]:+.1%} perte {m(y['2007':'2010'])[2]:.1%}",flush=True)
