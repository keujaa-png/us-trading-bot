"""Fin de cycle sur de vrais contrats de matières premières (AQR, panier équipondéré, 1955-mai 2025, gain au-delà du cash, sans frais). Signal connu en fin de mois, gain du mois suivant."""
import pandas as pd,numpy as np
d=pd.read_excel('/tmp/stag/aqr.xlsx',sheet_name=0,header=None); k=[i for i in range(40) if str(d.iloc[i,0]).strip().lower()=='date']; h=k[0] if k else 10; x=d.iloc[h+1:].copy(); x.columns=[str(c)[:60] for c in d.iloc[h]]; x.index=pd.to_datetime(x.iloc[:,0]).dt.to_period('M'); print('colonnes',list(x.columns)[:10]); c=pd.to_numeric(x.iloc[:,1],errors='coerce').dropna()
F=lambda s:(lambda z:pd.to_numeric(z.iloc[:,0],errors='coerce').dropna())(pd.read_csv(f'/tmp/stag/{s}.csv',index_col=0,parse_dates=True)); mo=lambda s:F(s).groupby(lambda t:t.to_period('M')).mean()
fe,cp,ur,y1,tc=mo('FEDFUNDS'),mo('CPIAUCSL'),mo('UNRATE'),mo('DGS1'),mo('TCU'); inf=100*(cp/cp.shift(12)-1); b=lambda s:s.astype(float).where(s.notna()); L1=lambda s:s.shift(1)   # CPI et chômage : publiés le mois suivant
S={"Fed monte (6 mois)":b((fe-fe.shift(6)>.1)),"Le marché attend des hausses":b((y1-fe).dropna()>.25),"Inflation accélère":b(L1(inf-inf.shift(6)).dropna()>0),"Inflation > 4 %":b(L1(inf).dropna()>4),"Chômage bas + inflation accélère":b(L1(((ur<=ur.rolling(24).min()+.3)&(inf-inf.shift(6)>0)).astype(float))),"Chômage monte + inflation > 4 % (stagflation)":b(L1(((ur>ur.rolling(12).mean())&(inf>4)).astype(float))),
 "Tendance 12 mois du panier":b(((1+c).rolling(12).apply(np.prod,raw=True)-1).dropna()>0)}
S["Tendance + marché attend des hausses"]=S["Tendance 12 mois du panier"]*S["Le marché attend des hausses"]; S["Tendance + inflation accélère"]=S["Tendance 12 mois du panier"]*S["Inflation accélère"]
g=c['1955':]; print('panier toujours : 1955-2025 %+.1f pt/an, Sharpe %.2f ; 1966-82 %+.1f ; 1983-2005 %+.1f ; 2006-25 %+.1f ; 2011-25 %+.1f'%(g.mean()*1200,g.mean()/g.std()*12**.5,*(g[a:b_].mean()*1200 for a,b_ in (('1966','1982'),('1983','2005'),('2006','2025'),('2011','2025')))))
rng=np.random.default_rng(2)
for n,s in S.items():
    z=s.shift(1).reindex(g.index).dropna(); v=g[z.index]; on,of=v[z>0],v[z==0]; r=v*z; t=[]; H=z.to_numpy(); V=v.to_numpy(); ref=V[H>0].mean()-V[H==0].mean()
    for _ in range(2000): q=np.roll(H,rng.integers(12,len(H)-12)); t.append(V[q>0].mean()-V[q==0].mean())
    print(f"{n:46s} allumé {on.mean()*1200:+5.1f} ({len(on)/len(v):.0%}) éteint {of.mean()*1200:+5.1f} | Sharpe si allumé seulement {r.mean()/r.std()*12**.5:.2f} | allumé par époque "+' '.join(f"{a}-{e} {v[a:e][z[a:e]>0].mean()*1200:+.0f}" for a,e in (('1966','1982'),('1983','2005'),('2006','2018'),('2019','2025')))+f" | hasard {np.mean(np.array(t)>=ref):.2f}")
