"""Form 4 -> data/inities.parquet : une ligne par dépôt-dirigeant-sens (codes P et S, actions ordinaires)"""
import zipfile,glob,pandas as pd,numpy as np
L=[]
for f in sorted(glob.glob('sec/f345/*.zip')):
    z=zipfile.ZipFile(f); lire=lambda n,c: pd.read_csv(z.open(n),sep='\t',usecols=c,dtype=str,on_bad_lines='skip',quoting=3)
    s=lire('SUBMISSION.tsv',['ACCESSION_NUMBER','FILING_DATE','DOCUMENT_TYPE','ISSUERCIK','ISSUERTRADINGSYMBOL','PERIOD_OF_REPORT'])
    s=s[s.DOCUMENT_TYPE=='4']
    o=lire('REPORTINGOWNER.tsv',['ACCESSION_NUMBER','RPTOWNERCIK','RPTOWNER_RELATIONSHIP','RPTOWNER_TITLE']).drop_duplicates('ACCESSION_NUMBER')
    t=lire('NONDERIV_TRANS.tsv',['ACCESSION_NUMBER','TRANS_DATE','TRANS_CODE','TRANS_SHARES','TRANS_PRICEPERSHARE','TRANS_ACQUIRED_DISP_CD'])
    t=t[((t.TRANS_CODE=='P')&(t.TRANS_ACQUIRED_DISP_CD=='A'))|((t.TRANS_CODE=='S')&(t.TRANS_ACQUIRED_DISP_CD=='D'))]
    t['n']=pd.to_numeric(t.TRANS_SHARES,errors='coerce'); t['p']=pd.to_numeric(t.TRANS_PRICEPERSHARE,errors='coerce'); t['v']=t.n*t.p
    t['td']=pd.to_datetime(t.TRANS_DATE,format='%d-%b-%Y',errors='coerce')
    t=t[t.p>0].groupby(['ACCESSION_NUMBER','TRANS_CODE']).agg(v=('v','sum'),p=('p','median'),td=('td','min')).reset_index()
    x=t.merge(s,on='ACCESSION_NUMBER').merge(o,on='ACCESSION_NUMBER')
    x['fd']=pd.to_datetime(x.FILING_DATE,format='%d-%b-%Y',errors='coerce')
    L.append(pd.DataFrame(dict(cik=pd.to_numeric(x.ISSUERCIK),t=x.ISSUERTRADINGSYMBOL.str.upper(),own=pd.to_numeric(x.RPTOWNERCIK),rel=x.RPTOWNER_RELATIONSHIP,titre=x.RPTOWNER_TITLE,code=x.TRANS_CODE,v=x.v,p=x.p,td=x.td,fd=x.fd)))
X=pd.concat(L,ignore_index=True).dropna(subset=['fd','cik']); X.to_parquet('data/inities.parquet')
print(len(X)); print(X.groupby([X.fd.dt.year,'code']).size().unstack().T.to_string()); print(X.rel.value_counts().head(8)); print((X.fd-X.td).dt.days.describe())
