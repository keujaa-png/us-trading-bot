"""Stagflation (2 janv. 2027, question de Jack) : partie du robot rejouable sur 1966-1985. Règles du robot inchangées, aucun réglage.
Rejouable : Dual Momentum (secteurs Fama-French), tendance x2 (marché et secteur techno, sans les filtres crédit et émergents, qui n'existaient pas), 10 % or, 10 % Trésor, Trésor 2 ans 3x.
Pas rejouable : zone de bruit (il faut les prix toutes les 30 min), achat du soir (pas de vrai prix d'ouverture avant 1982), VIXY (pas de VIX). Fin de mois : calculée à part. Fonds de pension : n'existait pas.
Or : moyennes mensuelles, signal retardé de 45 jours pour ne pas lire l'avenir. Interdit aux particuliers américains avant 1975 : variante sans or."""
import pandas as pd,numpy as np,re,sys,warnings; warnings.filterwarnings('ignore')
def ff(p,bloc=0):
    L=open(p,encoding='latin1').read().split('\n'); i=[k for k,l in enumerate(L) if l.startswith(',')][bloc]; c=[x.strip() for x in L[i].split(',')][1:]; o={}
    for l in L[i+1:]:
        q=l.split(',')
        if not re.match(r'^\s*\d{8}$',q[0]): break
        o[pd.Timestamp(q[0].strip())]=[float(x) for x in q[1:]]
    d=pd.DataFrame(o,index=c).T; return d.where(d>-99)/100
i12=ff('/tmp/stag/ff12/12_Industry_Portfolios_Daily.csv')['1962':]; f3=ff('/tmp/stag/ff3/F-F_Research_Data_Factors_daily.csv')['1962':]; I=i12.index; rf=f3.RF.reindex(I).fillna(0); mk=(f3['Mkt-RF']+f3.RF).reindex(I).fillna(0)
fred=lambda s:(lambda x:pd.to_numeric(x.iloc[:,0],errors='coerce').dropna())(pd.read_csv(f'/tmp/stag/{s}.csv',index_col=0,parse_dates=True))
y=lambda s:(lambda x:x.reindex(x.index.union(I)).ffill().reindex(I))(fred(s))
def oblig(t,M):
    """Rendement quotidien d'une obligation au pair d'échéance M, à partir du taux à échéance constante."""
    a=t/100; n=int(round(M*2)); j=pd.Series(I,I).diff().dt.days.fillna(1); b=a.shift(1); c=b/2; v=(1+a/2); prix=c*(1-v**-n)/(a/2)+v**-n; return (prix-1+b*j/365).fillna(0)
t2=y('DGS2').where(I>='1976-06-02',(y('DGS1')+y('DGS3'))/2); R=pd.DataFrame({'XLK':i12.BusEq,'XLF':i12.Money,'XLV':i12.Hlth,'XLE':i12.Enrgy,'XLI':i12.Manuf,'XLP':i12.NoDur,'XLU':i12.Utils,'XLY':(i12.Durbl+i12.Shops)/2,'XLB':i12.Chems}).fillna(0)
g=pd.read_csv('/tmp/stag/or.csv'); g=pd.Series(g.Price.values,pd.to_datetime(g.Date)+pd.Timedelta(days=14)); g=np.log(g); g=np.exp(g.reindex(g.index.union(I)).interpolate('index').reindex(I)); R['GLD']=g.pct_change().fillna(0)
R['IEF']=oblig(y('DGS10'),9); R['SHY']=oblig(t2,2); R['BIL']=rf; R['SPY']=mk; R['QQQ']=i12.BusEq.fillna(0)
for a,b in (('SPY','SSO'),('QQQ','QLD')): R[b]=2*R[a]-rf-.009/252
P=(1+R).cumprod(); gs=P.GLD.copy(); gs.index=gs.index+pd.Timedelta(days=45); gs=gs.reindex(gs.index.union(I)).ffill().reindex(I); SIG=P.copy(); SIG['GLD']=gs
OFF=["XLK","XLF","XLV","XLE","XLI","XLP","XLU","XLY","XLB","GLD"]; fm=pd.Series(I.to_period('M'),I); fin=(fm!=fm.shift(-1)).to_numpy(); sem=pd.Series(I.to_period('W'),I); fs=(sem!=sem.shift(-1)).to_numpy()
def base(OFF=OFF,res=('GLD','IEF'),garde=1.,part=.8,detail=False):
    sc=sum(SIG.pct_change(n) for n in (63,126,252))/3; b126=SIG.IEF.pct_change(126)>SIG.SHY.pct_change(126); up={a:(SIG[a]>SIG[a].rolling(200).mean()) for a in ('SPY','QQQ')}; W=np.zeros((len(I),R.shape[1])); col={c:k for k,c in enumerate(R.columns)}; dm=None; tr=None
    for k in range(len(I)):
        if k>=252:
            if fin[k] or dm is None:
                x=sc.iloc[k]; dm={}
                for a in x[OFF].nlargest(3).index: d=a if x[a]>x.SHY else 'IEF' if x.IEF>x.SHY else 'BIL'; dm[d]=dm.get(d,0)+.5/3
            if fs[k] or tr is None:
                tr={}; d='IEF' if b126.iloc[k] else 'BIL'
                for a,b in (('SPY','SSO'),('QQQ','QLD')): p=garde if up[a].iloc[k] else 0.; tr[b]=tr.get(b,0)+.25*p; tr[d]=tr.get(d,0)+.25*(1-p)
            for q in (dm,tr):
                for a,p in q.items(): W[k,col[a]]+=part*p
            for a in res: W[k,col[a]]+=(1-part)/len(res)
    W=pd.DataFrame(W,I,R.columns); g=(W.shift(1)*R).sum(axis=1)-W.diff().abs().sum(axis=1)*5e-4; return (g,W) if detail else g
