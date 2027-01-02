from vague1 import *
R.update(V1=("USDCHF",1,"00:00","14:15",0,1.4,1.),V2=("USDCHF",-1,"14:15","22:55",0,1.4,1.)); S2=X+"data/res2.pkl"; RES2={}
def q3(nom,f):
    r=juger("monnaies "+nom,f); return r
def chf(v):
    p,sg,h1,h2,_,co,pp=R[v]; J=ouvres("CH"); J=J[J>="2001-01-03"]; A,B=a(J,h1,TZ["CH"]),a(J,h2,TZ["CH"]); mv=mm(p).r(A,B); y=sg*mv; g=np.isfinite(mv); an=J.year.to_numpy()
    print(f"\n=== {v} USDCHF {'acheter' if sg>0 else 'vendre'} {h1}->{h2}, tous les jours, {co} pb"); f=poser(y,mv,J,g,pp,co); res=q3(f"{v} franc {h1}-{h2} chaque jour",f); print("  brut",ligne(y,g,an)); RES2[v]=dict(J=J,mv=mv,y=y,f1=f(1),res=res)
def lendemain(r,parts=1,jugeur=True):
    p,sg,h1,h2,k,co,pp=R[r]; J,g=jours(r); mv=RES[r]["mv"] if len(RES[r]["mv"])==len(J) else mouvement(r,J); i=np.flatnonzero(g); g2=np.zeros(len(J),bool)
    for h in(1,2): z=i+h; g2[z[z<len(J)]]=True
    g2&=~g; y=-sg*mv; return J,g2,mv,y,poser(y,mv,J,g2,min(1,2*pp),co,.05/parts**.5)
if __name__=="__main__":
    RES=pickle.load(open(S,"rb"))
    chf("V1"); chf("V2")
    J,g,mv,y,f=lendemain("D01"); an=J.year.to_numpy(); print("\n=== V3 Mexique, deux jours apres les impots : acheter USDMXN"); q3("V3 Mexique lendemain des impots",f); print("  actifs",ligne(y,g,an)); print("  autres",ligne(y,~g,an)); print("  écart %+.1f pb t %+.2f"%welch(y[g],y[~g]))
    L=["D03","D04","D05","D06","D09","D11","D12","D13","D14","D15","D16","D17","D18"]; P=[lendemain(r,len(L)) for r in L]; print("\n=== V4 lendemain des impots, 13 pays"); q3("V4 lendemain des impots 13 pays",lambda k: sum(x[4](k) for x in P))
    for r,(J,g,mv,y,f) in zip(L,P): e=welch(y[g],y[~g]); print(f"   {r} {R[r][0]} actifs {tpb(y[g])[0]:+.1f} pb, autres {tpb(y[~g])[0]:+.1f}, écart {e[0]:+.1f} (t {e[1]:+.1f})")
    # Banque de Norvège
    import re,html
    t=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',open(X+"data/nb.html",errors="ignore").read()))); t=t[t.find("Jan Feb Mar"):t.find("Explanation")].replace("* Se annotasjon",""); M_={}
    for y_ in range(2000,2028):
        z=re.search(rf"\b{y_}\b((?: +-?\d+(?!\d))+?)(?= +{y_-1}\b| *×)",t); v=[int(x) for x in z[1].split()] if z else []
        for m,x in enumerate(v[:12],1): M_[(y_,m)]=x
    M_[(2021,11)]=-1700; A_=pd.Series(M_); print("\nmontants lus",len(A_),"ex. 2022",[M_.get((2022,m)) for m in range(1,13)],"2026",[M_.get((2026,m)) for m in range(1,13)])
    J=ouvres("NO","2010-11-15"); H=a(J,"14:15",TZ["NO"]); m=mm("EURNOK"); q=np.r_[np.nan,m.r(H[:-1],H[1:])+interets("EURNOK",H[:-1],H[1:])]; per=J.to_period("M"); der=pd.Series(J,J).groupby(per).max()
    for v,nom in(("V5","nouvelle du mois"),("V6","niveau")):
        pos=np.zeros(len(J))
        for (yy,mo),x in M_.items():
            pv=pd.Period(year=yy,month=mo,freq="M"); 
            if pv-1 not in der.index or pv not in der.index: continue
            i,j=J.searchsorted(der[pv-1]),J.searchsorted(der[pv]); pr=M_.get(((pv-1).year,(pv-1).month),x); s_=np.sign(x-pr) if v=="V5" else np.sign(x); pos[i+1:j+1]=s_      # x<0 : elle achete des couronnes, donc EURNOK vendu
        w=taille(pd.Series(q,J),1.); w=w.where(pd.Series(per,J).ne(pd.Series(per,J).shift())).ffill().fillna(0); ex=w*pos
        f=lambda k: attribuer((ex*np.nan_to_num(q)-ex.diff().abs().fillna(0)*2.25e-4*k).fillna(0),J); print(f"\n=== {v} Banque de Norvege, {nom} : jours acheteur EURNOK {(pos>0).sum()}, vendeur {(pos<0).sum()}"); res=q3(f"{v} Banque de Norvege {nom}",f); an=J.year.to_numpy(); print("  par jour, brut",ligne(pos*q,pos!=0,an)); RES2[v]=dict(f1=f(1),res=res)
    # impôts américains
    nyf=holidays.financial_holidays("NYSE",years=AN); FER["US"]={pd.Timestamp(d) for d in holidays.country_holidays("US",years=AN)}; TZ["US"]=NY; J=ouvres("US"); d=dates("US",[T(y_,m_,15) for y_,m_ in mois if m_ in(4,6,9,12)],"suiv"); g=J.isin(set(d)|set(decale("US",d,-1))|set(decale("US",d,-2))); A,B=a(J,"00:00",NY),a(J,"11:00",NY)
    Q=np.array([s_*mm(p).r(A,B) for p,s_ in(("EURUSD",-1),("GBPUSD",-1),("AUDUSD",-1),("NZDUSD",-1),("USDCAD",1),("USDCHF",1))]); mv=np.nanmean(Q,axis=0); an=J.year.to_numpy(); f=poser(mv,mv,J,g,.048,1.3); print("\n=== V7 acomptes d'impot americains : acheter le dollar"); q3("V7 acomptes d'impot americains",f); print("  actifs",ligne(mv,g,an)); print("  autres",ligne(mv,~g,an))
    pickle.dump(RES2,open(S2,"wb"))
