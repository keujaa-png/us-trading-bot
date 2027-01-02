from gotobi import *
U=M(longue()); G=jours_gotobi(); r=rend(U); an=JP.year; rng=np.random.default_rng(0)
for lab,q in (("2001-10",an<=2010),("2011-18",(an>2010)&(an<2019)),("2019-26",an>=2019)):
    ok=q&~np.isnan(r); x=r[ok]; g=G[ok]; v=x[g].mean(); dw=JP[ok].dayofweek.to_numpy(); s=[]
    idx={d:np.flatnonzero(dw==d) for d in range(5)}; nb={d:int((g&(dw==d)).sum()) for d in range(5)}
    for _ in range(5000): s.append(np.concatenate([x[rng.choice(idx[d],nb[d],replace=False)] for d in range(5)]).mean())
    s=np.array(s); print(lab,"gotobi %.1f pb ; tirages au hasard (memes jours de semaine) moyenne %.1f, max %.1f sur 5000, part au-dessus %.4f"%(1e4*v,1e4*s.mean(),1e4*s.max(),(s>=v).mean()))
lun=JP.dayofweek==0; m=pd.Series(r,JP).where(~lun).ffill(); w=taille(m,.28)[G]; print("taille (x capital) moyenne",w.groupby(w.index.year).mean().round(2).to_dict())
o=idee(r,G)(1); e=(1+o["2001":]).cumprod(); print("recul seul max",round(100*(e/e.cummax()-1).min(),1),"pire jour",round(100*o.min(),2),o.idxmin().date())
for c in (.03,.05):
    o=idee(r,G,cible=c)(1); z=Z+o; q=z["2024-07-20":"2024-08-10"]; print(c,"ete 2024 : robot",round(100*Z["2024-07-20":"2024-08-10"].sum(),1),"idee",round(100*o["2024-07-20":"2024-08-10"].sum(),1),"| gain/an 2011-26",round(25200*o["2011":].mean(),1),"| 24 derniers mois",round(50*o[-504:].sum(),1))
