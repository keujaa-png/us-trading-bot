"""Macro et réglages jamais essayés sur les autres stratégies (31 déc. 2026). Règles écrites AVANT les résultats, aucun réglage ensuite.
Référence = version en ligne depuis le 31 déc. (zone avec sortie au VWAP). Données macro : Fed de Saint-Louis, décalées à leur vraie date de publication.
RETENUE « gain » : +1 point/an au moins sur 2011-26, gain sur CHACUNE des moitiés (2011-18, 2019-26), perte max pas pire de plus de 0,5 point, 2000-2010 pas moins rentable de plus de 0,5 point.
RETENUE « sécurité » : perte max réduite d'au moins 2 points, moins d'1 point/an perdu sur CHACUNE des moitiés, 2000-2010 pas pire."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from candidats import *
import nouvelles as NV
sys.stdout=_o
F2.monter=monter_('A')
def fred(s,retard):
    x=pd.read_csv(f'/tmp/macro/{s}.csv',index_col=0,parse_dates=True).iloc[:,0]; x=pd.to_numeric(x,errors='coerce').dropna(); x.index=x.index+retard; x=x[~x.index.duplicated(keep='last')]; return x.reindex(x.index.union(I)).ffill().reindex(I)
bd=pd.tseries.offsets.BDay
t2=fred('DGS2',bd(1)); reel=fred('DFII10',bd(1)); courbe=fred('T10Y3M',bd(1)); bilan=fred('WALCL',bd(2)); liq=bilan-fred('WTREGEN',bd(2)).fillna(0)-1000*fred('RRPONTSYD',bd(1)).fillna(0)
cho=pd.read_csv('/tmp/macro/UNRATE.csv',index_col=0,parse_dates=True).iloc[:,0].dropna(); cho_b=(cho<=cho.rolling(12).mean()); cho_b.index=cho_b.index+pd.DateOffset(months=1,days=9); cho_b=cho_b.astype(float).reindex(cho_b.index.union(I)).ffill().reindex(I).fillna(1)>0
dx=yf.download('DX-Y.NYB',start='1998-01-01',auto_adjust=True,progress=False,multi_level_index=False).Close.reindex(I).ffill()
oui=lambda s,*src: s.where(pd.concat([x.notna() for x in src],axis=1).all(axis=1) if src else s.notna(),True).astype(bool)
mm=lambda x,n:x.rolling(n).mean()
# Fed dure / souple : variation du taux 2 ans le jour de la réunion (connue le lendemain), valable jusqu'à la réunion suivante
raw=pd.to_numeric(pd.read_csv('/tmp/macro/DGS2.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').reindex(I).ffill(); choc=(raw-raw.shift(1)).reindex(NV.fomc); choc=choc[choc.index<=I[-1]]; ton=choc.reindex(I).ffill().shift(1)
print('réunions de la Fed',len(choc),'| dures (2 ans +0,05 pt ou plus)',int((choc>=.05).sum()),'| souples (-0,05 ou moins)',int((choc<=-.05).sum()))
BONS={'Dollar sous sa moyenne 200 j':oui(dx<mm(dx,200),mm(dx,200)),'Dollar : pas de hausse > 4 % en 3 mois (« moon »)':oui(dx/dx.shift(63)-1<=.04,dx.shift(63)),
 'Taux 2 ans sous sa moyenne 200 j':oui(t2<mm(t2,200),mm(t2,200)),'Taux 2 ans : pas de hausse > 0,5 pt en 3 mois':oui(t2-t2.shift(63)<=.5,t2.shift(63)),
 'Dernière Fed pas dure':oui(ton<.05,ton),'Bilan de la Fed pas en baisse sur 3 mois':oui(bilan>=bilan.shift(63),bilan.shift(63)),'Liquidité nette pas en baisse sur 3 mois':oui(liq>=liq.shift(63),liq.shift(63)),
 'Taux réel 10 ans : pas de hausse > 0,4 pt en 3 mois':oui(reel-reel.shift(63)<=.4,reel.shift(63)),'Courbe des taux pas inversée':oui(courbe>=0,courbe),'Chômage pas en hausse':cho_b}
fav={'Fed imprime (bilan > +2 % en 3 mois)':(bilan/bilan.shift(63)-1>.02),'Dernière Fed souple':(ton<=-.05),'Dollar ET taux 2 ans sous leur moyenne 200 j':(dx<mm(dx,200))&(t2<mm(t2,200)),'Liquidité nette en hausse > 2 % en 3 mois':(liq/liq.shift(63)-1>.02)}
def Bfort(nom,vert):
    """Mêmes parts qu'en ligne, mais UPRO/TQQQ (x3) au lieu de SSO/QLD (x2) les semaines où le signal macro est favorable et les deux filtres bons."""
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3; b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126)); v=vert.reindex(I).fillna(False).astype(bool)&h&e
    def f(j,sem,mois,e_):
        ch=False
        if mois:
            x=sc.loc[j]; w={}
            for a in x[bs.OFFENSIVE].dropna().nlargest(3).index: d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+.5/3
            e_['dm']=w; ch=True
        if sem:
            n=({a:round(F2_(a,j),2) for a in x2},bool(v.at[j]))
            if n!=e_.get('t'): e_['t']=n; ch=True
        if not ch or 'dm' not in e_ or 't' not in e_: return None
        w=dict(e_['dm'])
        for a in x2: p=e_['t'][0][a]; etf=(x3 if e_['t'][1] else x2)[a]; w[etf]=w.get(etf,0)+.25*p; d="IEF" if b126.at[j] else "BIL"; w[d]=w.get(d,0)+.25*(1-p)
        return {a:p for a,p in w.items() if p>1e-9}
    return base(nom,f)
