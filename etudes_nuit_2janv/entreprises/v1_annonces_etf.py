from outils import *
X=pd.read_pickle(B+'X.pkl')
G={'Information Technology':'XLK','Health Care':'XLV','Financials':'XLF','Consumer Discretionary':'XLY','Consumer Staples':'XLP','Energy':'XLE','Industrials':'XLI','Utilities':'XLU','Materials':'XLB','Real Estate':'XLRE','Communication Services':'XLC'}
sec={col[t]:G.get(s) for t,s in zip(C.t,C.secteur) if t in col}
E=['XLB','XLC','XLE','XLF','XLI','XLK','XLP','XLRE','XLU','XLV','XLY']; PX=prix(E+['SPY']); r=PX.pct_change(fill_method=None)
dispo=PX[E].notna().to_numpy()
# date prévue dans les h séances suivantes
def part(h):
    D=np.zeros(A.shape,bool)
    for kk,p in zip(X.k,X.P): D[max(p-h,0):p,kk]=True
    return D&U1
D5=part(5)
# E6 : secteur
sk=np.array([sec.get(k) for k in range(K)],dtype=object); PS=np.full((N,len(E)),np.nan)
def carte(e,t):
    if e=='XLRE' and not dispo[t,E.index('XLRE')]: return 'XLF'
    if e=='XLC' and not dispo[t,E.index('XLC')]: return 'XLK'
    return e
deb={e:np.flatnonzero(dispo[:,E.index(e)])[0] for e in E}; print({e:str(I[v].date()) for e,v in deb.items()})
for j,e in enumerate(E):
    m0=np.array([s==e for s in sk]); 
    for a,b in ((0,deb['XLRE']),(deb['XLRE'],deb['XLC']),(deb['XLC'],N)):
        m=m0.copy()
        if e=='XLF' and a<deb['XLRE']: m|=np.array([s=='XLRE' for s in sk])
        if e=='XLK' and a<deb['XLC']: m|=np.array([s=='XLC' for s in sk])
        PS[a:b,j]=(D5[a:b]&m).sum(1)/np.maximum((U1[a:b]&m).sum(1),1)
PS[~dispo]=np.nan
sem=pd.Series(I.to_period('W'),I); finS=sem.ne(sem.shift(-1)).to_numpy()
W=np.zeros((N,len(E)))
for t in range(1,N):
    if finS[t] and t>1700:
        s=np.nan_to_num(PS[t],nan=-1); o=np.argsort(-s)[:2]; w=np.zeros(len(E))
        for i in o:
            if s[i]>=.15: w[i]=.5
        n=dispo[t].sum(); W[t]=w-w.sum()*dispo[t]/n
    else: W[t]=W[t-1]
rr=r[E].fillna(0).to_numpy()
def e6(f):
    g=np.zeros(N); g[1:]=(W[:-1]*rr[1:]).sum(1); t=np.append(0,np.abs(np.diff(W,axis=0)).sum(1)); return pd.Series(g-f*(t*1e-4+np.append(0,np.clip(-W,0,None).sum(1)[:-1])*.005/252),I)
print('E6 part du temps investi',(np.abs(W).sum(1)>0)[3000:].mean())
essai('E6 ETF de secteur avant leurs annonces',e6)
spy=r.SPY-CASH
p5=pd.Series(D5.sum(1)/np.maximum(U1.sum(1),1),I); s7=(p5>=.15).astype(float).where(p5.index>='2005-09-01',0); print('E7 part du temps',s7['2011':].mean())
juger('[entreprises] E7 SPY seulement en saison de résultats',lambda f:poche(spy,s7,f))
# E8 fenêtre de rachats ouverte
F=np.zeros(A.shape,bool)
for kk,p,fq in zip(X.k,X.P,X.findem):
    a=I.searchsorted(fq-pd.Timedelta(days=14)); F[a:min(p+2,N),kk]=True                 # silence jusqu'à R^+1 inclus
connu=np.zeros(A.shape,bool)
for kk,p in zip(X.k,X.P): connu[max(p-70,0):min(p+70,N),kk]=True
den=(U1&connu).sum(1); ouv=pd.Series(1-(F&U1).sum(1)/np.maximum(den,1),I); s8=(ouv>=.5).astype(float).where(ouv.index>='2005-09-01',0); print('E8 part du temps',s8['2011':].mean()); print(ouv['2016'].iloc[::10].round(2).to_dict())
# signal connu d'avance : pour le gain de t+1 on prend l'état prévu en t+1
juger('[entreprises] E8 SPY seulement fenêtre de rachats ouverte',lambda f:poche(spy,s8.shift(-1).fillna(0),f))
for n,s in (('saison',s7),('hors silence',s8.shift(-1).fillna(0))):
    for a,b in (('2006','2010'),('2011','2018'),('2019','2026')):
        x=spy[a:b]; m=s.shift(1)[a:b]>0; print(n,a,b,'SPY dedans',round(252*100*x[m].mean(),1),'dehors',round(252*100*x[~m].mean(),1),end=' | ')
    print()
