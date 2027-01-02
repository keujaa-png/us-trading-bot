from controles import *
import json
def dem(f,x): 
    g=lambda k: f(k)*x; g.t=f.t; g.cout=f.cout; return g
def f7(h1="18:05",h2="15:30",ret=1,act=G,jj=CNJ): x=R_(act,a(jj,h1,NY,-1,ret),a(jj,h2,CN,0,ret-1)); return regle(jj,un(jj),x,x,COUT[act],1)
K3=jours(HC,HL,HN)
def s1(h1="18:05",h2="15:30",h3="08:00",h4="13:30",ret=1,act=G,cout=None):
    x=R_(act,a(K3,h1,NY,-1,ret),a(K3,h2,CN,0,ret-1))-R_(act,a(K3,h3,LO,0,ret),a(K3,h4,NY,0,ret-1)); return regle(K3,un(K3),x,x,cout or 2*COUT[act],1)
if __name__=="__main__":
    gl=prix(["GLD"]).GLD.pct_change(fill_method=None)["2011":]
    def alpha(f):
        o=f(1)["2011":]; b=o.cov(gl)/gl.var(); r=o-b*(gl-CASH["2011":]); print("   sensibilité à GLD %.2f ; gain hors or %.1f %%/an, Sharpe hors or 2011-18 %.2f, 2019-26 %.2f, 2023-26 %.2f"%(b,100*252*r.mean(),sharpe(r[:"2018"]),sharpe(r["2019":]),sharpe(r["2023":])))
    for nom,f in (("F07 Asie",f7()),("S1 Orient-Occident",s1())):
        print("===",nom); ligne(nom+" règle",f); annees(f); alpha(f)
        for x in (.6,.4,.2): ligne(nom+f" risque {5*x:.0f} %",dem(f,x))
    for n,k in (("5 min plus tard",dict(ret=6)),("19:00-15:30",dict(h1="19:00")),("20:00-15:30",dict(h1="20:00")),("18:05-15:00",dict(h2="15:00")),("18:05-16:00",dict(h2="16:00")),("argent",dict(act=A_))): ligne("F07 "+n,f7(**k))
    for n,k in (("5 min plus tard",dict(ret=6)),("Asie dès 19:00",dict(h1="19:00")),("Asie jusqu'à 15:00",dict(h2="15:00")),("Occident dès 8:30",dict(h3="08:30")),("Occident dès 9:00",dict(h3="09:00")),("Occident jusqu'à 13:00",dict(h4="13:00")),("Occident jusqu'à 15:00 NY",dict(h4="15:00")),("argent",dict(act=A_))): ligne("S1 "+n,s1(**k))
    # profil horaire de l'or, pb par heure (New York), jours ouvrés
    d=mar(G); D=pd.bdate_range("2009-03-17","2026-11-12")
    print("profil horaire or, heure de New York, pb : 11-18 / 19-22 / 23-26")
    for h in list(range(18,24))+list(range(0,17)):
        dj=-1 if h>=18 else 0; r=d.r(a(D,f"{h:02d}:{5 if h==18 else 0:02d}",NY,dj),a(D,f"{h:02d}:{55 if h==16 else 0:02d}" if h==16 else (f"{h+1:02d}:00" if h<23 else "00:00"),NY,dj if h<23 else 0)); print(f"  {h:02d}h",*[f"{1e4*np.nanmean(r[(D.year>=i)&(D.year<=j_)]):+.2f}" for i,j_ in PER[1:]])
    # vrai contrat GC (barres horaires Yahoo) contre CFD
    for s,act in (("GC",G),("SI",A_)):
        q=json.load(open(f"/tmp/nuit/agents/fixings/yahoo/{s}.json"))["chart"]["result"][0]; c=pd.Series(q["indicators"]["quote"][0]["close"],pd.to_datetime(q["timestamp"],unit="s",utc=True)).dropna(); c=c[~c.index.duplicated()].sort_index(); c.index=c.index+pd.Timedelta(minutes=59)
        Fq=M(c,stale=70); k=CNJ[(CNJ>=c.index[0].tz_localize(None))]; print(s,c.index[0],c.index[-1],len(c))
        for lab,A,B,jj in (("Asie 19:00 NY-15:00 Pékin",a(k,"19:00",NY,-1),a(k,"15:00",CN),k),("Occident 8:00 Londres-13:00 NY",a(k,"08:00",LO),a(k,"13:00",NY),k),("après règlement 14:00-16:00 NY",a(k,"14:00",NY),a(k,"16:00",NY),k)):
            x=Fq.r(A,B); y=mar(act).r(A,B); ok=~np.isnan(x)&~np.isnan(y); print("  ",lab,"n",ok.sum(),"contrat %.1f pb, CFD %.1f pb, corr %.3f"%(1e4*x[ok].mean(),1e4*y[ok].mean(),np.corrcoef(x[ok],y[ok])[0,1]))
