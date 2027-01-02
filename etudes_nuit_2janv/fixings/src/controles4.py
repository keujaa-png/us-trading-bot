from controles2 import *
def moins(f0,x):
    """retire x (écart mesuré contrat - CFD, 2024-26) à chaque trade, en plus des frais"""
    g=lambda k: f0(k)-attribuer((f0.w*x).reindex(f0.t.index).fillna(0),f0.t.index); g.t=f0.t-x; g.cout=f0.cout; return g
ligne("F07 au prix du vrai contrat (-1,1 pb)",moins(f7(),1.1e-4)); ligne("S1 au prix du vrai contrat (-1,8 pb)",moins(s1(),1.8e-4))
d=serie(G); j=d.index.tz_convert(NY); n=pd.Series(1,j.tz_localize(None).normalize()).groupby(level=0).size(); n=n[n.index.dayofweek<5]; print("jours incomplets (<1000 minutes) 2023 :",[str(x.date()) for x in n[(n<1000)&(n.index.year==2023)].index][:40]); b=pd.bdate_range("2011-01-03","2026-11-13"); m=b.difference(n.index); print("jours absents par an",pd.Series(1,m).groupby(m.year).size().to_dict())
