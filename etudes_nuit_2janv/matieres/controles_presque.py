from commun import *
import vague1 as v1
from vague2 import rend,sg as _
from vague1 import seuil
rng=np.random.default_rng(0)
def mes(n,g):
    g=g.reindex(I).fillna(0); q=[100*(mesures((Z+g)[a:b])[0]-r[0]) for (a,b),r in zip(PERIODES,REF)]; s=[sharpe(g[a:b][g[a:b].ne(0).cumsum()>0]) for a,b in PERIODES]
    print(f"{n:50s} ajout {q[0]:+.1f} ({q[1]:+.1f} ; {q[2]:+.1f}) Sharpe {s[0]:+.2f} [{s[1]:+.2f} {s[2]:+.2f}] perte {100*mesures((Z+g)['2011':])[2]:.1f} %",flush=True)
def ans(g): print("   par an",g["2011":].groupby(g["2011":].index.year).agg(lambda x:100*x.sum()).round(1).to_dict())
def sans5(g): h=g.copy(); h[h["2011":].nlargest(5).index]=0; return h
print("--- autocorrélation des révisions météo d'un jour sur l'autre", S.prev_rev.corr(S.prev_rev.shift(1)).round(3), "après 2 j", S.prev_rev.corr(S.prev_rev.shift(2)).round(3))
s=-sg(S.gaz_d4); y=X.FCG-X.XLE
g=poche(y,s,1,**PA); mes("M06 base",g); ans(g); mes("  un jour de retard",poche(y,s.shift(1),1,**PA)); mes("  une semaine de retard",poche(y,s.shift(5),1,**PA)); mes("  sans 5 meilleurs jours",sans5(g)); mes("  même signal sur UNG",poche(E.UNG,s,1,**EN)); mes("  acheteur",poche(y,s.clip(lower=0),1,**PA)); mes("  vendeur",poche(y,s.clip(upper=0),1,**PA))
print("   corr",{c:round(g["2011":].corr(ROBOT[c]["2011":]),2) for c in ROBOT if c!="cash"})
FO=rend(["EQT","RRC","CNX","AR"]); s=-sg(S.gaz_residu4); y=FO.mean(axis=1)-X.XLE
g=poche(y,s,1,**PA); mes("V05 base",g); ans(g); mes("  un jour de retard",poche(y,s.shift(1),1,**PA)); mes("  sans 5 meilleurs jours",sans5(g)); mes("  FCG-XLE, même signal",poche(X.FCG-X.XLE,s,1,**PA))
for c in FO: mes("   "+c+"-XLE",poche(FO[c]-X.XLE,s,1,**PA))
print("   corr",{c:round(g["2011":].corr(ROBOT[c]["2011":]),2) for c in ROBOT if c!="cash"})
g=v1.M23(1); mes("M23 base",g); ans(g); e=(S.nino>=.5).astype(float)-(S.nino<=-.5).astype(float)
print("   épisodes depuis 2011 :",int((e["2011":].ne(e["2011":].shift())&e["2011":].ne(0)).sum()))
# M23 avant 2011, jamais regardé : contrats continus, séances d'échéance retirées par le volume
def cont(t,mois):
    b=brut([t]); v=b["Volume"][t].reindex(I); r=prix([t])[t].pct_change(fill_method=None); rat=v/v.shift(1).replace(0,1)
    for m in pd.period_range("2000-06",I[-1],freq="M"):
        if m.month in mois:
            k=np.where((I>=m.start_time)&(I<=m.end_time))[0]
            if len(k)>10: j=k[np.nanargmax(rat.iloc[k].fillna(0))]; r.iloc[max(0,j-1):j+2]=0.
    return r
C={"SB=F":cont("SB=F",(2,4,6,9)),"ZC=F":cont("ZC=F",(3,5,7,9,12)),"ZS=F":cont("ZS=F",(1,3,5,7,8,9,11)),"ZW=F":cont("ZW=F",(3,5,7,9,12))}
print("   corr contrats/ETF",round(C["ZC=F"]["2011":].corr(X.CORN["2011":]),2),round(C["SB=F"]["2012":].corr(X.CANE["2012":]),2))
G=panier([poche(C[k],e if k=="SB=F" else -e,1,cout=4e-4,roulement=.0008) for k in C])
for a,b in (("2001","2010"),("2011","2018"),("2019","2026")): print("   M23 contrats",a,b,"Sharpe",round(sharpe(G[a:b]),2))
# hasard : 35 essais
T=3250; m=np.array([max((rng.standard_normal((35,))/np.sqrt(13))) for _ in range(20000)]); print("meilleur Sharpe attendu par hasard sur 35 essais de 13 ans : moyenne %.2f, 90e centile %.2f"%(m.mean(),np.quantile(m,.9)))
