from regles import *
import pickle
S=X+"data/res1.pkl"; RES=pickle.load(open(S,"rb")) if os.path.exists(S) else {}
NOM=dict(D01="Mexique impots du 17",D02="Mexique paie de quinzaine",D03="Canada petrole du 25",D04="Canada fin de mois",D05="Suisse paie du 25",D06="Norvege impot petrolier D-2",D07="Norvege D-12 a D-2",D08="Norvege retour D-2 a D+3",D09="Suede impots 12 et 26",D10="Suede dividendes",D11="Pologne impots 20 et 25",D12="Hongrie impots 12 et 20 (entree 8h05, cotations)",D13="Tchequie impots 20 et 25",D14="Afrique du Sud fin de mois",D15="Turquie TVA",D16="Royaume-Uni impots 7 et 14",D17="Nouvelle-Zelande lait",D18="Australie BAS 28",D19="Euro echeances 10 15 fin")
def ligne(y,g,an): 
    return " | ".join(f"{i}-{str(j)[2:]} {m:+5.1f} (t {t:+.1f}, n {n})" for i,j in PER for m,t,n in [tpb(y[g&(an>=i)&(an<=j)])])
def une(r):
    p,sg,h1,h2,k,co,pp=R[r]; J,g=jours(r); an=J.year.to_numpy(); mv=mouvement(r,J); y=sg*mv
    f=poser(y,mv,J,g,pp,co); print(f"\n=== {r} {p} {NOM[r]} : {'acheter' if sg>0 else 'vendre'} {h1}->{h2}, frais {co} pb"); res=juger(f"monnaies {r} {NOM[r]}",f)
    print("  actifs brut  ",ligne(y,g,an)); print("  autres jours ",ligne(y,~g,an)); q=an>=2011
    o=[welch(y[g&(an>=i)&(an<=j)],y[~g&(an>=i)&(an<=j)]) for i,j in PER if np.isfinite(y[g&(an>=i)&(an<=j)]).sum()>20]; e=welch(y[g],y[~g]); print("  ecart actif - autres, total %+.1f pb t %+.2f ; par periode "%e," ".join("%+.1f (%+.1f)"%x for x in o))
    ii=np.flatnonzero(g); pr={}
    for h in range(-5,6):
        z=ii+h; z=z[(z>=0)&(z<len(J))]; pr[h]=tpb(y[z][an[z]>=2011])
    print("  profil 2011-26, jour relatif (pb, t) :"," ".join(f"{h:+d}:{m:+.1f}({t:+.1f})" for h,(m,t,_) in pr.items()))
    dec=lambda h,d: (pd.Timestamp("2000-01-01 "+h)+pd.Timedelta(minutes=d)).strftime("%H:%M")
    v=[("sortie -30",dict(s=dec(h2,-30))),("sortie +30",dict(s=dec(h2,30))),("sortie +60",dict(s=dec(h2,60))),("entree +3h" if h1<"08" else "entree +1h",dict(e=dec(h1,180 if h1<"08" else 60)))]
    print("  voisins 2011-26 :"," ; ".join("%s %+.1f (t %+.1f)"%((n,)+tpb((sg*mouvement(r,J,**kk))[g&q])[:2]) for n,kk in v))
    RES[r]=dict(J=J,g=g,mv=mv,y=y,f1=f(1),f2=f(2),res=res); pickle.dump(RES,open(S,"wb"))
def multi(r,k1,k2,sg,pp,co=4.5):
    """position de plusieurs jours sur EURNOK, une par échéance"""
    c,d=ech("D06"); J=ouvres("NO"); d=d[(d>="2010-11-01")]; A=decale(c,d,k1); B=decale(c,d,k2); ok=B<=J[-1]; A,B=A[ok],B[ok]; m=mm("EURNOK")
    # gains quotidiens 14h15 -> 14h15 avec intérêts, position = 1 entre A (exclu) et B (inclus)
    H=a(J,"14:15",TZ["NO"]); q=np.r_[np.nan,m.r(H[:-1],H[1:])+interets("EURNOK",H[:-1],H[1:])]; pos=np.zeros(len(J)); fr=np.zeros(len(J))
    for x,z in zip(A,B):
        i,j=J.searchsorted(x),J.searchsorted(z); pos[i+1:j+1]=1; fr[i+1]+=co/2; fr[j]+=co/2
    w=taille(pd.Series(q,J),1.); w=w.where(pd.Series(pos,J).diff().ne(0)).ffill()          # taille fixée à l'entrée
    f=lambda F: attribuer((w*pos*(sg*np.nan_to_num(q)-fr*1e-4*F)).fillna(0),J)
    print(f"\n=== {r} EURNOK {NOM[r]} : {'acheter' if sg>0 else 'vendre'}, frais {co} pb"); res=juger(f"monnaies {r} {NOM[r]}",f)
    tr=np.array([sg*np.nansum(q[J.searchsorted(x)+1:J.searchsorted(z)+1]) for x,z in zip(A,B)]); an=B.year.to_numpy(); print("  par échéance, brut, intérêts compris :",ligne(tr,np.ones(len(tr),bool),an))
    au=pos==0; print("  par jour : actifs %+.2f pb (t %+.1f) ; autres %+.2f pb (t %+.1f)"%(tpb(sg*q[pos==1])[:2]+tpb(sg*q[au])[:2]))
    RES[r]=dict(J=J,g=pos==1,mv=q,y=sg*q,f1=f(1),f2=f(2),res=res); pickle.dump(RES,open(S,"wb"))
if __name__=="__main__":
    for r in sys.argv[1:]:
        if r in RES and "force" not in sys.argv: continue
        if r=="D07": multi(r,-12,-2,-1,.3)
        elif r=="D08": multi(r,-2,3,1,.15)
        elif r in R: une(r)
