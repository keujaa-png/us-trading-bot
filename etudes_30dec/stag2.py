"""Trésor 2 ans : taille plafonnée quand les taux s'agitent (le contrat garde 3x tant que la poche bouge de moins de X % par an). Jugé sur 1966-85 (données reconstituées) ET sur 2011-26 (robot IBKR complet)."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import stag as Sg, pandas as pd, numpy as np
from classes import *
import deuxans as DA
sys.stdout=_o
def poc2(ex,fin,rf_,cap,t=3.,fr=1e-4):
    x=(1+ex.fillna(0)).cumprod(); s=sum(np.sign(x/x.shift(n)-1) for n in (189,252))/2*t; v=ex.rolling(63,min_periods=40).std()*252**.5*t
    if cap: s=s*(cap/v).clip(upper=1)
    s=s.where(fin).ffill().fillna(0); q=s.shift(1).fillna(0); return q*ex.fillna(0)-s.diff().abs().fillna(0)*fr-q.abs()*.0002/252*4
Sg.fin_=pd.Series(Sg.fin,Sg.I); B7=Sg.base(); fm_=pd.Series(I.to_period('M'),I); fi=(fm_!=fm_.shift(-1)); ex_=DA.ex.reindex(I)
v7=Sg.ex2.rolling(63).std()*252**.5*3; vn=ex_.rolling(63).std()*252**.5*3
print('agitation de la poche à 3x : 1966-78 %.1f %%, 1979-82 %.1f %% (max %.0f), 2011-21 %.1f %%, 2022-23 %.1f %%, 2024-26 %.1f %%'%tuple(100*z for z in (v7['1966':'1978'].mean(),v7['1979-10':'1982'].mean(),v7['1979':'1982'].max(),vn['2011':'2021'].mean(),vn['2022':'2023'].mean(),vn['2024':].mean())))
ref=poc2(ex_,fi,None,None); print('écart avec la poche du robot (0 attendu)',round(float((ref-g2)['2011':].abs().max()),6))
for cap in (None,.10,.08,.06,.05,.04):
    a=poc2(Sg.ex2,Sg.fin_,None,cap); N=B7+a; z=add(base_ib-g2+poc2(ex_,fi,None,cap)+g0,fut); q=[Sg.m(N[p:k]) for p,k in (('1966','1982'),('1977','1981'),('1968','1985'))]
    print(f"plafond {cap or 'aucun'}: 1966-82 {q[0][0]:+.1%} perte {q[0][2]:.0%} S {q[0][1]:.2f} | 1977-81 {q[1][0]:+.1%} perte {q[1][2]:.0%} | 1981 {(1+N['1981']).prod()-1:+.0%} 1982 {(1+N['1982']).prod()-1:+.0%} || robot IBKR 2011-26 {m(z['2011':])[0]:+.1%} perte {m(z['2011':])[2]:.1%} S {m(z['2011':])[1]:.2f} | 2011-18 {m(z['2011':'2018'])[0]:+.1%} 2019-26 {m(z['2019':])[0]:+.1%} | 2022 {(1+z['2022']).prod()-1:+.0%} | 2007-10 {m(z['2007':'2010'])[2]:.1%}")
e=(1+B7+poc2(Sg.ex2,Sg.fin_,None,None)).cumprod(); d=e/e.cummax()-1; j=d.idxmin(); print('pire perte 1966-85 : creux',j.date(),'depuis',e[:j].idxmax().date())
# poche de matières premières en tendance (AQR, vrais contrats, mensuel) ajoutée au noyau
x=pd.read_excel('/tmp/stag/aqr.xlsx',sheet_name=0,header=None); h=[i for i in range(40) if 'Excess return of equal-weight' in str(x.iloc[i,1])][0]; c=pd.Series(pd.to_numeric(x.iloc[h+1:,1],errors='coerce').values,pd.to_datetime(x.iloc[h+1:,0]).dt.to_period('M')).dropna()
tr=((1+c).rolling(12).apply(np.prod,raw=True)>1).astype(float); w=(.05/(c.rolling(36).std()*12**.5)).clip(upper=1.5); p=(tr*w).shift(1)*c-.01/12*(tr*w).shift(1); M=lambda s:(1+s).groupby(s.index.to_period('M')).prod()-1; n0=M(B7+poc2(Sg.ex2,Sg.fin_,None,.06)); mm_=lambda s:(((1+s).prod())**(12/len(s))-1,((1+s).cumprod()/(1+s).cumprod().cummax()-1).min())
for a,b_ in (('1966','1982'),('1973','1974'),('1977','1981'),('1983','1999'),('2011','2024')): u=n0[a:b_]; v=(n0+p.reindex(n0.index).fillna(0))[a:b_]; print(f"{a}-{b_} noyau {mm_(u)[0]:+.1%} (perte mensuelle {mm_(u)[1]:.0%}) avec matières en tendance {mm_(v)[0]:+.1%} ({mm_(v)[1]:.0%})")
an=(1+N0['2011':]).groupby(N0['2011':].index.year).prod()-1; print('robot complet 2021, 2022, 2023 :',[f"{an[k]:+.0%}" for k in (2021,2022,2023)])
