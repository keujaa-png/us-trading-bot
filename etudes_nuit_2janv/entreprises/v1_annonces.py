from outils import *
X=pd.read_parquet(B+'resultats.parquet'); X=X[X.cik.isin(c2k)&(X.R<N)].copy(); X['k']=X.cik.map(c2k)
X=X[X.ann>='2003-06-01']
X['P']=np.minimum(I.searchsorted(pd.DatetimeIndex(I[X.R])+pd.Timedelta(days=364)),N)                            # date prévue (séance)
X['Pd']=pd.DatetimeIndex(I[X.R])+pd.Timedelta(days=364); X['findem']=X.fin+pd.Timedelta(days=364)
# précision de la prévision
pub={k:np.sort(g.R.to_numpy()) for k,g in X.groupby('k')}
ec=[]
for r in X[(X.P<N-15)].itertuples():
    a=pub[r.k]; j=np.abs(a-r.P).argmin(); ec.append(a[j]-r.P)
ec=np.array(ec); print('écart réel - prévu (séances) : dans ±2 :',round(np.mean(np.abs(ec)<=2),2),'±5 :',round(np.mean(np.abs(ec)<=5),2),'au-delà de 10 :',round(np.mean(np.abs(ec)>10),2))
k,P=X.k.to_numpy(),X.P.to_numpy()
# part des membres U1 (avec prix) qui ont une date prévue dans les 70 séances
Z1=np.zeros(A.shape,bool)
for kk,p in zip(k,P):
    Z1[max(p-63,0):p,kk]=True
print('U1 : part des titres-dates avec prix ayant une date prévue',{y:round(float((Z1&U1)[I.year==y].sum()/max(U1[I.year==y].sum(),1)),2) for y in range(2005,2027,3)})
def fen(a,b,sel=None):
    """signal : gains des séances P+a..P+b"""
    S=np.zeros(A.shape,bool)
    for i,(kk,p) in enumerate(zip(k,P)):
        if sel is None or sel[i]: S[max(p+a-1,0):min(p+b,N),kk]=True
    return S
# E1
S=np.zeros(A.shape,bool); pm=X.Pd.dt.year.to_numpy()*12+X.Pd.dt.month.to_numpy()
jm={m:np.flatnonzero(MOIS==m) for m in np.unique(MOIS)}
for kk,m in zip(k,pm):
    if m in jm and m-1 in jm: a=jm[m-1][-1]; b=jm[m][-1]; S[a:b,kk]=True
S1=S&U1; print('E1 titres/jour',S1['2011'<=I.astype(str)].sum(1).mean() if False else S1[3000:].sum(1).mean())
essai('E1 prime annonce, mois',lambda f:pf(S1,base=B1,f=f)[0])
# E2
S2=fen(-2,2)&U1; print('E2 titres/jour',S2[3000:].sum(1).mean(),'jours sans titre',(S2[3000:].sum(1)==0).mean())
essai('E2 prime annonce, semaine',lambda f:pf(S2,base=B1,f=f)[0])
# E3 concentration du volume
CV=np.cumsum(np.vstack([np.zeros(K),np.nan_to_num(V).astype(float)]),0)
moyV=lambda kk,a,b:(CV[min(b+1,N),kk]-CV[max(a,0),kk])/max(min(b+1,N)-max(a,0),1)
conc=np.full(len(X),np.nan); 
for i,(kk,p) in enumerate(zip(k,P)):
    t0=p-3; a=pub[kk]; a=a[a+2<=t0][-4:]
    if len(a)==4 and t0<N and t0>252: conc[i]=np.mean([moyV(kk,r-2,r+2) for r in a])/max(moyV(kk,t0-251,t0),1e-9)
ok=np.isfinite(conc)&(P-3<N)&(P>3); mem=np.array([U1[min(max(p-3,0),N-1),kk] for kk,p in zip(k,P)]); o=ok&mem
seuil=np.full(N,np.nan); pp,cc=P[o]-3,conc[o]
for t in range(1500,N):
    w=(pp<t)&(pp>=t-252)
    if w.sum()>100: seuil[t]=np.quantile(cc[w],2/3)
sel=np.array([o[i] and conc[i]>=seuil[P[i]-3] if 0<=P[i]-3<N else False for i in range(len(X))])
S3=fen(-2,2,sel)&U1; print('E3 titres/jour',S3[3000:].sum(1).mean())
essai('E3 prime annonce, volume concentré',lambda f:pf(S3,base=B1,f=f)[0])
# E4 retardataires
S4=np.zeros(A.shape,bool)
for kk,p in zip(k,P):
    if p+5>=N: continue
    a=pub[kk]
    if ((a>=p-20)&(a<=p+5)).any(): continue
    s=a[a>p+5]; fin=min((s[0]+1) if len(s) else p+35,p+35,N)
    S4[p+5:fin,kk]=True
S4&=U1; print('E4 titres/jour',S4[3000:].sum(1).mean())
essai('E4 retardataires vendus',lambda f:pf(np.zeros_like(S4),S4,base=B1,f=f)[0])
# E5 volume avant annonce
v10=pd.DataFrame(V).rolling(10).mean().to_numpy(); v50=pd.DataFrame(V).shift(10).rolling(50).mean().to_numpy()
rg=pd.DataFrame(np.where(U1,v10/np.where(v50>0,v50,np.nan),np.nan)).rank(axis=1,pct=True).to_numpy()
q=np.array([rg[p-3,kk] if 0<=p-3<N else np.nan for kk,p in zip(k,P)])
Sh,Sb=fen(-2,2,q>=2/3)&U1,fen(-2,2,q<=1/3)&U1; print('E5 titres/jour',Sh[3000:].sum(1).mean(),Sb[3000:].sum(1).mean())
essai('E5 volume fort contre faible avant annonce',lambda f:pf(Sh,Sb,base=B1,f=f)[0])
# ETF
X[['k','P','cik','fin','findem','R','ann']].to_pickle(B+'X.pkl')
