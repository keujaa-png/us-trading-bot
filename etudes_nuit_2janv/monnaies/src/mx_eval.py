# HORS JUGE (règle après coup, non inscrite au journal) : vendre USDMXN 9h-12h le jour d'impôt, l'acheter 9h-12h le lendemain ouvré
from vague1 import *
import json
m=mm("USDMXN"); J,g=jours("D01"); an=J.year.to_numpy(); r=m.r(a(J,"09:00",TZ["MX"]),a(J,"12:00",TZ["MX"])); i=np.flatnonzero(g); l=np.zeros(len(J),bool); l[i[i+1<len(J)]+1]=True
pos=np.where(g,-1.,np.where(l,1.,0.)); act=pos!=0; y=pos*r
def mes(nom,f):
    """mêmes calculs que juger(), sans rien inscrire"""
    G,G2=f(1).reindex(I).fillna(0),f(2).reindex(I).fillna(0); q=[mesures((Z+G)[a_:b_]) for a_,b_ in PERIODES]; d=[100*(x[0]-k[0]) for x,k in zip(q,REF)]; s=[sharpe(G[a_:b_][G[a_:b_].ne(0).cumsum()>0]) for a_,b_ in PERIODES[1:]]; f2=100*(mesures((Z+G2)["2011":])[0]-REF[0][0]); s3=sharpe(G["2023":])
    print(f"{nom:44s} ajoute {d[0]:+.1f} ({d[1]:+.1f} ; {d[2]:+.1f}) | perte max {100*q[0][2]:.1f} % contre {100*REF[0][2]:.1f} | Sharpe seul {s[0]:+.2f} {s[1]:+.2f}, 2023-26 {s3:+.2f} | frais x2 {f2:+.1f}",flush=True); return G
if __name__=="__main__":
    for co in(2.,3.,4.): G=mes(f"5 % de risque, frais {co} pb",poser(y,r,J,act,.095,co))
    G=mes("3 % de risque, frais 3 pb",poser(y,r,J,act,.095,3.,.03))
    mes("jour D seul, 5 %, frais 3 pb",poser(np.where(g,-r,np.nan),r,J,g,.048,3.)); mes("lendemain seul, 5 %, frais 3 pb",poser(np.where(l,r,np.nan),r,J,l,.048,3.))
    y2=np.r_[np.nan,y[:-1]]; i2=np.r_[False,act[:-1]]; p2=np.r_[0,pos[:-1]]; mes("un jour de retard (doit disparaitre)",poser(p2*r,r,J,i2,.095,3.))
    for h1,h2 in(("08:00","12:00"),("10:00","12:00"),("09:00","11:00"),("09:00","13:00"),("09:30","12:00"),("08:30","12:30")): x=m.r(a(J,h1,TZ["MX"]),a(J,h2,TZ["MX"])); mes(f"fenetre {h1}-{h2}, frais 3 pb",poser(pos*x,x,J,act,.095,3.))
    G=mes("REFERENCE 5 %, frais 3 pb",poser(y,r,J,act,.095,3.)); H=G.copy(); H[H.nlargest(5).index]=0; mes("sans les 5 meilleurs jours",lambda k:H); G.to_pickle(X+"data/mx_reference.pkl")
    w=taille(pd.Series(r,J),.095,.05)[act]; print("taille moyenne (x capital)",w.groupby(w.index.year).mean().round(2).to_dict()); print("gain % par an",(100*G["2011":].groupby(G["2011":].index.year).sum()).round(1).to_dict()); print("pire jour %.2f %%, recul seul %.1f %%"%(100*G.min(),100*((1+G).cumprod()/(1+G).cumprod().cummax()-1).min())); print("corrélations",{k:round(v,2) for k,v in ROBOT["2011":].corrwith(G["2011":]).items()})
    print("gain net par opération, frais 3 pb :",ligne(y-3e-4,act,an))
    # vrai contrat 6M à l'heure
    j=json.load(open(X+"data/6M.json"))["chart"]["result"][0]; s=pd.Series(j["indicators"]["quote"][0]["close"],pd.to_datetime(j["timestamp"],unit="s",utc=True)).dropna(); s=s[~s.index.duplicated()]; V=M(s,stale=75); J2=ouvres("MX","2024-01-01","2026-12-31"); D_=dates("MX",[T(y_,m_,17) for y_ in(2024,2025,2026) for m_ in range(1,13)],"suiv"); ii=J2.searchsorted(D_)
    v=1/(1+V.r(a(J2,"09:00",TZ["MX"]),a(J2,"12:00",TZ["MX"])))-1; c=m.r(a(J2,"09:00",TZ["MX"]),a(J2,"12:00",TZ["MX"])); k=np.isfinite(v)&np.isfinite(c); print("6M à l'heure depuis",s.index[0].date(),"corrélation avec le comptant %.3f"%np.corrcoef(v[k],c[k])[0,1]); A_,B_=[],[]
    for z in ii:
        if z+1<len(J2) and np.isfinite(v[z]) and np.isfinite(v[z+1]): A_.append(-v[z]); B_.append(v[z+1]); print("  ",J2[z].date(),"6M : jour D %+.0f, lendemain %+.0f"%(-1e4*v[z],1e4*v[z+1]),"| comptant %+.0f %+.0f"%(-1e4*c[z],1e4*c[z+1]))
    print("vrai 6M : jour D %+.1f pb (t %+.1f), lendemain %+.1f (t %+.1f), n %d"%(tpb(A_)[:2]+tpb(B_)[:2]+(len(A_),))); o=np.ones(len(J2),bool); o[ii.clip(0,len(J2)-1)]=False; o[(ii+1).clip(0,len(J2)-1)]=False; print("   autres jours 6M %+.1f"%(1e4*np.nanmean(v[o])))
    # cours de midi de la Fed avant 2011
    s=pd.to_numeric(pd.read_csv(X+"data/DEXMXUS.csv",index_col=0,parse_dates=True).iloc[:,0],errors="coerce").dropna(); q=np.log(s).diff()
    for a_,b_ in((1996,2002),(2003,2010),(2011,2026)):
        t_=dates("MX",[T(y_,m_,17) for y_ in range(max(a_,2001),b_+1) for m_ in range(1,13)],"suiv"); x=q.reindex(t_).dropna(); JJ=s.index; n_=q.reindex(JJ[(JJ.searchsorted(x.index)+1).clip(0,len(JJ)-1)]); ot=q[str(max(a_,2001)):str(b_)]; print(f"cours de midi {max(a_,2001)}-{b_} (11h Mexico) : veille->D {1e4*(x-ot.mean()).mean():+.1f} pb (t {tpb(x-ot.mean())[1]:+.1f}), D->lendemain {1e4*(n_-ot.mean()).mean():+.1f} (t {tpb(n_-ot.mean())[1]:+.1f})")
