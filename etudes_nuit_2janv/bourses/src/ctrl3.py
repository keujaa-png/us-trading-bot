"""C01 et B09 : vrai contrat (NIY=F à l'heure), tirage au hasard, autres pays en quotidien (mécanisme), cumul des deux, lien avec le gotobi."""
import warnings; warnings.filterwarnings("ignore")
from ctrl2 import *
rng=np.random.default_rng(2)
x=mouv("JP",C0,a(j,"09:30",TK)); r=U["JP"].r(a(j,"09:31",TK),C); ok=~np.isnan(x)&~np.isnan(r)&(j>="2011"); ok&=~saut("JP",pj,j)
ax,v=np.abs(x)[ok],(np.sign(x)*r)[ok]; f=fete[ok]; vo,ao=v[~f],ax[~f]; W=[vo[(ao>u*.8)&(ao<u*1.25)] for u in ax[f]]; W=[w if len(w)>=5 else vo[np.argsort(np.abs(ao-u))[:20]] for w,u in zip(W,ax[f])]
S=np.array([np.mean([w[rng.integers(len(w))] for w in W]) for _ in range(20000)]); print(f"C01 réel {1e4*v[f].mean():.1f} pb ; 20000 tirages de jours ordinaires de même mouvement : moyenne {1e4*S.mean():.1f}, 99e centile {1e4*np.quantile(S,.99):.1f}, part au-dessus {np.mean(S>=v[f].mean()):.5f}")
nm=nb[ok]; 
for lo_,hi_,n_ in((1,1,"1 séance US manquée"),(2,9,"2 et plus")): q=(nm>=lo_)&(nm<=hi_); print(n_,round(1e4*v[q].mean(),1),"pb, n",q.sum())
# cumul et gotobi
i1=combiner(c01()); i9=combiner([Trade("JP",j,dates09(),a(j,"12:31",TK),mn(C,10),.016)]); juger("bourses CUMUL C01 + B09",lambda f_: i1(f_)+i9(f_)); i3=combiner(c01(cible=.03)); i93=combiner([Trade("JP",j,dates09(),a(j,"12:31",TK),mn(C,10),.016,cible=.03)]); juger("bourses CUMUL C01 + B09, risque 3 % chacun",lambda f_: i3(f_)+i93(f_))
go=pd.read_pickle("/tmp/nuit/retenues/VERIF_gotobi_refait__risque_3___frais_1_4_pb.pkl"); print("corr avec gotobi : C01",round(i1(1)["2011":].corr(go["2011":]),3),"B09",round(i9(1)["2011":].corr(go["2011":]),3))
# contrat réel
try:
    import yfinance as yf; fh=B+"niy60.pkl"
    if os.path.exists(fh): h=pd.read_pickle(fh)
    else: h=yf.download("NIY=F",period="730d",interval="60m",progress=False,auto_adjust=False); h.columns=[q[0] for q in h.columns]; h.to_pickle(fh)
    h.index=h.index.tz_convert("UTC") if h.index.tz is not None else h.index.tz_localize("UTC"); o_=h.Open; print("NIY=F 60 min",len(h),h.index[0],h.index[-1])
    k=j[(j>=h.index[0].tz_localize(None).normalize()+pd.Timedelta(days=3))]; A,Bb=a(k,"10:00",TK),a(k,"15:00",TK); R=pd.DataFrame({"fut":o_.reindex(Bb.tz_convert("UTC")).to_numpy()/o_.reindex(A.tz_convert("UTC")).to_numpy()-1,"cfd":U["JP"].r(A,Bb)},index=k).dropna(); print("gain 10h-15h, NIY contre fichier : corrélation",round(R.corr().iloc[0,1],4),"écart-type de la différence pb",round(1e4*(R.fut-R.cfd).std(),1),"n",len(R))
    pk=prec("JP",k); g0=o_.reindex(a(pk,"15:00",TK).tz_convert("UTC")).to_numpy(); s10=np.sign(o_.reindex(A.tz_convert("UTC")).to_numpy()/g0-1); fk=(I.searchsorted(k,"left")-I.searchsorted(pk,"right"))>=1
    q=pd.DataFrame({"v":s10*(o_.reindex(Bb.tz_convert("UTC")).to_numpy()/o_.reindex(A.tz_convert("UTC")).to_numpy()-1),"f":fk,"cfd":signe(U["JP"].r(a(pk,"15:00",TK),A),0)*U["JP"].r(A,Bb)},index=k).dropna(); print("signal 10h sur NIY=F : fête",round(1e4*q.v[q.f].mean(),1),"n",int(q.f.sum()),"| ordinaires",round(1e4*q.v[~q.f].mean(),1),"| même calcul sur le fichier : fête",round(1e4*q.cfd[q.f].mean(),1))
    s9=pd.Series(dates09(),j).reindex(k); k9=k[s9.to_numpy()!=0]; z=pd.DataFrame({"fut":s9[k9]*(o_.reindex(a(k9,"15:00",TK).tz_convert("UTC")).to_numpy()/o_.reindex(a(k9,"13:00",TK).tz_convert("UTC")).to_numpy()-1),"cfd":s9[k9]*U["JP"].r(a(k9,"13:00",TK),a(k9,"15:00",TK))}); print("B09 13h-15h, contrat et fichier, pb\n",(1e4*z).round(1).T.to_string())
except Exception as e: print("NIY=F indisponible :",e)
# mécanisme : autres pays, quotidien, ouverture -> clôture dans le sens du S&P cumulé
T_={"^KS11":"Corée","^TWII":"Taïwan","^HSI":"Hong Kong","^STI":"Singapour","^BSESN":"Inde","^JKSE":"Indonésie","^N225":"Japon"}
d=brut(["^GSPC"]+list(T_),"1985-01-01"); ls=np.log(d["Close"]["^GSPC"].dropna())
for t,n_ in T_.items():
    c_=d["Close"][t].dropna(); c_=c_[c_.diff().ne(0)]; cal=c_.index; i1_=ls.index.searchsorted(cal,"left")-1; p_=pd.DatetimeIndex([pd.Timestamp("1970-01-01")]+list(cal[:-1])); i2_=ls.index.searchsorted(p_,"left")-1
    us=pd.Series(ls.to_numpy()[np.maximum(i1_,0)]-ls.to_numpy()[np.maximum(i2_,0)],cal); man=pd.Series(i1_-i2_-1,cal); op=d["Open"][t].reindex(cal); faux=(op==c_.shift(1)); rr=(c_/op-1).where(op>0); v_=(rr*np.sign(us)).where(us.ne(0)); z=pd.DataFrame({"v":v_,"a":us.abs(),"m":man,"x":faux}).dropna(); z=z[(~z.x)&(z.v.abs()<.15)&(z.index>="1990")]
    for a_,b_ in(("1990","2010"),("2011","2026")):
        q=z[a_:b_]; ff=q[(q.m>=1)&(q.m<=7)]; oo=q[q.m==0]
        if len(ff)<20: continue
        app=np.array([oo.v[(oo.a>u*.8)&(oo.a<u*1.25)].mean() for u in ff.a]); e=(ff.v-app).dropna(); print(f"{n_:10s} {a_}-{b_} fête {1e4*ff.v.mean():+6.1f} (n {len(ff)}) | ordinaires même S&P {1e4*np.nanmean(app):+6.1f} | écart {1e4*e.mean():+6.1f}, t {e.mean()/e.std()*len(e)**.5:+.2f}")
