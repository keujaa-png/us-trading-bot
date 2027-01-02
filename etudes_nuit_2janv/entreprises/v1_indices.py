from outils import *
M=pd.read_pickle(B+'mouv.pkl'); nn=lambda s:s.astype(str).str.strip().str.replace('.','-',regex=False); M['ajout']=nn(M.ajout); M['retrait']=nn(M.retrait)
M=M[(M.indice=='500')&(M.date>='2005-01-01')]
c5=C[C.indice=='500'].assign(debut=lambda x:pd.to_datetime(x.debut))
PX=prix(['SPY','MDY','CSD']).pct_change(fill_method=None); spy=PX.SPY.fillna(0).to_numpy(); mdy=PX.MDY.fillna(0).to_numpy()
S=np.zeros(A.shape,bool); tot=ok=sans=0
for r in M[M.ajout.str.len().between(1,6)].itertuples():
    if r.ajout in('nan','None'): continue
    tot+=1; t=r.ajout
    if t not in col or np.isnan(A[max(I.searchsorted(r.date)-2,0),col[t]]):
        q=c5[(c5.debut==r.date)&~c5.t.isin(set(M[M.date==r.date].ajout))].t.tolist(); t=q[0] if len(q)==1 and q[0] in col else None
    if t is None: continue
    if pd.isna(r.annonce) or not 2<=(r.date-r.annonce).days<=30: sans+=1; continue
    a=I.searchsorted(r.annonce)+1; e=I.searchsorted(r.date)
    if a>=e-1 or np.isnan(A[a,col[t]]): continue
    ok+=1; S[a:e-1,col[t]]=True
print('S1 entrées',tot,'testées',ok,'sans date utilisable',sans,'titres/jour',S[3000:].sum(1).mean())
essai('S1 entrées au S&P 500, annonce puis effet',lambda f:pf(S,base=spy,f=f)[0])
# rendement moyen par évènement (information)
x=[]; 
S=np.zeros(A.shape,bool); mq=[];tot=ok=0
for r in M[M.retrait.str.len().between(1,6)].itertuples():
    if r.retrait in('nan','None'): continue
    e=I.searchsorted(r.date)+1; acq=any(w in str(r.motif).lower() for w in('acqui','merge','private','purchas','bought','taken'))
    if e>=N-1: continue
    vide=r.retrait not in col or np.isnan(A[min(e+5,N-1),col[r.retrait]]) or not DV[e,col[r.retrait]]>1e7
    if vide:
        if not acq: mq.append((str(r.date.date()),r.retrait,str(r.motif)[:60]))
        continue
    ok+=1; S[e:e+252,col[r.retrait]]=True
print('S2 sorties testées',ok,'| hors rachat et sans prix',len(mq),[m[:2] for m in mq])
S&=~np.isnan(A)
essai('S2 sorties du S&P 500 gardées 252 séances',lambda f:pf(S,base=B2,c=1.5e-3,f=f)[0])
# S3 scissions
D=pd.read_parquet(B+'depots.parquet',columns=['cik','form','filingDate']); s=D[D.form.isin(['10-12B','10-12B/A'])].groupby('cik').filingDate.min()
S=np.zeros(A.shape,bool); n=0; prem=np.array([np.flatnonzero(~np.isnan(A[:,k]))[0] if (~np.isnan(A[:,k])).any() else N for k in range(K)])
for c,d in s.items():
    if c not in c2k: continue
    k=c2k[c]; p=prem[k]
    if p<300 or p>=N-30 or not (d-pd.Timedelta(days=60))<=I[p]<=(d+pd.Timedelta(days=730)): continue
    n+=1; S[p+21:p+273,k]=True
S&=U2; print('S3 scissions testées',n,{y:round(S[I.year==y].sum(1).mean(),1) for y in range(2007,2027,2)})
essai('S3 scissions, mois 2 à 13',lambda f:pf(S,base=B2,c=1.5e-3,f=f)[0])
x=(PX.CSD-PX.MDY); un=pd.Series(1.,I).where(PX.CSD.notna(),0)
juger('[entreprises] S4 CSD contre MDY',lambda f:poche(x,un,f,cout=3e-4,pret=.005))
