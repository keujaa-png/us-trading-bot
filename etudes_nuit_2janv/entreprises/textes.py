"""Ressemblance de chaque 10-K avec celui de l'an dernier (sociétés U1). Écrit data/textes.csv au fil de l'eau."""
from outils import *
import requests,re,time,threading,collections,csv
from concurrent.futures import ThreadPoolExecutor
D=pd.read_parquet(B+'depots.parquet',columns=['cik','form','filingDate','reportDate','accessionNumber','primaryDocument','accepte']); D=D[D.form.isin(['10-K','10-K405'])&(D.filingDate>='2008-10-01')&D.cik.isin(c2k)&(D.primaryDocument.fillna('')!='')].sort_values(['cik','filingDate'])
D['s']=I.searchsorted(D.filingDate); D['k']=D.cik.map(c2k); D=D[D.s<N]
# utile si membre U1 à un moment des 300 séances suivantes ou des 560 précédentes (pour disposer de l'année d'avant)
cu=np.cumsum(np.vstack([np.zeros(K),U1]),0); D=D[[cu[min(s+560,N),k]-cu[max(s-5,0),k]>0 for s,k in zip(D.s,D.k)]]
print(len(D),D.cik.nunique(),flush=True)
out=B+'textes.csv'; fait=set()
if os.path.exists(out): fait=set(pd.read_csv(out,header=None)[0].unique())
if '--compte' in sys.argv: sys.exit()
ses=threading.local(); verrou=threading.Lock(); dern=[0.]
def attendre():
    with verrou:
        d=dern[0]+.26-time.time()
        if d>0: time.sleep(d)
        dern[0]=time.time()
def texte(c,acc,doc):
    if not hasattr(ses,'s'): ses.s=requests.Session(); ses.s.headers['User-Agent']='research contact@example.com'
    u=f'https://www.sec.gov/Archives/edgar/data/{c}/{acc.replace("-","")}/{doc}'
    for e in range(3):
        attendre()
        try:
            r=ses.s.get(u,timeout=60)
            if r.status_code==200: break
            if r.status_code in(403,429): time.sleep(60)
        except Exception: time.sleep(5)
    else: return None
    h=r.text; h=re.sub(r'(?is)<ix:header.*?</ix:header>|<script.*?</script>|<style.*?</style>',' ',h); h=re.sub(r'<[^>]{0,5000}>',' ',h); h=re.sub(r'&[#\w]+;',' ',h)
    return collections.Counter(re.findall(r'[a-z]{3,}',h.lower()))
ec=threading.Lock()
def firme(c,g):
    prec=None; L=[]
    for r in g.itertuples():
        w=texte(c,r.accessionNumber,r.primaryDocument)
        if w is None or sum(w.values())<3000: L.append((c,r.accessionNumber,r.accepte,0,'','','')); continue
        cs=ja=''
        if prec is not None and 250<(r.filingDate-prec[1]).days<500:
            p=prec[0]; s=sum(v*p.get(k,0) for k,v in w.items()); cs=s/(sum(v*v for v in w.values())*sum(v*v for v in p.values()))**.5; ja=len(w.keys()&p.keys())/len(w.keys()|p.keys())
        L.append((c,r.accessionNumber,r.accepte,sum(w.values()),cs,ja,sum(w[k] for k in('litigation','lawsuit','impairment','adverse','adversely','decline','loss','losses','investigation','default','restructuring')))); prec=(w,r.filingDate)
    with ec:
        with open(out,'a',newline='') as f: csv.writer(f).writerows(L)
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda x:firme(*x),[(c,g) for c,g in D.groupby('cik') if c not in fait]))
print('fini',flush=True)
