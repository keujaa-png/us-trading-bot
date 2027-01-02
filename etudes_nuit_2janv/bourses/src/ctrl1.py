"""Contrôles fixés d'avance : B09 (dividendes japonais) et B15 (retour de fête). Correction de B07/B08 pour Hong Kong (prix de 13h00 absent à cause de la pause)."""
import warnings; warnings.filterwarnings("ignore")
from vague1 import *
j=jours("JP"); pj=prec("JP",j); C=T("JP",j,"C"); c=CAL["JP"]
def dates09(dec=0,quoi="tout"):
    s=np.zeros(len(j))
    for y in range(2011,2027):
        if quoi in("tout","droit"):
            for mo in(3,9):
                q=c[(c.year==y)&(c.month==mo)]; n=2 if pd.Timestamp(y,mo,25)>=pd.Timestamp("2019-07-16") else 3; s[j==c[c.get_loc(q[-1-n])+dec]]=1
        if quoi in("tout","juillet"):
            for dd in(8,10): d=pd.Timestamp(y,7,dd); s[j==c[c.searchsorted(d,"right")-1+dec]]=-1
    return s
def res(nom,L):
    idee=combiner(L); ok,d,s=juger("bourses CONTROLE "+nom,idee,montrer=False); z=pd.concat([t.table() for t in L]); z=z[z.index>="2011"]; o=[]
    for a_,b_ in PER: x=z.sort_index()[a_:b_]; o.append(f"{1e4*x.x.mean():+6.1f} ({len(x)})" if len(x) else "-")
    v=z.groupby(z.index).x.mean(); print(f"{nom:58s} ajoute {d[0]:+.1f} ({d[1]:+.1f} {d[2]:+.1f}) S [{s[0]:+.2f} {s[1]:+.2f}] | pb {' | '.join(o)} | t {v.mean()/v.std()*len(v)**.5:+.2f} {'ok' if ok else ''}",flush=True); return idee,z
if __name__=="__main__":
    print("== B09"); b9=lambda s,A="12:31",k=10,p=.016: [Trade("JP",j,s,a(j,A,TK) if isinstance(A,str) else A,mn(C,k),p)]
    i9,z9=res("B09 règle",b9(dates09())); res("B09 dernier jour avec droit seul",b9(dates09(0,"droit"),p=.008)); res("B09 8 et 10 juillet seuls",b9(dates09(0,"juillet"),p=.008))
    res("B09 un jour plus tard",b9(dates09(1))); res("B09 un jour plus tôt",b9(dates09(-1))); res("B09 5 min de retard entrée et sortie",b9(dates09(),"12:36",14))
    for A in("10:00","11:30","13:00","14:00"): res("B09 entrée "+A,b9(dates09(),A))
    for k in(-30,-10,0,5): res(f"B09 sortie clôture {k:+d} min",b9(dates09(),"12:31",k))
    g=i9(1); print("par an, points de capital",(100*g.groupby(g.index.year).sum())[lambda x:x.index>=2011].round(2).to_dict()); print(z9.assign(pb=1e4*z9.x)[["pb","w"]].round(1).T.to_string())
    h=g.copy(); h[h.nlargest(5).index]=0; juger("bourses CONTROLE B09 sans les 5 meilleurs jours",lambda f:h); print("corr",ROBOT["2011":].corrwith(g["2011":]).round(2).to_dict())
    # tirage au hasard : mêmes heures, mêmes mois (mars, septembre, juillet), jours voisins à +-15 séances, même sens
    r=pd.Series(U["JP"].r(a(j,"12:31",TK),mn(C,10)),j); s=dates09(); rng=np.random.default_rng(1); v=np.nanmean((s*r.to_numpy())[s!=0]); k=np.flatnonzero(s); S=[]
    for _ in range(5000):
        t=[]; 
        for q in k:
            o=q+rng.choice([x for x in range(-15,16) if abs(x)>1]); 
            if 0<=o<len(j): t.append(s[q]*r.iloc[o])
        S.append(np.nanmean(t))
    S=np.array(S); print(f"B09 réel {1e4*v:.1f} pb ; hasard voisin moyenne {1e4*S.mean():.1f}, 99e centile {1e4*np.quantile(S,.99):.1f}, part au-dessus {np.mean(S>=v):.4f} ; tous les jours acheter {1e4*r.mean():.1f} pb")
    print("== B15")
    def b15(ms=YH,seuil=0,k1=30,k2=31,sortie="C",plus=0,fete=True,retard=0,nmin=1):
        L=[]
        for m in ms:
            k=jours(m); pk=prec(m,k); nb=I.searchsorted(k,"left")-I.searchsorted(pk,"right"); x=mouv(m,T(m,pk,"C"),a(k,OUV[m],TZ[m],0,k1)); e=(nb>=nmin) if fete else (nb==0); s=signe(x,seuil)*e
            if retard: s=np.r_[np.zeros(retard),s[:-retard]]
            L.append(Trade(m,k,s,a(k,OUV[m],TZ[m],0,k2),T(m,k,sortie,plus=plus),.04 if fete else 1,nuit=(pk,k)))
        return L
    i15,z15=res("B15 règle",b15()); res("B15 placebo : jours ordinaires",b15(fete=False)); res("B15 un jour plus tard, même sens",b15(retard=1)); res("B15 5 min de retard",b15(k2=36,plus=5))
    for k1 in(15,45,60,90): res(f"B15 signal à ouverture + {k1}",b15(k1=k1,k2=k1+1))
    for pl in(-60,-30,-10): res(f"B15 sortie clôture {pl}",b15(plus=pl))
    for q in(.0025,.005,.01): res(f"B15 seuil {q:.2%}",b15(seuil=q))
    res("B15 au moins 2 séances US manquées",b15(nmin=2))
    for m in YH: res("B15 "+m+" seul",b15([m])); res("B15 placebo ordinaires "+m,b15([m],fete=False))
    g=i15(1); print("par an",(100*g.groupby(g.index.year).sum())[lambda x:x.index>=2011].round(2).to_dict()); h=g.copy(); h[h.nlargest(5).index]=0; juger("bourses CONTROLE B15 sans les 5 meilleurs jours",lambda f:h); print("corr",ROBOT["2011":].corrwith(g["2011":]).round(2).to_dict())
