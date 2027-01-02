from vague1 import *
def ligne(nom,f):
    ok,d_,s=juger("CONTROLE "+nom,f,montrer=False); t=f.t; pb=[1e4*t[(t.index.year>=i)&(t.index.year<=j)].mean() for i,j in PER[1:]]; g=(Z+f(1))["2011":]; 
    print(f"{nom:52s} brut pb {pb[0]:+5.1f} {pb[1]:+5.1f} {pb[2]:+5.1f} | S {s[0]:+.2f} {s[1]:+.2f} | ajoute {d_[0]:+.1f} ({d_[1]:+.1f} {d_[2]:+.1f}) perte {100*mesures(g)[2]:.1f} {'passe' if ok else ''}",flush=True); return f
def annees(f):
    o=f(1); print("   % par an",(100*o[o.index.year>=2009].groupby(o[o.index.year>=2009].index.year).sum()).round(1).to_dict()); print("   corrélations",ROBOT["2011":].drop(columns=["cash"]).corrwith(o["2011":]).round(2).to_dict())
    gl=prix(["GLD"]).GLD.pct_change(fill_method=None); print("   corrélation GLD",round(o["2011":].corr(gl["2011":]),2)); h=o["2011":].copy(); i=h.nlargest(5).index; print("   5 meilleurs jours",{str(k.date()):round(100*v,1) for k,v in h[i].items()})
    b=o.copy(); b[i]=0; s=lambda k:b; juger("CONTROLE sans les 5 meilleurs jours",s)
c=lambda h,plus=0,dj=0: a(CNJ,h,CN,dj,plus)
def cn(h1="09:00",h2="15:30",jrs=cny,ret=1,p=.04,act=G): x=R_(act,c(h1,ret),c(h2,ret-1)); return regle(CNJ,jrs,x,x,COUT[act],p)
def avant(n,dec=0):
    z=np.zeros(len(CNJ)); i=np.flatnonzero(np.diff(np.r_[0,cny])==1)
    for k in i: z[max(k+10-n+dec,0):k+10+dec]=1
    return z
if __name__=="__main__":
    print("=== F12"); ligne("F12 règle",cn()); annees(cn())
    ligne("F12 un jour plus tard",cn(jrs=avant(10,1))); ligne("F12 exécution 5 min plus tard",cn(ret=6))
    for n in (5,7,15,20): ligne(f"F12 {n} jours avant",cn(jrs=avant(n),p=n/250))
    for h1,h2 in (("09:30","15:30"),("10:00","15:30"),("08:30","15:30"),("09:00","15:00"),("09:00","16:00"),("09:00","14:15")): ligne(f"F12 {h1}-{h2}",cn(h1,h2))
    ligne("F12 témoin : séances 11 à 20 avant",cn(jrs=avant(20)-avant(10)))
    x=pd.Series(R_(G,c("09:00",1),c("15:30")),CNJ); q=cny==1; print("   autres jours, même fenêtre : %.1f pb ; F12 %.1f pb ; écart t %.2f"%(1e4*x[~q].mean(),1e4*x[q].mean(),(x[q].mean()-x[~q].mean())/(x[q].std()/q.sum()**.5))); jf=(CNJ.month<=2)&~q; print("   autres jours de janvier-février %.1f pb"%(1e4*x[jf].mean()))
    print("   moyenne par an pb",(1e4*x[q].groupby(x[q].index.year).mean()).round(0).to_dict())
    print("=== F17"); ligne("F17 règle",f17); annees(f17); ligne("F17 or seul",fo); ligne("F17 argent seul",fa)
    def reg(p,h,av=60,ap_=120,k=1.,ret=1,veille=False):
        y=R_(p,N(h,ret),N(h,ap_+ret-1)); s=-seuil(R_(p,N(h,-av),N(h)),k); s=np.r_[0,s[:-1]] if veille else s; return regle(NYJ,s,y,y,COUT[p],.3)
    def deux(nom,**k):
        A,B=reg(G,k.pop("hg","13:30"),**k),reg(A_,k.pop("ha","13:25"),**k); f=lambda z:(A(z)+B(z))/2; f.t=pd.concat([A.t,B.t]).sort_index(); f.cout=1.75e-4; return ligne("F17 "+nom,f)
    for nom,k in (("exécution 5 min plus tard",dict(ret=6)),("signal de la veille",dict(veille=True)),("seuil 0,75",dict(k=.75)),("seuil 1,25",dict(k=1.25)),("seuil 1,5",dict(k=1.5)),("pression 30 min",dict(av=30)),("pression 45 min",dict(av=45)),("pression 90 min",dict(av=90)),("sortie 1 h",dict(ap_=60)),("sortie 1 h 30",dict(ap_=90)),("sortie 3 h",dict(ap_=180))): deux(nom,**k)
    for h in ("10:30","11:30","12:30","14:30"):
        A,B=reg(G,h),reg(A_,h); f=lambda z,A=A,B=B:(A(z)+B(z))/2; f.t=pd.concat([A.t,B.t]).sort_index(); f.cout=1.75e-4; ligne(f"F17 témoin à {h} (pas de règlement)",f)