F2_=lambda a,j,c=.5:U(a,j)*max(0.,1-c*sum(not x.at[j] for x in (h,e)))
D={}
if __name__=="__main__" or True:
  pass
for k,(n,x) in enumerate(BONS.items()): D['A. 3e filtre : '+n]=JJ(res(B(f'mac{k}',.5,[x]),GI(.2)))
D['A. Tous les filtres macro ensemble (majorité de 10)']=JJ(res(B('macT',.5,[pd.concat(BONS.values(),axis=1).mean(axis=1)>=.5]),GI(.2)))
for k,(n,x) in enumerate(fav.items()): D['B. Levier x3 quand : '+n]=JJ(res(Bfort(f'fav{k}',x),GI(.2)))
def reserve(gld,ief):
    r,mg=b0; q=lambda s:s.reindex(I).shift(1).fillna(True).astype(bool); c=lambda s:s.reindex(I).astype(float).diff().abs().fillna(0)*5e-4*.1
    rr=.1*R.GLD.where(q(gld),R.BIL)+.1*R.IEF.where(q(ief),R.BIL)-c(gld)-c(ief); return (.8*r+rr.reindex(r.index).fillna(0),mg*.8+.1)
vrai=pd.Series(True,I); D['C. Réserve : obligations seulement si taux 2 ans sous sa moyenne']=JJ(reserve(vrai,BONS['Taux 2 ans sous sa moyenne 200 j'])); D['C. Réserve : or seulement si dollar sous sa moyenne']=JJ(reserve(BONS['Dollar sous sa moyenne 200 j'],vrai)); D['C. Réserve : or seulement si taux réel ne bondit pas']=JJ(reserve(BONS['Taux réel 10 ans : pas de hausse > 0,4 pt en 3 mois'],vrai))
refm,dt=jouer(depuis='2000',b=bon,zexpo=ZR,det=True); est=pd.Series(I.isin(NV.fomc),I).reindex(i); emploi=pd.Series((I.weekday==4)&(I.day<=7),I).reindex(i)
D['D. Pas de zone le jour de la Fed']=refm-dt.zone.where(est,0); D["D. Pas de zone le jour de l'emploi (1er vendredi)"]=refm-dt.zone.where(emploi,0); D["D. Pas d'achat du soir la veille de la Fed"]=refm-dt.soir.where(est,0); D["D. Pas d'achat du soir la veille de l'emploi"]=refm-dt.soir.where(emploi,0); D["D. Pas d'achat du soir après une Fed dure"]=refm-dt.soir.where((ton>=.05).reindex(i),0)
# E. autres stratégies, réglages jamais essayés
def dm_decale(nom,k,poids=False):
    """Classement des secteurs le k-ième jour de Bourse avant la fin du mois (0 = dernier jour, en ligne). poids : parts selon l'inverse de l'agitation (63 j)."""
    sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3; b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126)); g=pd.Series(range(len(I)),I).groupby(I.to_period('M')); rs_=g.transform('size')-1-g.cumcount(); jour=set(I[rs_==k]); vol=R.rolling(63).std()
    def f(j,sem,mois,e_):
        ch=False
        if j in jour:
            x=sc.loc[j]; w={}; tops=list(x[bs.OFFENSIVE].dropna().nlargest(3).index); iv=(1/vol.loc[j,tops]) if poids else pd.Series(1.,tops); iv=iv/iv.sum()*.5
            for a in tops: d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+iv[a]
            e_['dm']=w; ch=True
        if sem:
            n={a:round(F2_(a,j),2) for a in x2}
            if n!=e_.get('t'): e_['t']=n; ch=True
        if not ch or 'dm' not in e_ or 't' not in e_: return None
        w=dict(e_['dm'])
        for a,etf in x2.items(): p=e_['t'][a]; w[etf]=w.get(etf,0)+.25*p; d="IEF" if b126.at[j] else "BIL"; w[d]=w.get(d,0)+.25*(1-p)
        return {a:p for a,p in w.items() if p>1e-9}
    return base(nom,f)
