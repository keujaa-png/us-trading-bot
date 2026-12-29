"""Limiter les pertes : règles fixées AVANT de voir les résultats (30 déc. 2026). Référence = version en ligne (final2011.jouer).
Retenue si : perte max 2011-2026 réduite d'au moins 3 points, moins de 1,5 point/an perdu sur CHACUNE des deux moitiés (2011-18, 2019-26),
et perte max pas pire de plus d'1 point sur 2000-2010 (jamais utilisé pour choisir)."""
from final2011 import *
d2=yf.download(["HYG","LQD","VWO","BND","AGG","DBMF","USMV"],start="1999-01-01",auto_adjust=True,progress=False).Close.reindex(I).ffill()
bas=yf.download("^TNX",start="1999-01-01",progress=False)
def cible2(taux=None,def_=("IEF","BIL"),dm=.5,lev=.25,sect=None,stop=None,top=3,pmin=None,quot=False):
    """taux(j) : part (0 à 1) de chaque poche SSO/QLD ; sect(j) : part des secteurs gardée ; stop : vend l'ETF x2 si l'indice perd x % depuis son plus haut depuis l'entrée ; quot : ajuste chaque jour (sinon fin de semaine)."""
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3; b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126)); up={"SPY":s200,"QQQ":q200}; tx_=taux or (lambda a,j:float(up[a].at[j]))
    def f(j,sem,mois,e):
        ch=False
        if mois:
            x=sc.loc[j]; w={}
            for a in x[bs.OFFENSIVE].dropna().nlargest(top).index: d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+dm/top
            e['dm']=w; ch=True
        if sem or quot:
            n={a:round(tx_(a,j),2) for a in up}
            if stop and 'stop' in e:
                for a in up:
                    if e['stop'].get(a) and up[a].at[j]: n[a]=0. if C[a].at[j]<e['haut'].get(a,0)*(1-stop/2) else n[a]; e['stop'][a]=n[a]==0.
            if n!=e.get('t'): e['t']=n; ch=True
        if stop and 't' in e:
            e.setdefault('haut',{}); e.setdefault('stop',{})
            for a in up:
                e['haut'][a]=max(e['haut'].get(a,0),C[a].at[j]) if e['t'][a]>0 or e['stop'].get(a) else 0
                if e['t'][a]>0 and C[a].at[j]<e['haut'][a]*(1-stop): e['t']={**e['t'],a:0.}; e['stop'][a]=True; ch=True
        s=1. if sect is None else round(sect(j),2)
        if s!=e.get('s'): e['s']=s; ch=True
        if not ch or 'dm' not in e or 't' not in e: return None
        w={a:p*s for a,p in e['dm'].items()}; r=dm*(1-s); 
        if r>0: w["BIL"]=w.get("BIL",0)+r
        for a,etf in (("SPY","SSO"),("QQQ","QLD")):
            p=e['t'][a]; w[etf]=w.get(etf,0)+lev*p; d=def_[0] if b126.at[j] else def_[1]; w[d]=w.get(d,0)+lev*(1-p)
        r=1-sum(w.values()); w["BIL"]=w.get("BIL",0)+max(r,0); return {a:p for a,p in w.items() if p>1e-9}
    return f
mm={a:pd.concat([C[a]>C[a].rolling(n).mean() for n in (100,150,200,250)],axis=1).mean(axis=1) for a in ("SPY","QQQ")}; vq={a:R[a].rolling(20).std()*252**.5 for a in ("SPY","QQQ")}; up={"SPY":s200,"QQQ":q200}
hy=(C.assign(h=d2.HYG).h>d2.HYG.rolling(200).mean()).where(d2.HYG.rolling(200).mean().notna(),True).astype(bool); can=((d2.VWO.pct_change(126)>0)|d2.VWO.pct_change(126).isna())
def frein(y,seuil,garde,retour):                           # coupe une partie de tout quand le compte est sous son sommet
    s,e,h,o=1.,1.,1.,[]
    for r in y.to_numpy():
        o.append(s*r-0); e*=1+s*r; h=max(h,e); n=s
        if s==1. and e<h*(1-seuil): n=garde
        elif s<1. and e>h*(1-retour): n=1.
        if n!=s: e*=1-abs(n-s)*1e-3; o[-1]-=abs(n-s)*1e-3
        s=n
    return pd.Series(o,y.index)
def ciblevol(y,cv,n=20):
    v=y.rolling(n).std()*252**.5; s=(cv/v).clip(upper=1).shift(1).fillna(1); s=(s*10).round()/10; return s*y-s.diff().abs().fillna(0)*1e-3
