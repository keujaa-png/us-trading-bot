from outils import *
# I3 : SPY dedans / dehors (diagnostic, pas un essai)
src=open('v1_inities.py').read(); 
X=pd.read_parquet(B+'inities.parquet'); X=X[(X.fd-X.td).dt.days.between(0,60)]; Xd=X[X.rel.fillna('').str.contains('Officer|Director')]; fin=Xd.fd.max()
i=src.index('def rapport'); j=src.index("rt=rapport"); exec(src[i:j])
rt=rapport(Xd); mo=rt.rolling(36,min_periods=30).mean(); sg=(rt>mo).astype(float).where(mo.notna()&rt.notna(),0).reindex(I).ffill().fillna(0)
spy=prix(['SPY']).SPY.pct_change(fill_method=None)-CASH
for a,b in (('2009','2010'),('2011','2018'),('2019','2026')):
    x=spy[a:b]; m=sg.shift(1)[a:b]>0; print('I3',a,b,'dedans %.1f %%/an (Sharpe %.2f, %.0f %% du temps) dehors %.1f (%.2f)'%(252*100*x[m].mean(),sharpe(x[m]),100*m.mean(),252*100*x[~m].mean(),sharpe(x[~m])))
# couverture des prix : titres U1 et liste large
print('S&P 500 : part des membres avec prix',{y:round(float(np.nanmean(PART1[I.year==y])),2) for y in (2008,2011,2014,2018,2022,2026)})
print('liste large : sigles',len(TT),'avec prix',len(T))
