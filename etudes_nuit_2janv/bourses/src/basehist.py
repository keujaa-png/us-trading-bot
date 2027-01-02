"""Contrôle : prix histdata à la clôture du comptant contre l'indice officiel (Yahoo). Base, sauts d'échéance, calendrier."""
from base import *; import importlib.util
sp=importlib.util.spec_from_file_location("seb","/tmp/nuit/agents/seance/src/base.py"); seb=importlib.util.module_from_spec(sp); sp.loader.exec_module(seb); M,a=seb.M,seb.a
Y={"JPXJPY":("^N225",TK),"HKXHKD":("^HSI",HKT),"GRXEUR":("^GDAXI",PA),"AUXAUD":("^AXJO",SY),"UKXGBP":("^FTSE",LO),"FRXEUR":("^FCHI",PA)}
d=brut([v[0] for v in Y.values()],"2009-01-01")["Close"]
for p in sys.argv[1:]:
    t,tz=Y[p]; y=d[t].dropna()["2010-11-16":"2026-11-12"]; u=M(serie(p)); j=y.index
    def clo(j):
        h=np.array({"JPXJPY":"15:00","HKXHKD":"16:00","GRXEUR":"17:30","AUXAUD":"16:00","UKXGBP":"16:30","FRXEUR":"17:30"}[p]); 
        x=pd.Series(u.p(a(j,str(h),tz)),j)
        if p=="JPXJPY": x=x.where(j<pd.Timestamp("2024-11-05"),pd.Series(u.p(a(j,"15:30",tz)),j))
        return x
    c=clo(j); b=np.log(c/y); rc=np.log(c).diff(); ry=np.log(y).diff(); e=rc-ry
    print("##",p,"jours",len(j),"manquants CFD",int(c.isna().sum()),"par an",c.isna().groupby(j.year).sum().to_dict())
    print("   base médiane pb par an",(1e4*b.groupby(j.year).median()).round(0).to_dict()); print("   corr gains quotidiens par an",{k:round(rc[j.year==k].corr(ry[j.year==k]),3) for k in range(2011,2027)})
    db=b.diff().dropna(); g=db[db.abs()>.004]; print("   sauts de base > 40 pb :",len(g),"; par mois",g.groupby(g.index.month).size().to_dict()); print("   ",[(str(i.date()),round(1e4*v)) for i,v in g.items()][:60:2])
