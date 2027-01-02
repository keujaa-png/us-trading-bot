from outils import *
U=prix_m("USDJPY"); G=jours_gotobi(); r=pd.Series(rend(U),JP); g=pd.Series(G,JP)
r0=pd.read_pickle("/tmp/nuit/verif/r.pkl"); g0=pd.read_pickle("/tmp/nuit/verif/g.pkl").astype(bool)
d=pd.DataFrame(dict(r=r,g=g,r0=r0,g0=g0)); print("jours seulement chez moi",d.r0.isna().sum(),"seulement verif",d.g.isna().sum()); b=d.dropna(subset=["g","g0"]); print("jours gotobi differents",b.index[b.g!=b.g0].tolist()[:20],(b.g!=b.g0).sum())
for i,j in PER: 
    q=(d.index.year>=i)&(d.index.year<=j); x=d[q]; gg=x.g.fillna(False).astype(bool); g1=x.g0.fillna(False).astype(bool)
    print(i,j,"moi %.2f (n %d) verif %.2f (n %d) | memes jours : moi %.2f verif %.2f"%(1e4*x.r[gg].mean(),x.r[gg].count(),1e4*x.r0[g1].mean(),x.r0[g1].count(),1e4*x.r[gg&g1&x.r.notna()&x.r0.notna()].mean(),1e4*x.r0[gg&g1&x.r.notna()&x.r0.notna()].mean()))
x=d[d.g.fillna(False).astype(bool)|d.g0.fillna(False).astype(bool)].copy(); x["e"]=1e4*(x.r-x.r0); print(x.reindex(x.e.abs().sort_values(ascending=False).index).head(15)); print("ecart par jour de semaine et periode"); print(x.groupby([pd.cut(x.index.year,[2000,2010,2018,2022,2026]),x.index.dayofweek],observed=True).e.agg(["mean","count"]).unstack().round(2).to_string())
only=x[x.r.isna()|x.r0.isna()]; print("presents d'un seul cote",len(only)); print(only.tail(20))
