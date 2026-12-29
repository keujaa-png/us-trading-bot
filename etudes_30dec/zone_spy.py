import os,sys; os.environ.setdefault("ALPACA_API_KEY","x"); os.environ.setdefault("ALPACA_SECRET_KEY","x"); sys.path[:0]=['/tmp/etude','/tmp']
import pandas as pd,numpy as np,yfinance as yf,backtest_zone as z
raw=pd.read_csv('/home/claude/telecharge/kaggle_spy/1_min_SPY_2008-2021.csv'); k=raw.groupby('date').close.agg(['min','max']); print('minutes en double avec prix différents',(k['max']/k['min']-1>1e-4).sum(),'sur',len(k))
d=pd.read_pickle('/tmp/etudes2/spy1.pkl').set_index('t'); m=d.index.hour*60+d.index.minute-450; d=d.assign(jour=d.index.date,minute=m)[(m>=0)&(m<390)]
tous={j:g.set_index('minute') for j,g in d.groupby('jour')}; cles=sorted(tous); prec={j:float(tous[i].close.iloc[-1]) for i,j in zip(cles,cles[1:])}
ok=[j for j in cles if j in prec and len(tous[j])>330]; O,C,V=[],[],[]
for j in ok:
    g=tous[j].reindex(range(390)); v=g.volume.fillna(0); tp=((g.high+g.low+g.close)/3).fillna(0); O.append(float(tous[j].open.iloc[0])); C.append(g.close.ffill().bfill().to_numpy()); V.append(((tp*v).cumsum()/v.cumsum().replace(0,np.nan)).ffill().bfill().to_numpy())
O,C,V=np.array(O),np.array(C),np.array(V); pv=np.array([prec[j] for j in ok]); i=pd.to_datetime(ok)
y=yf.download("SPY",start="2008-01-01",end="2021-05-10",auto_adjust=False,progress=False,multi_level_index=False).reindex(i)
e1=(O/y.Open-1).abs(); e2=(C[:,-1]/y.Close-1).abs(); print(f"séances {len(ok)} du {ok[0]} au {ok[-1]} | écart avec Yahoo : ouverture médiane {e1.median():.3%}, >0,3% {(e1>.003).sum()} j ; clôture médiane {e2.median():.3%}, >0,3% {(e2>.003).sum()} j ; manquants {y.Close.isna().sum()}")
mauvais=(e2>.01).to_numpy()|(e1>.01).to_numpy(); print('jours à écart > 1 %',[str(x.date()) for x in i[mauvais]][:10])
r,nb,g=z.simuler(ok,O,C,V,pv); r2=z.simuler(ok,O,C,V,pv,frais=2*z.FRAIS)[0]; an=lambda x:{int(a):f"{b:+.1%}" for a,b in ((1+x).groupby(x.index.year).prod()-1).items()}
print('SPY zone',an(r)); print('trades/an',nb/len(r)*252,'gagnants',(g>0).mean())
import base64,zlib,io
def lire(f):
    l=[x for x in open(f,encoding='utf8',errors='ignore').read().split('\n') if 'SERIES H4s' in x][0]
    return pd.read_csv(io.StringIO(zlib.decompressobj(31).decompress(base64.b64decode(l.split('SERIES ')[1].strip())).decode()),index_col=0,parse_dates=True)
a=lire('/tmp/avant.log').zone; b=lire('/tmp/trois.log').zone; q=pd.concat([a[a.index<b.index[0]],b]); print('QQQ zone',an(q))
c=r.index.intersection(q.index); print('communs',len(c),'corr',round(r[c].corr(q[c]),2)); 
for p,(x0,x1) in {'2008-2011':('2008','2011'),'2012-2016':('2012','2016'),'2017-2021':('2017','2021')}.items():
    z.ligne('SPY '+p,r[x0:x1]); z.ligne('  frais x2',r2[x0:x1]); 
    if p!='2008-2011': z.ligne('QQQ '+p,q[x0:x1][:r.index[-1]])
r.rename('zone').to_pickle('/tmp/etudes2/zspy.pkl')
