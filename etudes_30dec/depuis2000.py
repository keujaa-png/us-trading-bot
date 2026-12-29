import sys; sys.path.insert(0,'/tmp/etudes2')
from vixy_fort import *
import backtest_combine as bc, base_strategy as bs, yfinance as yf
u=sorted(set(bs.SIGNAL_TICKERS+bs.HOLDABLE)); d0=yf.download(u+["GC=F","^IRX","VFITX","VFISX","^NDX"],start="1998-12-01",end="2016-12-31",auto_adjust=True,progress=False); C,O=d0.Close.copy(),d0.Open.copy()
ok=C.SPY.notna()&C.XLK.notna(); C,O=C[ok],O[ok]; tx=C["^IRX"].ffill()/100/252
def colle(x,ret):                                   # prolonge x vers le passé avec les rendements d'un remplaçant
    r=C[x].pct_change(); r=r.where(r.notna(),ret).fillna(0); p=(1+r).cumprod(); f=C[x].last_valid_index(); vieux=C[x].isna(); C[x]=p/p[f]*C.at[f,x]; O[x]=O[x].where(~vieux&O[x].notna(),C[x].shift(1)).fillna(C[x])
colle("QQQ",C["^NDX"].pct_change()); colle("IEF",C.VFITX.pct_change()); colle("SHY",C.VFISX.pct_change()); colle("GLD",C["GC=F"].ffill().pct_change().fillna(0)); colle("BIL",tx)
for x,y in (("SPY","SSO"),("QQQ","QLD")):
    v=C[y].isna(); g=O[x]/C[x].shift(1)-1; colle(y,2*C[x].pct_change()-tx-.009/252); O.loc[v,y]=(C[y].shift(1)*(1+2*g))[v].fillna(C[y][v])
C,O=C[u].ffill(),O[u].ffill(); print('manquants',int(C.isna().sum().sum()),C.index[0].date()); vieux=bc.robot(C,O)
Y=lambda x:(1+x).groupby(x.index.year).prod()-1
co=vieux.index.intersection(k.base.index); print('contrôle base, reconstituée / utilisée jusqu\'ici',f"corr {vieux[co].corr(k.base[co]):.3f}"); print(pd.DataFrame({'recons':Y(vieux['2007':'2016']),'orig':Y(k.base['2007':'2016'])}).map(lambda v:f"{v:+.1%}").T.to_string())
q=yf.download("QQQ",start="1999-03-10",auto_adjust=True,progress=False,multi_level_index=False); s_=((q.Close-q.Low)/(q.High-q.Low))<.2; jj=pd.Series(q.index,q.index).diff().dt.days; txa=yf.download("^IRX",start="1999-01-01",progress=False,multi_level_index=False).Close.reindex(q.index).ffill()/100/252
so0=(q.Open/q.Close.shift(1)-1-.025/360*jj-txa-2e-4).where(s_.shift(1).fillna(False).astype(bool),0)
c0=pd.Timestamp('2006-08-01'); av=vieux[(vieux.index>='2000-01-01')&(vieux.index<c0)]; T0=pd.DataFrame({'base':av,'zone':0.,'soir':.95*so0.reindex(av.index).fillna(0),'vixy':0.})
w=w0.shift(1).fillna(0); wz=.95*(1-2*w); ws=.95*(1-2*w.shift(1).fillna(0)); T1=pd.DataFrame({'base':base,'zone':wz*zone,'soir':ws*so,'vixy':k.ajout(w0,vix,5e-4)})[c0:]; T1=T1[T1.index<='2026-12-29']
T=pd.concat([T0,T1]); T['tout']=T[['base','zone','soir','vixy']].sum(axis=1); spy=yf.download("SPY",start="1999-12-01",auto_adjust=True,progress=False,multi_level_index=False).Close.pct_change().reindex(T.index); T['spy']=spy
print('du',T.index[0].date(),'au',T.index[-1].date(),'jours',len(T),'S&P manquants',spy.isna().sum()); T.to_pickle('/tmp/etudes2/T2000.pkl')
y=pd.DataFrame({c:Y(T[c]) for c in ('tout','spy','base','zone','soir','vixy')}); y.insert(2,'ecart',y.tout-y.spy); print(y.map(lambda v:f"{v*100:+.1f}").to_string())
f=lambda x:f"{m(x)[0]:+.1%}/an S {m(x)[1]:.2f} perte {m(x)[2]:.1%} 100$ -> {100*(1+x).prod():,.0f}"
for a0,b0 in (('2000','2026'),('2000','2007'),('2008','2011'),('2000','2010'),('2012','2016'),('2008','2016'),('2017','2026'),('2011','2026')): print(a0,b0,'| robots',f(T.tout[a0:b0]),'| S&P',f(T.spy[a0:b0]))
print('années perdantes robots',[int(a) for a in y.index[y.tout<0]],'S&P',[int(a) for a in y.index[y.spy<0]],'années devant S&P',(y.tout>y.spy).sum(),'/',len(y))
