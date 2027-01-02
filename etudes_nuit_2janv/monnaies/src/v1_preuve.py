# Contrôles fixés d'avance de V1 (franc, 0h -> 14h15 Zurich) sur de vraies fourchettes FXCM 2012-26
from vague1 import *
import json
d=pd.read_pickle(X+"data/USDCHF_fxcm.pkl"); d.index=d.index.tz_localize("UTC"); d=d[(d.ask>=d.bid)]; B,A_=M(d.bid.astype(float)),M(d.ask.astype(float)); mid=M((d.bid.astype(float)+d.ask.astype(float))/2); H=mm("USDCHF"); eu=M(serie("EURUSD"))
J=ouvres("CH","2012-01-09","2026-12-24"); an=J.year.to_numpy(); z=TZ["CH"]; tous=np.ones(len(J),bool); t=lambda h,plus=0: a(J,h,z,0,plus)
spr=lambda h: 1e4*np.nanmedian((A_.p(t(h))-B.p(t(h)))/mid.p(t(h)))
print("fourchette médiane (pb) à l'heure de Zurich :",{h:round(spr(h),2) for h in("00:00","00:05","00:15","01:00","02:00","03:00","08:00","14:15","22:55")})
def l(nom,x): print(f"{nom:46s}",ligne(x,tous,an).split(" | ",1)[1],"| 2011-26 %+.1f (t %+.1f)"%tpb(x)[:2],flush=True)
l("histdata (cours acheteur) 0h -> 14h15",H.r(t("00:00"),t("14:15"))); l("FXCM milieu 0h -> 14h15",mid.r(t("00:00"),t("14:15"))); l("FXCM achat au vendeur, vente a l'acheteur",B.p(t("14:15"))/A_.p(t("00:00"))-1)
for h in("00:05","00:15","01:00","02:00","03:00","08:00"): l(f"milieu, entree {h}",mid.r(t(h),t("14:15")))
for h in("13:15","13:45","14:45","15:15"): l(f"milieu, sortie {h}",mid.r(t("00:00"),t(h)))
x=mid.r(t("00:00"),t("14:15")); e=eu.r(t("00:00"),t("14:15")); l("dont dollar (contre EURUSD)",-e); l("dont franc (EURCHF)",(1+x)*(1+e)-1)
k=~((J>="2011-09-06")&(J<="2015-01-16")); print("sans le plancher de la BNS : %+.1f (t %+.1f)"%tpb(x[k])[:2]); k2=J>="2022-06-17"; print("depuis la fin des achats de la BNS (juin 2022) : %+.1f (t %+.1f, n %d)"%tpb(x[k2]))
print("par an (pb/jour) :",{int(y):round(1e4*np.nanmean(x[an==y]),1) for y in range(2012,2027)}); q=np.sort(x[np.isfinite(x)])[:-5]; print("sans les 5 meilleurs jours %+.1f (t %+.1f)"%(1e4*q.mean(),q.mean()/q.std()*len(q)**.5))
hs=["00:00","02:00","04:00","06:00","08:00","10:00","12:00","14:15","16:00","18:00","20:00","22:55"]; print("par tranche, milieu :"," ".join(f"{p[:2]}-{s_[:2]} {1e4*np.nanmean(mid.r(t(p),t(s_))):+.1f}" for p,s_ in zip(hs[:-1],hs[1:])))
j=json.load(open(X+"data/6S.json"))["chart"]["result"][0]; s=pd.Series(j["indicators"]["quote"][0]["close"],pd.to_datetime(j["timestamp"],unit="s",utc=True)).dropna(); s=s[~s.index.duplicated()]; V=M(s,stale=75)
for h1 in("00:00","01:00"): v=1/(1+V.r(t(h1),t("14:00")))-1; c=mid.r(t(h1),t("14:00")); kk=np.isfinite(v)&np.isfinite(c); print(f"vrai 6S {h1}->14h : {1e4*v[kk].mean():+.1f} pb (t {tpb(v[kk])[1]:+.1f}), comptant {1e4*c[kk].mean():+.1f}, n {kk.sum()}, depuis {J[kk][0].date()}")
for nom,y_,co in(("vraies fourchettes + 0,4 pb de commission",B.p(t("14:15"))/A_.p(t("00:00"))-1,.4),("milieu FXCM 2012-26, 1,4 pb",x,1.4)):
    f=poser(y_,x,J,tous,1.,co) ; juger(f"monnaies CONTROLE V1 {nom}",f)
