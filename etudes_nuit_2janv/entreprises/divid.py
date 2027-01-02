"""Dividendes et divisions (dates exactes) de chaque titre ayant un prix -> data/divid.parquet"""
import requests,time,pickle,pandas as pd,os,sys
I,T=pickle.load(open('data/axes.pkl','rb')); s=requests.Session(); s.headers['User-Agent']='Mozilla/5.0'
L=[];echec=[];t0=time.time()
fait=set()
if os.path.exists('data/divid.parquet'): d=pd.read_parquet('data/divid.parquet'); L=d.values.tolist(); fait=set(open('data/divid_ok.txt').read().split())
for i,t in enumerate(T):
    if t in fait: continue
    for e in range(3):
        try:
            r=s.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}',params=dict(interval='3mo',period1=852076800,period2=1798700000,events='div,splits'),timeout=20)
            if r.status_code==200: break
            if r.status_code==404: break
        except Exception as x: r=None
        time.sleep(15*(e+1))
    if r is None or r.status_code!=200: echec.append(t); continue
    ev=(r.json()['chart']['result'] or [{}])[0].get('events',{}) or {}
    for v in ev.get('dividends',{}).values(): L.append([t,'D',v['date'],float(v['amount'])])
    for v in ev.get('splits',{}).values(): L.append([t,'S',v['date'],float(v['numerator'])/max(float(v['denominator']),1e-9)])
    fait.add(t); time.sleep(.15)
    if time.time()-t0>560: break
d=pd.DataFrame(L,columns=['t','type','date','val']); d.to_parquet('data/divid.parquet'); open('data/divid_ok.txt','w').write('\n'.join(fait)); print(len(d),len(fait),'/',len(T),'échecs',len(echec),echec[:10],round(time.time()-t0))
