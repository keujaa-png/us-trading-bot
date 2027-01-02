import pandas as pd, io
T=pd.read_html('/tmp/nuit/wiki.html')
for i,t in enumerate(T): print(i,t.shape,list(t.columns)[:10])
c=T[0]; print(c.head(3)); 
ch=[t for t in T if t.shape[1]>=6 and 'Added' in str(t.columns)]
if ch: print(ch[0].head(5)); print(ch[0].tail(5)); ch[0].to_pickle('data/changes.pkl')
c.to_pickle('data/current.pkl')