A={}; V=lambda nom,**k:base(nom,cible2(**k)); J=lambda **k:jouer(depuis='2000',**k); ref=J()
A['Frein : -10 % sous le sommet, tout réduit de moitié']=frein(ref,.10,.5,.05); A['Frein : -15 %, tout réduit de moitié']=frein(ref,.15,.5,.075); A['Frein : -10 %, tout arrêté']=frein(ref,.10,0.0001,.05)
A['Risque total plafonné à 20 % par an']=ciblevol(ref,.20); A['Risque total plafonné à 15 % par an']=ciblevol(ref,.15)
A['Tendance sur 4 moyennes (100 à 250 j), sortie par étapes']=J(b=V('mm4',taux=lambda a,j:mm[a].at[j])); A['Idem, ajustée chaque jour']=J(b=V('mm4q',taux=lambda a,j:mm[a].at[j],quot=True))
A['Levier réduit si l\'indice est agité (cible 15 %)']=J(b=V('vt',taux=lambda a,j:float(up[a].at[j])*min(1.,.15/vq[a].at[j]) if vq[a].at[j]>0 else 0.)); A['Stop : vendre SSO/QLD si l\'indice perd 8 % du sommet']=J(b=V('st8',stop=.08)); A['Stop : 5 %']=J(b=V('st5',stop=.05))
A['Pas de levier si obligations risquées en baisse (HYG)']=J(b=V('hyg',taux=lambda a,j:float(up[a].at[j] and hy.at[j]))); A['Levier moitié si émergents en baisse 6 mois']=J(b=V('can',taux=lambda a,j:float(up[a].at[j])*(1. if can.at[j] else .5)))
A['Secteurs réduits de moitié si S&P en baisse']=J(b=V('sec',sect=lambda j:1. if s200.at[j] else .5)); A['5 secteurs au lieu de 3']=J(b=V('t5',top=5)); A['Levier x1,5 : 19 % + 19 % au lieu de 25 + 25']=J(b=V('l19',lev=.1875)); A['Levier de moitié : 12,5 % + 12,5 %']=J(b=V('l12',lev=.125))
def melange(p,x): b=B0(); r,mg=b; return ((1-p)*r+p*R[x].reindex(r.index).fillna(0),mg*(1-p)+p*.5)
A['15 % d\'or en permanence']=J(b=melange(.15,'GLD')); A['15 % d\'obligations IEF']=J(b=melange(.15,'IEF')); A['20 % moitié or, moitié IEF']=J(b=(lambda a,b:((a[0]+b[0])/2,(a[1]+b[1])/2))(melange(.2,'GLD'),melange(.2,'IEF')))
haut=s200.reindex(i).fillna(False); 
def soirfiltre(cond):
    y,d=jouer(depuis='2000',det=True); c=cond.reindex(i).shift(1).fillna(False).astype(bool); return y-d.soir.where(~c,0)
A['Achat du soir seulement si S&P en hausse']=soirfiltre(s200); A['Achat du soir seulement si S&P ou Nasdaq en hausse']=soirfiltre(s200|q200)
A['Sortie des ETF x2 le jour même']=J(b=base('sortie',cible(sortie=True)))
if __name__=="__main__":
    P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010')); mr=[m(ref[a:b]) for a,b in P]; ul=lambda x:(lambda e:((e/e.cummax()-1)**2).mean()**.5)((1+x).cumprod())
    print(f"{'':58s} 2011-26 /an, perte, S, ulcère | moitiés /an | 2000-10 /an, perte | 2015 2020 2022 2025 | pertes >15 %")
    def lig(n,x):
        q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g1,g2=100*(q[1][0]-mr[1][0]),100*(q[2][0]-mr[2][0]); dv=100*(q[3][2]-mr[3][2]); ok='<<< RETENUE' if dp>=3 and g1>-1.5 and g2>-1.5 and dv>=-1 else ''
        z=x['2011':]; e=(1+z).cumprod(); dd=e/e.cummax()-1; k=((dd<-.15)&(dd.shift(1)>=-.15)); eps=0; dedans=False
        for v in dd:
            if v<-.15 and not dedans: eps+=1; dedans=True
            elif v>-.001: dedans=False
        print(f"{n:58s} {q[0][0]:+.1%} {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} U {ul(z):.1%} | {g1:+.1f} {g2:+.1f} | {q[3][0]:+.1%} {q[3][2]:.0%} ({dv:+.0f}) | "+" ".join(f"{(1+x[str(y_)]).prod()-1:+.0%}" for y_ in (2015,2020,2022,2025))+f" | {eps} {ok}")
    lig('RÉFÉRENCE (en ligne)',ref); [lig(n,x) for n,x in A.items()]
    print('\nDBMF 20 % depuis 2019-05 :'); r,mg=B0(); z=J(b=(.8*r+.2*d2.DBMF.pct_change().reindex(r.index).fillna(0),mg*.8+.1))['2019-05-10':]; print(f(z),'| sans',f(ref['2019-05-10':]))
