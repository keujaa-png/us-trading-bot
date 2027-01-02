from outils import *
import glob
X=pd.read_pickle(B+'X.pkl'); X=X[X.ann>='2004-09-01']
G={'Information Technology':'XLK','Health Care':'XLV','Financials':'XLF','Consumer Discretionary':'XLY','Consumer Staples':'XLP','Energy':'XLE','Industrials':'XLI','Utilities':'XLU','Materials':'XLB','Real Estate':'XLRE','Communication Services':'XLC'}
sec={col[t]:G.get(s) for t,s in zip(C.t,C.secteur) if t in col}
E=['XLB','XLC','XLE','XLF','XLI','XLK','XLP','XLRE','XLU','XLV','XLY']; PX=prix(E+['SPY','IWM','IWN','IWO']); r=PX.pct_change(fill_method=None); dispo=PX[E].notna().to_numpy()
deb={e:np.flatnonzero(dispo[:,E.index(e)])[0] for e in('XLRE','XLC')}
som=np.zeros((N,11)); nb=som.copy()
for k,R_ in zip(X.k,X.R):
    e=sec.get(k)
    if e is None or not U1[R_,k] or not np.isfinite(R[R_,k]): continue
    if e=='XLRE' and R_<deb['XLRE']: e='XLF'
    if e=='XLC' and R_<deb['XLC']: e='XLK'
    som[R_,E.index(e)]+=R[R_,k]-B1[R_]; nb[R_,E.index(e)]+=1
s10=pd.DataFrame(som).rolling(10).sum().to_numpy(); n10=pd.DataFrame(nb).rolling(10).sum().to_numpy(); m=np.where((n10>=3)&dispo,s10/np.maximum(n10,1),np.nan)
sem=pd.Series(I.to_period('W'),I); finS=sem.ne(sem.shift(-1)).to_numpy(); W=np.zeros((N,11))
for t in range(1,N):
    if finS[t]:
        v=np.flatnonzero(np.isfinite(m[t])); w=np.zeros(11)
        if len(v)>=5: o=v[np.argsort(m[t][v])]; w[o[-2:]]=.5; w[o[:2]]=-.5
        W[t]=w
    else: W[t]=W[t-1]
rr=r[E].fillna(0).to_numpy()
def v8(f):
    g=np.zeros(N); g[1:]=(W[:-1]*rr[1:]).sum(1); t=np.append(0,np.abs(np.diff(W,axis=0)).sum(1)); return pd.Series(g-f*(t*1e-4+np.append(0,np.clip(-W,0,None).sum(1)[:-1])*.005/252),I)
print('V8 temps investi',(np.abs(W).sum(1)>0)[3000:].mean()); essai('V8 premiers publieurs par secteur, ETF',v8)
# V9 V10
L=[]
for f in sorted(glob.glob('sec/idx/*.txt')):
    for l in open(f,encoding='latin1'):
        import re
        mm=re.search(r'(\d{4}-\d{2}-\d{2})\s+edgar/',l)
        if mm: L.append((re.split(r'\s{2,}',l)[0].strip(),mm.group(1)))
J=pd.DataFrame(L,columns=['form','d']); J['d']=pd.to_datetime(J.d); J['m']=J.d.dt.to_period('M')
T_=J.groupby(['m','form']).size().unstack(fill_value=0); T_.to_pickle(B+'index_mois.pkl'); print(T_[['10-K','10-Q','NT 10-K','NT 10-Q','424B4','S-1']].resample('Y').sum().T.to_string())
nt=(T_['NT 10-K']+T_['NT 10-Q']).rolling(12).sum()/(T_['10-K']+T_['10-Q']+T_.get('10-K405',0)).rolling(12).sum(); d=nt-nt.shift(12)
im=pd.Series(I.to_period('M'),I).iloc[FINs]
def quot(s): return pd.Series([s.get(p-1,np.nan) for p in im],I[FINs]).reindex(I).ffill()            # mois précédent complet : un mois de marge
sg=np.sign(quot(d)).fillna(0); sg[sg==0]=0; y=r.SPY-r.IWM; print('V9 part en hausse',(sg['2011':]>0).mean())
juger('[entreprises] V9 retards de dépôt : SPY contre IWM',lambda f:poche(y,sg,f,pret=.005))
ip=T_['424B4'].rolling(6).sum(); d=ip/ip.rolling(36).mean()-1; sg=np.sign(quot(d)).fillna(0); y=r.IWN-r.IWO; print('V10 part élevée',(sg['2011':]>0).mean())
juger('[entreprises] V10 offre d\'actions : IWN contre IWO',lambda f:poche(y,sg,f,pret=.005))