bd_={k:dm_decale(f'dec{k}',k) for k in (0,5,10,15)}
for k,b_ in bd_.items(): D[f'E. Dual Momentum classé {k} jours avant la fin du mois']=JJ(res(b_,GI(.2)))
moy=(sum(b_[0] for b_ in bd_.values())/4,sum(b_[1] for b_ in bd_.values())/4); D['E. Dual Momentum en 4 quarts, un par semaine']=JJ(res(moy,GI(.2)))
D["E. Secteurs pesés selon l'inverse de leur agitation"]=JJ(res(dm_decale('inv',0,True),GI(.2)))
prof=((Q-L.QQQ)/(H.QQQ-L.QQQ)); D['E. Soir : 1,5x si QQQ finit dans les 10 % du bas']=JJ(sexpo=(1+.5*(prof<.1)).reindex(i)); D['E. Soir : 0,5x si le S&P est sous sa moyenne 200 j']=JJ(sexpo=(1-.5*(~s200)).reindex(i)); D['E. Soir : 1,5x si le S&P est sous sa moyenne 200 j']=JJ(sexpo=(1+.5*(~s200)).reindex(i))
D['E. VIXY : seulement si alerte 2 jours de suite']=JJ(vixy=VX.where(al&al.shift(1).fillna(False).astype(bool),0)); D['E. VIXY : seulement 5 premiers jours de l\'alerte']=JJ(vixy=VX.where(al&(al.groupby((~al).cumsum()).cumsum()<=5),0)); D['E. VIXY : seulement si VIX monte sur 5 jours']=JJ(vixy=VX.where(C['^VIX']>C['^VIX'].shift(5),0))
D['(contrôle : même calcul, sans changement)']=JJ(res(dm_decale('dec0b',0),GI(.2)))
ref=JJ(); P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010')); mr=[m(ref[a:b]) for a,b in P]
if __name__=="__main__":
    print(f"EN LIGNE {mr[0][0]:+.1%} perte {mr[0][2]:.1%} S {mr[0][1]:.2f} | 2000-10 {mr[3][0]:+.1%} {mr[3][2]:.0%}")
    for n,x in D.items():
        q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g=[100*(q[k][0]-mr[k][0]) for k in range(4)]; dv=100*(q[3][2]-mr[3][2])
        ok='<<< GAIN' if g[0]>=1 and g[1]>0 and g[2]>0 and dp>=-.5 and g[3]>=-.5 else '<<< SECURITE' if dp>=2 and g[1]>-1 and g[2]>-1 and dv>=-1 else ''
        print(f"{n:72s} {q[0][0]:+.1%} ({g[0]:+.1f}) perte {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} | {g[1]:+.1f} {g[2]:+.1f} | 2000-10 {g[3]:+.1f} p {dv:+.0f} | 2022 {100*((1+x['2022']).prod()-(1+ref['2022']).prod()):+.0f} 2026 {100*((1+x['2026']).prod()-(1+ref['2026']).prod()):+.0f} {ok}")
