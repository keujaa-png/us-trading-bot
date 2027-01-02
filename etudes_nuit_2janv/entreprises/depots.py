"""Dépôts SEC de toutes les sociétés de la liste -> data/depots.parquet"""
import zipfile,json,pickle,pandas as pd,time
IV,C,T,t2c=pickle.load(open('data/univers.pkl','rb'))
ct=json.load(open('sec/company_tickers_exchange.json')); 
c2t={}
for t in T:
    if t in t2c: c2t.setdefault(int(t2c[t]),[]).append(t)
for _,r in C.iterrows():
    c2t.setdefault(int(r.cik),[]); 
    if r.t not in c2t[int(r.cik)]: c2t[int(r.cik)].append(r.t)
z=zipfile.ZipFile('sec/submissions.zip'); D=[];INF=[];t0=time.time()
K=['accessionNumber','filingDate','reportDate','acceptanceDateTime','form','fileNumber','items','size','primaryDocument']
for k,(c,tt) in enumerate(c2t.items()):
    try: j=json.loads(z.read(f'CIK{c:010d}.json'))
    except KeyError: print('absent',c,tt); continue
    INF.append((c,'|'.join(tt),j['name'],j['sic'],j['fiscalYearEnd']))
    P=[j['filings']['recent']]+[json.loads(z.read(f['name'])) for f in j['filings']['files']]
    for p in P:
        d=pd.DataFrame({x:p[x] for x in K}); d=d[~d.form.isin(['4','3','5','4/A','3/A','5/A','144','424B2','FWP','13F-HR','SC 13G/A','SC 13G','SCHEDULE 13G','SCHEDULE 13G/A','424B3','UPLOAD','CORRESP'])]
        d.insert(0,'cik',c); D.append(d)
D=pd.concat(D,ignore_index=True)
D['accepte']=pd.to_datetime(D.acceptanceDateTime,errors='coerce',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
D=D.drop(columns='acceptanceDateTime'); D['filingDate']=pd.to_datetime(D.filingDate); D['reportDate']=pd.to_datetime(D.reportDate,errors='coerce')
D.to_parquet('data/depots.parquet'); pd.DataFrame(INF,columns=['cik','t','nom','sic','fye']).to_pickle('data/societes.pkl')
print(len(D),len(INF),round(time.time()-t0)); print(D.form.value_counts().head(25)); print(D[D.form=='8-K'].groupby(D.filingDate.dt.year).agg(n=('cik','size'),it=('items',lambda s:(s.str.contains('2.02',regex=False)).mean())).T.to_string())
d=D[D.form=='10-K']; print(d.accepte.dt.hour.value_counts().sort_index().to_dict())
