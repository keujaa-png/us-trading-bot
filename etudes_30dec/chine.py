"""Chine : la bourse monte le jour et baisse la nuit (règle T+1 : on ne peut pas revendre le jour même, donc on brade à l'ouverture). Vrai sur les indices et les ETF. Gagnable avec un contrat à terme ? Vrais prix d'ouverture et de clôture des contrats de Shanghai (Sina, contrat principal) : gain du jour = clôture / ouverture, sans problème de changement d'échéance."""
import json,re,subprocess,pandas as pd,numpy as np
o={}
for s in ('IF0','IH0','IC0','IM0'):
    t=subprocess.run(['curl','-s','-m','40','-A','Mozilla/5.0','-e','https://finance.sina.com.cn/',f'https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_{s}=/InnerFuturesNewService.getDailyKLine?symbol={s}'],capture_output=True,text=True).stdout
    d=pd.DataFrame(json.loads(re.search(r'\((\[.*\])\)',t,re.S).group(1))); d.index=pd.to_datetime(d.d); d=d[['o','h','l','c','v']].astype(float); d=d[(d.o>0)&(d.c>0)]; o[s]=d
pd.to_pickle(o,'/tmp/fut/chine.pkl'); A=pd.read_pickle('/tmp/fut/asie.pkl'); sh=lambda x:x.mean()/x.std()*245**.5
for s,d in o.items():
    j=d.c/d.o-1; n=(d.o/d.c.shift(1)-1); print(s,len(d),str(d.index[0])[:10],str(d.index[-1])[:10],'volume médian',int(d.v.tail(250).median()),' | '.join(f"{a}-{b[2:]} jour {1e4*j[a:b].mean():+.1f} pb S {sh(j[a:b]):+.2f}, nuit {1e4*n[a:b].mean():+.1f}" for a,b in (('2010','2014'),('2015','2018'),('2019','2022'),('2023','2026')) if len(j[a:b])>200))
for s in ('510300.SS','510050.SS','000001.SS'):
    c,q=A['Close'][s].dropna(),A['Open'][s]; j=(c/q.reindex(c.index)-1); j=j[j.abs()<.12]; print(s,' | '.join(f"{a}-{b[2:]} jour {1e4*j[a:b].mean():+.1f} pb S {sh(j[a:b]):+.2f}" for a,b in (('2010','2014'),('2015','2018'),('2019','2022'),('2023','2026')) if len(j[a:b])>200))
