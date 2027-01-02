import pandas as pd,json,pickle
M=pd.read_pickle('data/mouv.pkl'); n=lambda s:s.astype(str).str.strip().str.replace('.','-',regex=False)
M['ajout']=n(M.ajout);M['retrait']=n(M.retrait)
cur={'500':pd.read_pickle('data/current.pkl')}
for i,f in (('400','data/List_of_S26P_400_companies.html'),('600','data/List_of_S26P_600_companies.html')):
    cur[i]=pd.read_html(f)[0]
ct=json.load(open('sec/company_tickers_exchange.json')); ct=pd.DataFrame(ct['data'],columns=ct['fields'])
t2c=dict(zip(ct.ticker,ct.cik))
rows=[]
for i,c in cur.items():
    c=c.copy(); c['Symbol']=n(c.Symbol)
    for _,r in c.iterrows():
        rows.append((i,r.Symbol,r.get('CIK') if 'CIK' in c else None,r['GICS Sector'],r.get('Date added') if i=='500' else None))
C=pd.DataFrame(rows,columns=['indice','t','cik','secteur','debut'])
C['cik']=C.cik.fillna(C.t.map(t2c))
print(C.groupby('indice').cik.apply(lambda x:x.isna().sum()))
# intervalles S&P 500
S=M[M.indice=='500'].sort_values('date'); fin=pd.Timestamp('2100-01-01'); deb0=pd.Timestamp('1990-01-01')
iv=[]
for _,r in C[C.indice=='500'].iterrows(): iv.append((r.t,pd.to_datetime(r.debut),fin,1))
actuels=set(C[C.indice=='500'].t)
for _,r in S.iterrows():
    if r.retrait in('','nan','None'): continue
    a=S[(S.ajout==r.retrait)&(S.date<r.date)]
    iv.append((r.retrait,a.date.max() if len(a) else deb0,r.date,0))
IV=pd.DataFrame(iv,columns=['t','debut','fin','actuel'])
# doublons de classe
IV=IV[~IV.t.isin(['GOOG','FOX','NWS','UA','DISCK','CMCSK','BF-A','LBTYK'])]
for d in pd.date_range('2000-01-01','2027-01-01',freq='YS'): print(d.year,((IV.debut<=d)&(IV.fin>d)).sum(),end=' | ')
print()
T=sorted(set(C.t)|set(M.ajout)|set(M.retrait)); T=[t for t in T if t not in('','nan','None','—','-') and len(t)<7]
print(len(T),'titres',sum(t in t2c for t in T),'avec CIK actuel')
pickle.dump((IV,C,T,t2c),open('data/univers.pkl','wb'))