ex2=R.SHY-rf
def deuxans(t=3.): x=(1+ex2).cumprod(); s=(sum(np.sign(x/x.shift(n)-1) for n in (189,252))/2*t).where(pd.Series(fin,I)).ffill().fillna(0); q=s.shift(1).fillna(0); return q*ex2-s.diff().abs().fillna(0)*1e-4-q.abs()*.0002/252*4
def m(s): e=(1+s).cumprod(); return (1+s).prod()**(252/len(s))-1,(s-rf.reindex(s.index)).mean()/s.std()*252**.5,(e/e.cummax()-1).min()
cpi=fred('CPIAUCSL')
def prix(a,b): z=cpi[:b]; w=cpi[:a]; return (z.iloc[-1]/w.iloc[-1])**(12/(len(z)-len(w)))-1
if __name__=="__main__":
    B,W=base(detail=True); D2=deuxans(); N=B+D2; A={'Robot, partie rejouable':N,'  dont base seule':B,'  sans or du tout':base([x for x in OFF if x!='GLD'],('IEF',))+D2,'  levier réduit de moitié (filtres)':base(garde=.5)+D2,'Actions américaines':mk,'60/40':.6*mk+.4*R.IEF,'Or':R.GLD,'Trésor 10 ans':R.IEF}
    ep=(('1966','1982','seize ans de stagflation'),('1973','1974','1er choc pétrolier'),('1977','1981','2e choc, Volcker'),('1968','1985','tout'),('2011','2026','aujourd hui'),('2021','2022','inflation récente'))
    for a,b,t in ep:
        print(f"\n== {a}-{b} {t} | inflation {prix(str(int(a)-1)+'-12',b+'-12' if b!='2026' else '2026-11'):.1%}/an")
        for n,s in A.items(): q=m(s[a:b]); print(f"{n:36s} {q[0]:+.1%}/an perte {q[2]:.0%} S {q[1]:+.2f}")
    an=pd.DataFrame({n:(1+s['1968':'1985']).groupby(s['1968':'1985'].index.year).prod()-1 for n,s in A.items() if n in ('Robot, partie rejouable','Actions américaines','Or')}); an['inflation']=[cpi[f'{k}-12'].iloc[0]/cpi[f'{k-1}-12'].iloc[0]-1 for k in an.index]; print((100*an).round(0).astype(int).T.to_string())
    w=W['1973':'1981']; print('\nparts moyennes 1973-81 :',(w.mean()*100).round(0).astype(int).to_dict()); w=W['1973':'1974']; print('parts moyennes 1973-74 :',(w.mean()*100).round(0).astype(int).to_dict())
    d=D2['1966':'1985']; print('Trésor 2 ans par an, points',{int(k):round(100*v,0) for k,v in d.groupby(d.index.year).sum().items()})
    # fin de mois : Trésor 20 ans, 5 dernières séances (achat) et 5 premières (vente), 30 %
    L=oblig(y('DGS20').where(I<'1987',y('DGS10')),20)-rf; rs=pd.Series(1,I)[::-1].groupby(fm.to_numpy()[::-1]).cumsum()[::-1]; de=pd.Series(1,I).groupby(fm.to_numpy()).cumsum(); f=.3*(L*(rs<=5)-L*(de<=5)); print(f"fin de mois 30 % : 1966-82 {f['1966':'1982'].mean()*25200:+.1f} pt/an, 1983-86 {f['1983':'1986'].mean()*25200:+.1f}")
