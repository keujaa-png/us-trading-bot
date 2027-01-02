"""C01 (retour de fête, Japon) : contrôles fixés d'avance + biais d'ouverture de l'indice, vrais ETF. C07 : hors échantillon 1985-2010 (critère fixé avant : t > 1,65 contre les autres jours)."""
import warnings; warnings.filterwarnings("ignore")
from vague1 import *
from ctrl1 import res,dates09
j=jours("JP"); pj=prec("JP",j); C=T("JP",j,"C"); nb=I.searchsorted(j,"left")-I.searchsorted(pj,"right"); fete=nb>=1; C0=T("JP",pj,"C")
def c01(k1="09:30",k2="09:31",sortie=0,seuil=0,masque=None,sens=0,retard=0,jourplus=0,nuit=True,cible=.05):
    x=mouv("JP",C0,a(j,k1,TK)); s=signe(x,seuil)*(fete if masque is None else masque)
    if sens: s=np.where(s==sens,s,0)
    if jourplus: s=np.r_[np.zeros(jourplus),s[:-jourplus]]
    return [Trade("JP",j,s,mn(a(j,k2,TK),retard),mn(C,sortie+retard),.05,nuit=(pj,j) if nuit else None,cible=cible)]
if __name__=="__main__":
    i0,z0=res("C01 règle",c01())
    res("C01 a) un jour plus tard, même sens",c01(jourplus=1)); res("C01 a) 5 min de retard",c01(retard=5)); res("C01 a) 15 min de retard",c01(retard=15))
    for h in("09:10","09:15","09:45","10:00","10:30","11:00"): res("C01 b) signal à "+h,c01(k1=h,k2=h[:-1]+str(int(h[-1])+1)))
    for q in(-120,-60,-30,-10,10): res(f"C01 b) sortie clôture {q:+d} min",c01(sortie=q))
    for q in(.0025,.005,.01): res(f"C01 b) seuil {q:.2%}",c01(seuil=q))
    res("C01 hausses seulement",c01(sens=1)); res("C01 baisses seulement",c01(sens=-1)); res("C01 sans annulation des sauts de base",c01(nuit=False)); res("C01 risque 3 %",c01(cible=.03))
    w=j.dayofweek.to_numpy(); print("jours de semaine des retours de fête",pd.Series(w[fete]).value_counts().sort_index().to_dict())
    for q in range(5): res(f"C01 placebo, jours ordinaires, jour {q} (0 = lundi)",c01(masque=(~fete)&(w==q)))
    y=signe(mouv("JP",C0,a(j,"09:30",TK)),0)*fete; r=U["JP"].r(a(j,"09:31",TK),C); q=pd.Series(y*r,j)[y!=0]; an=(1e4*q.groupby(q.index.year).agg(["mean"])).round(1)["mean"].to_dict(); print("pb par trade et par an",an); print("mardis",round(1e4*q[q.index.dayofweek==1].mean(),1),"autres jours",round(1e4*q[q.index.dayofweek!=1].mean(),1))
    print("10 meilleurs",[(str(i.date()),round(1e4*v)) for i,v in q.nlargest(10).items()]); print("10 pires",[(str(i.date()),round(1e4*v)) for i,v in q.nsmallest(10).items()])
    g=i0(1); print("par an, points de capital",(100*g.groupby(g.index.year).sum())[lambda x:x.index>=2011].round(2).to_dict(),"pire jour",round(100*g.min(),2)); h=g.copy(); h[h.nlargest(5).index]=0; juger("bourses CONTROLE C01 sans les 5 meilleurs jours",lambda f:h); print("corr",ROBOT["2011":].corrwith(g["2011":]).round(2).to_dict())
    # même taille de mouvement : jours ordinaires au signal aussi grand (minute)
    x=mouv("JP",C0,a(j,"09:30",TK)); D=pd.DataFrame({"ax":np.abs(x),"v":np.sign(x)*r,"f":fete},index=j).dropna()["2011":]; o=D[~D.f]; f=D[D.f]; print("minute : |mouvement| médian fête",round(1e4*f.ax.median()),"ordinaire",round(1e4*o.ax.median()))
    M_=[o.v[(o.ax>u*.8)&(o.ax<u*1.25)].mean() for u in f.ax]; print("minute : fête",round(1e4*f.v.mean(),1),"pb ; jours ordinaires de même mouvement",round(1e4*np.nanmean(M_),1),"pb")
    # quotidien
    d=brut(["^N225","^GSPC","1321.T","1306.T"],"1985-01-01"); ls=np.log(d["Close"]["^GSPC"].dropna()); n=d["Close"]["^N225"].dropna(); n=n[n.diff().ne(0)]; cal=n.index
    i1=ls.index.searchsorted(cal,"left")-1; p_=pd.DatetimeIndex([pd.Timestamp("1970-01-01")]+list(cal[:-1])); i2=ls.index.searchsorted(p_,"left")-1; us=pd.Series(ls.to_numpy()[np.maximum(i1,0)]-ls.to_numpy()[np.maximum(i2,0)],cal); man=pd.Series(i1-i2-1,cal)
    for t in("^N225","1321.T","1306.T"):
        o_,c_=d["Open"][t].reindex(cal),d["Close"][t].reindex(cal); r_=(c_/o_-1).where((o_>0)&(c_>0)); v=(r_*np.sign(us)).where(us.ne(0)); z=pd.DataFrame({"v":v,"a":us.abs(),"f":man>=1,"n":man==0}).dropna(); z=z[z.v.abs()<.12]
        for a_,b_ in(("1985","2010"),("1985","1997"),("1998","2010"),("2001","2010"),("2011","2018"),("2019","2022"),("2023","2026")):
            q=z[a_:b_]; f=q[q.f]; o=q[q.n]
            if len(f)<20 or len(o)<200: continue
            app=np.array([o.v[(o.a>u*.8)&(o.a<u*1.25)].mean() for u in f.a]); e=(f.v-app).dropna(); print(f"{t:7s} {a_}-{b_} fête {1e4*f.v.mean():+6.1f} (n {len(f)}) | ordinaires même S&P {1e4*np.nanmean(app):+6.1f} | écart {1e4*e.mean():+6.1f} pb, t {e.mean()/e.std()*len(e)**.5:+.2f}")
    # C07 hors échantillon
    print("== C07, Nikkei quotidien ouverture -> clôture, 3 premières séances d'avril et d'octobre, vente")
    c=cal; rg=pd.Series(1,c).groupby(c.to_period("M")).cumsum(); r_=(d["Close"]["^N225"].reindex(c)/d["Open"]["^N225"].reindex(c)-1); s=c.month.isin([4,10])&(rg<=3).to_numpy()
    for a_,b_ in(("1985","2010"),("1985","1997"),("1998","2010"),("2011","2018"),("2019","2022"),("2023","2026")):
        u=-r_[s][a_:b_].dropna(); v=-r_[~s][a_:b_].dropna(); print(a_,b_,f"vente {1e4*u.mean():+.1f} pb (n {len(u)}) ; autres jours {1e4*v.mean():+.1f} ; t {(u.mean()-v.mean())/(u.var()/len(u)+v.var()/len(v))**.5:+.2f} ; avril {1e4*u[u.index.month==4].mean():+.1f} octobre {1e4*u[u.index.month==10].mean():+.1f}")
