from controles2 import *
k0=None
for s,act in (("GC",G),("SI",A_)):
    q=json.load(open(f"/tmp/nuit/agents/fixings/yahoo/{s}.json"))["chart"]["result"][0]; c=pd.Series(q["indicators"]["quote"][0]["close"],pd.to_datetime(q["timestamp"],unit="s",utc=True)).dropna(); c=c[~c.index.duplicated()].sort_index(); c.index=c.index+pd.Timedelta(minutes=59); Fq=M(c,stale=70); k=CNJ[CNJ>=c.index[0].tz_localize(None)]
    for lab,A,B in (("Asie",a(k,"19:00",NY,-1),a(k,"15:00",CN)),("Occident",a(k,"08:00",LO),a(k,"13:00",NY))):
        x=Fq.r(A,B); y=mar(act).r(A,B); ok=~np.isnan(x)&~np.isnan(y); e=pd.Series(1e4*(x-y)[ok],k[ok]); t=(e.abs()<15)
        print(s,lab,"écart contrat-CFD moyen %.2f pb, médian %.2f, sans les %d jours à plus de 15 pb : %.2f"%(e.mean(),e.median(),(~t).sum(),e[t].mean()),"| contrat seul, jours propres %.1f pb, CFD mêmes jours %.1f"%(1e4*x[ok][t.to_numpy()].mean(),1e4*y[ok][t.to_numpy()].mean())); print("    pires écarts",e[e.abs().nlargest(8).index].round(0).rename(lambda d:str(d.date())).to_dict())
        print("    par semestre",e[t].groupby([e[t].index.year,e[t].index.month>6]).mean().round(2).to_dict())
# niveau CFD contre contrat par heure : le CFD (prix acheteur) s'écarte-t-il à l'ouverture ?
q=json.load(open("/tmp/nuit/agents/fixings/yahoo/GC.json"))["chart"]["result"][0]; c=pd.Series(q["indicators"]["quote"][0]["close"],pd.to_datetime(q["timestamp"],unit="s",utc=True)).dropna(); c=c[~c.index.duplicated()]; z=serie(G).c.copy(); z.index=z.index
p=pd.Series(mar(G).p(c.index+pd.Timedelta(minutes=60)),c.index); b=1e4*np.log(c/p); b=b-b.rolling(23,center=True).median(); b=b[b.abs()<15]; print("écart contrat-CFD par heure de New York (fin de barre), pb :",b.groupby((b.index+pd.Timedelta(minutes=60)).tz_convert(NY).hour).mean().round(2).to_dict())
