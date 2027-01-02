"""Deuxième passage, règles écrites AVANT les résultats : matières premières une par une (ETF, coût des contrats compris), décision une fois par mois. Même jury."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from commos import *
sys.stdout=_o
K2='/tmp/macro/commos2.pkl'; T=["USO","UNG","DBB","CPER","DBA","CORN","SOYB","WEAT","CANE","GLD","SLV","PPLT","PALL","GSG","UGA","BNO"]
if not os.path.exists(K2): yf.download(T,start="2004-01-01",auto_adjust=True,progress=False)['Close'].to_pickle(K2)
Y=pd.read_pickle(K2); Y.index=pd.to_datetime(Y.index).tz_localize(None); Y=Y.reindex(Y.index.union(I)).ffill(limit=3).reindex(I); r2=Y.pct_change(fill_method=None); r2=r2.where(r2.abs()<.4); E2=r2.sub(cash,axis=0)
U=["USO","UNG","CPER","DBB","CORN","SOYB","WEAT","CANE","GLD","SLV","PPLT","PALL"]
fm=pd.Series(I.to_period('M'),I); fin=(fm!=fm.shift(-1))            # dernière séance du mois
men_=lambda s: s.where(fin,axis=0).ffill() if isinstance(s,pd.DataFrame) else s.where(fin).ffill()
vol=E2[U].rolling(63,min_periods=40).std()*252**.5
def panier(sig,f=1,cible=.05,cap=.5):
    """Même risque par matière, décidé en fin de mois ; 5 % d'agitation visée pour l'ensemble (corrélation moyenne 0,25)."""
    n=sig.abs().sum(axis=1).clip(lower=3); w=(sig*(cible/vol)).div((n*(1+(n-1)*.25))**.5,axis=0).clip(-cap,cap); w=men_(w).fillna(0)
    return ((w.shift(1)*E2[U].fillna(0)).sum(axis=1)-w.diff().abs().sum(axis=1).fillna(0)*F1*f-w.shift(1).abs().sum(axis=1)*.01/252*f).fillna(0)
ok=E2[U].notna()&vol.notna(); m12=sum(Y[U].pct_change(n,fill_method=None) for n in (63,126,252))/3; rg=m12.where(ok).rank(axis=1,ascending=False); N_=ok.sum(axis=1); haut=rg.le((N_/3).round(),axis=0)&ok; bas=rg.gt((N_-(N_/3).round()),axis=0)&ok
h1=SIG["Le marché attend des hausses (1 an > Fed + 0,25 pt)"].reindex(I).fillna(0); h2=SIG["Inflation attendue (5 ans) en hausse 3 mois"].reindex(I).fillna(0); h3=SIG["Inflation qui accélère (6 mois)"].reindex(I).fillna(0)
F_=lambda s:s.astype(float)
R2={"Toutes, toujours":F_(ok),"Chacune si elle monte (3, 6, 12 mois)":F_((m12>0)&ok),"Chacune : achat si monte, vente si baisse":np.sign(m12.where(ok)).fillna(0),"Le tiers le plus fort":F_(haut),"Le tiers le plus fort, s'il monte":F_(haut&(m12>0)),"Tiers fort contre tiers faible":F_(haut)-F_(bas),
 "Toutes, marché attend des hausses":F_(ok).mul(h1,axis=0),"Tiers fort, marché attend des hausses":F_(haut&(m12>0)).mul(h1,axis=0),"Toutes, inflation attendue monte":F_(ok).mul(h2,axis=0),"Tiers fort, inflation attendue monte":F_(haut&(m12>0)).mul(h2,axis=0),"Tiers fort, inflation accélère":F_(haut&(m12>0)).mul(h3,axis=0)}
if __name__=="__main__":
    print('référence',[f"{q[0]:+.1%} {q[2]:.1%} S {q[1]:.2f}" for q in B])
    for n,s in R2.items(): juge(n,panier(s),panier(s,2))
    g=panier(R2["Chacune si elle monte (3, 6, 12 mois)"]); print('par an (tendance)',{int(k):round(100*v,1) for k,v in g['2008':].groupby(g['2008':].index.year).sum().items()})
    print('\nDécision mensuelle des deux signaux qui marchaient sur 40 ans, panier DBC et pétrole')
    for a in ('DBC','USO'):
        y=ex(a).reindex(I)
        for n,s in (("marché attend des hausses",h1),("inflation attendue monte",h2),("les deux",h1*h2),("l'un ou l'autre",((h1+h2)>0).astype(float))): juge(f'{a} {n}',poche(y,men_(s)),poche(y,men_(s),2))
    print('\n=== Ce que le robot fait déjà (Dual Momentum : 3 secteurs les plus forts en fin de mois)')
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3; me=I[fin.to_numpy()]; d={}
    for j in me[me>='2002']:
        x_=sc.loc[j]; d[j]=[a for a in x_[bs.OFFENSIVE].dropna().nlargest(3).index if x_[a]>x_.SHY]
    an={}
    for j,l in d.items(): an.setdefault(j.year,[]).append((int('XLE' in l),int('XLB' in l),int('GLD' in l)))
    print('mois par an avec Énergie / Matériaux / Or :',{k:tuple(np.sum(v,axis=0)) for k,v in an.items()})
    for a,b_ in (('2003-01','2008-06'),('2021-01','2022-12')): 
        q=[j for j in d if pd.Timestamp(a)<=j<=pd.Timestamp(b_)+pd.offsets.MonthEnd(0)]; print(a,b_,'énergie ou matériaux ou or détenus',round(np.mean([any(t in d[j] for t in ('XLE','XLB','GLD')) for j in q]),2))
    print('détient maintenant',d[me[-1]] if me[-1] in d else None, me[-1].date())
    gs=ex('^SPGSCI'); hh=SIG["Le marché attend des hausses (1 an > Fed + 0,25 pt)"].shift(1); k=gs['1984':]; rng=np.random.default_rng(1); H=hh.reindex(k.index).fillna(0).to_numpy(); v=k.fillna(0).to_numpy(); ref=v[H>0].mean()-v[H==0].mean(); t=[(lambda z:v[z>0].mean()-v[z==0].mean())(np.roll(H,rng.integers(250,len(H)-250))) for _ in range(2000)]; print('hasard, marché attend des hausses :',round(float(np.mean(np.array(t)>=ref)),3))
    hh=SIG["Inflation attendue (5 ans) en hausse 3 mois"].shift(1)['2003-06':]; k=gs['2003-06':]; H=hh.fillna(0).to_numpy(); v=k.fillna(0).to_numpy(); ref=v[H>0].mean()-v[H==0].mean(); t=[(lambda z:v[z>0].mean()-v[z==0].mean())(np.roll(H,rng.integers(250,len(H)-250))) for _ in range(2000)]; print('hasard, inflation attendue :',round(float(np.mean(np.array(t)>=ref)),3))
