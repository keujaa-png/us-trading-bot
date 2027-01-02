import sys,io as _io,json
_o=sys.stdout; sys.stdout=_io.StringIO()
import marge_fut as MF_
from moments import *
VE=pd.read_pickle('versions.pkl'); AL=pd.read_pickle('AL.pkl')
sys.stdout=_o
q=lambda s:s.reindex(I).fillna(0); c0=cash.reindex(I).fillna(0); a=MF_.dr; d=MF_.df_
print('Alpaca détail',list(a.columns),'| AL 2011-26',ca_(AL['2011':]),dd(AL['2011':]),'| REF',ca_(VE['REF']['2011':]))
tm=q(VE['tmf']); print('tmf 2011-26 :',ca_(tm['2011':]),dd(tm['2011':]),'écart AL-REF',ca_(AL['2011':])-ca_(VE['REF']['2011':]))
A={'base':q(a.base),'zone':q(a.zone),'soir':q(a.soir),'protection':q(a.vixy),'tresor':tm}
B={'base':q(d.base),'zone':q(d.zone),'soir':q(d.soir),'protection':q(d.vixy),'deux_ans':g2,'mois':f30+CA(.6)+AU(.6),'fonds':reeq(.5)}
rng=np.random.default_rng(4)
def rejeu(v,n,N=4000,L=21):
    k=n//L+1; j=(rng.integers(0,len(v)-L,(N,k))[:,:,None]+np.arange(L)).reshape(N,-1)[:,:n]; x=np.cumsum(v[j],1); return x[:,-1],(x-np.maximum(np.maximum.accumulate(x,1),0)).min(1)     # en points du capital, sans intérêts composés, comme l'app les mesure
out={}
for nom,P,R_ in (('alpaca',A,AL),('ibkr',B,N)):
    o={}
    for n,g in {**P,'robot':R_}.items():
        s=g['2011':]; v=s.to_numpy(); h=v-(v!=0)*v[v!=0].mean()/2; x=rejeu(v,252); y=rejeu(h,756)
        o[n]={'an':round(float(np.percentile(x[0],5)),3),'perte':round(-float(np.percentile(x[1],5)),3),'coupe':round(-float(np.percentile(y[1],5)),3)}
        cs=s.cumsum(); r12=s.rolling(252).sum().dropna(); D=cs-cs.cummax().clip(lower=0); D1=s.rolling(252).sum()
        pire=float(D.min()); print(nom,n,o[n],f"gain {100*s.mean()*252:+.1f} pts/an | pire perte passée {100*pire:.1f} | orange (12 mois) {100*(r12<o[n]['an']).mean():.0f} % du temps | orange (perte) {100*(D<-o[n]['perte']).mean():.0f} % | rouge {100*(D<-o[n]['coupe']).mean():.1f} % | 3 ans négatifs {100*(s.rolling(756).sum().dropna()<0).mean():.0f} %")
    out[nom]=o
print(json.dumps(out))
