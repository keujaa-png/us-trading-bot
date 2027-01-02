import sys; sys.path.insert(0,'/tmp/nuit/kit'); from juge import *
import glob
for f in('g17','g17_acheteur'):
    g=pd.read_pickle(f'/tmp/nuit/agents/options/data/{f}.pkl'); g=(g.iloc[:,0] if hasattr(g,'columns') else g).reindex(I).fillna(0)
    print(f,' | '.join('%s-%s %+.1f pts S %.2f'%(a,b,100*g[a:b].mean()*252,sharpe(g[a:b])) for a,b in(('2004','2010'),('2011','2018'),('2019','2022'),('2023','2026'))),{y:round(100*g[str(y)].sum(),1) for y in range(2017,2027)},'recul max seul %.1f'%(100*((1+g).cumprod()/(1+g).cumprod().cummax()-1).min()))
    juger('VERIF '+f,lambda k:g-(k-1)*0); juger('VERIF '+f+' demi-taille',lambda k:g/2)
