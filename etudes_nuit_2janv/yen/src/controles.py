# Contrôles (a) à (f) du gotobi avec vrais frais 6J et financement. Reproduit T0b.
from outils import *
import json
U=prix_m("USDJPY"); G=jours_gotobi(); an=JP.year; A,B=bornes(); r=U.r(A,B); F=np.nan_to_num(finance(A,B))
L=[]
def c(nom,rr,gg,ff=F,cout=1.4e-4,cible=.03):
    f,res=regle("CONTROLE T0b "+nom,rr,gg,.28,cout,fin=ff,cible=cible,montrer=False); y=(rr+ff)[gg]; aa=an[gg]; g=f(1)
    pb=[tpb(y[(aa>=i)&(aa<=j)])[0] for i,j in PER]; L.append(g)
    if res: print(f"{nom:34s} pb {' '.join(f'{x:+5.1f}' for x in pb)} | S avant 2011 {sharpe(g['2001-04-01':'2010-12-31']):+.2f} 2011-18 {res[2][0]:+.2f} 2019-26 {res[2][1]:+.2f} 2023-26 {sharpe(g['2023':]):+.2f} | ajoute {res[1][0]:+.1f} ({res[1][1]:+.1f} {res[1][2]:+.1f}) {'RETENUE' if res[0] else ''}",flush=True)
    return f
print("gains par operation 2001-10 / 2011-18 / 2019-22 / 2023-26, financement compris")
f0=c("regle",r,G); c("lendemain ouvre",r,np.r_[False,G[:-1]])
A23=a(JP,"23:00",TK,-1,1); A2=pd.DatetimeIndex(np.where(lun,ns64(a(JP,"07:15",TK).tz_convert("UTC")),ns64(a(JP,"02:00",TK,0,1).tz_convert("UTC")))).tz_localize("UTC"); A23=pd.DatetimeIndex(np.where(lun,ns64(a(JP,"07:15",TK).tz_convert("UTC")),ns64(A23.tz_convert("UTC")))).tz_localize("UTC")
c("entree 23h veille",U.r(A23,B),G); c("entree 2h",U.r(A2,B),G)
for h in ("09:45","09:50","09:56","10:05"): c("sortie "+h,U.r(A,a(JP,h,TK)),G)
tw=np.mean([U.r(A,a(JP,h,TK)) for h in ("09:51","09:52","09:53","09:54","09:55")],axis=0); ft=c("sortie moyenne 9h50-9h55",tw,G)
for k in (1,2,3): c(f"frais {1.4*k:.1f} pb",r,G,cout=1.4e-4*k)
o=f0(1); h=o.copy(); h[h.nlargest(5).index]=0; juger("yen CONTROLE T0b sans les 5 meilleurs jours",lambda k:h)
print("gain % du capital par an",(100*o["2001":].groupby(o["2001":].index.year).sum()).round(1).to_dict())
print("moyenne par an 2011-26 %.1f ; 2023-26 %.1f ; 2026 %.1f ; pire jour %.2f %% ; recul seul %.1f %%"%(25200*o["2011":].mean(),25200*o["2023":].mean(),100*o["2026"].sum(),100*o.min(),100*((1+o["2001":]).cumprod()/(1+o["2001":]).cumprod().cummax()-1).min()))
print("correlations",ROBOT["2011":].corrwith(o["2011":]).round(2).to_dict())
j=json.load(open("/tmp/nuit/agents/seance/yahoo/6J=F.json"))["chart"]["result"][0]; q=j["indicators"]["quote"][0]; s=pd.Series(q["close"],pd.to_datetime(j["timestamp"],unit="s",utc=True)).dropna(); s=s[~s.index.duplicated()]; V=M(s,stale=75)
ok0=(JP>=pd.Timestamp("2024-08-12"))&~lun
for hh in ("09:00","10:00"):
    a0,b0=a(JP,"00:00",TK),a(JP,hh,TK); x=1/(1+V.r(a0,b0))-1; y=U.r(a0,b0); ff=np.nan_to_num(finance(a0,b0)); ok=ok0&~np.isnan(x)&~np.isnan(y)&(np.abs(x-y)<.003)
    print("vrai 6J 0h->%s, 2024-26, n gotobi %d : 6J %+.1f pb ; comptant %+.1f ; comptant + financement %+.1f | autres jours 6J %+.1f ; comptant + fin. %+.1f | correlation %.3f"%(hh,(ok&G).sum(),1e4*x[ok&G].mean(),1e4*y[ok&G].mean(),1e4*(y+ff)[ok&G].mean(),1e4*x[ok&~G].mean(),1e4*(y+ff)[ok&~G].mean(),np.corrcoef(x[ok],y[ok])[0,1]))
w=taille(pd.Series(r,JP).where(~lun).ffill(),.28,.03)[G]; print("taille moyenne (x capital)",w.groupby(w.index.year).mean().round(2).loc[2019:].to_dict()); o.to_pickle(Y+"data/T0b.pkl")
