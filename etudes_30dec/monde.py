"""Autres pays si les États-Unis ne montent plus (2 janv. 2027, question de Jack). Règles écrites AVANT les résultats, même jury que classes.py (+1 pt/an, gain 2011-18 ET 2019-26, perte max pas pire de 0,5 pt, frais doublés, Sharpe > 0,2 par moitié).
Pays : 19 ETF cotés à New York, en dollars, dividendes compris. « US à l'arrêt » = indice sous sa moyenne 200 j en fin de semaine, comme dans le robot.
RELAIS : la part tendance (20 % du capital par indice) laissée en Trésor quand son indice US est à l'arrêt achète à la place les 3 pays les plus forts (moyenne 3, 6, 12 mois, fin de mois), s'ils battent SHY et sont au-dessus de leur moyenne 200 j. Places vides : Trésor, comme aujourd'hui."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
import marge_fut as MF_
from classes import *
import moteur as Mo, base_strategy as bs
sys.stdout=_o
W0=pd.read_pickle('/tmp/fut/monde.pkl'); W0.index=pd.to_datetime(W0.index).tz_localize(None); CW=W0.reindex(W0.index.union(I)).ffill(limit=3).reindex(I); PAYS=["EWJ","EWG","EWU","EWQ","EWH","EWA","EWC","EWW","EWL","EWP","EWI","EWN","EWD","EWS","EWT","EWY","EWZ","FXI","INDA"]
RW=CW.pct_change(fill_method=None); RW=RW.where(RW.abs()<.4); per_=pd.Series(I.to_period('M'),I); finm=(per_!=per_.shift(-1)).to_numpy(); sem_=pd.Series(I.to_period('W'),I); fins=(sem_!=sem_.shift(-1)).to_numpy()
sc=sum(CW[PAYS+["EFA","EEM"]].pct_change(n,fill_method=None) for n in (63,126,252))/3; ssh=sum(C.SHY.pct_change(n) for n in (63,126,252))/3; h200=CW>CW.rolling(200,min_periods=190).mean(); hebdo=lambda s:s.where(pd.Series(fins,I)).ffill(); mens=lambda d:d.where(pd.Series(finm,I),axis=0).ffill() if isinstance(d,pd.DataFrame) else d.where(pd.Series(finm,I)).ffill()
S_,Q_=C.SPY,C.QQQ; off={'S':hebdo((S_<=S_.rolling(200).mean()).astype(float)).fillna(0),'Q':hebdo((Q_<=Q_.rolling(200).mean()).astype(float)).fillna(0)}; b126=hebdo((C.IEF.pct_change(126)>C.SHY.pct_change(126)).astype(float)).fillna(0); rd=(b126.shift(1)*C.IEF.pct_change()+(1-b126.shift(1))*C.BIL.pct_change()).fillna(0)
def choix(noms,k,filtre=True):
    x=sc[noms]; ok=x.gt(ssh,axis=0)&(h200[noms] if filtre else True); w=((x.where(ok).rank(axis=1,ascending=False)<=k)).astype(float)/k; return mens(w).fillna(0)
def relais(w,expo=1.,f=1,part=.2,qui=('S','Q')):
    """Gain de la part US à l'arrêt placée à l'étranger, en plus de ce qu'elle gagne déjà en Trésor."""
    o=sum(off[q] for q in qui)*part; t=w.mul(o,axis=0); p=t.sum(axis=1); H=t.shift(1); g=(H*RW[w.columns].fillna(0)).sum(axis=1)*expo-H.sum(axis=1)*rd-(expo-1)*H.sum(axis=1)*(cash.reindex(I).fillna(0)+.01/252)
    return (g-t.diff().abs().sum(axis=1)*(expo+1)*5e-4*f).fillna(0)
w3,w1=choix(PAYS,3),choix(PAYS,1); wz=choix(["EFA","EEM"],1)
_b=lambda nom,f=5e-4,**k:Mo.base(nom,Mo.cible(**k),frais=f)[0].reindex(I).fillna(0)
for c_ in PAYS+["EFA","EEM"]: Mo.C[c_]=CW[c_].ffill(); Mo.O[c_]=CW[c_].ffill()
U0=list(bs.OFFENSIVE)
def dmonde(f=1):  a=_b('ref%g'%f,5e-4*f); b=_b('univ%g'%f,5e-4*f,univers=U0+PAYS); return .8*(b-a)
def dpays(f=1): a=_b('ref%g'%f,5e-4*f); b=_b('pays%g'%f,5e-4*f,univers=PAYS); return .4*(b-a)
xw=RW.sub(cash.reindex(I).fillna(0),axis=0); idx=xw[PAYS].where(xw[PAYS].notna())
fort=(xw[PAYS].mul(w3.shift(1))).sum(axis=1).where(w3.shift(1).sum(axis=1)>0,0.)
n_=sc[PAYS].notna().sum(axis=1); rk=sc[PAYS].rank(axis=1,ascending=False); t_=(n_/3).round(); ls=mens((rk.le(t_,axis=0)).astype(float).div(t_,axis=0)-(rk.gt(n_-t_,axis=0)).astype(float).div(t_,axis=0)).fillna(0); nls=(ls.shift(1)*xw[PAYS].fillna(0)).sum(axis=1)
panier=xw[["EWJ","EWG","EWU","EWQ","EWH","EWA"]].mean(axis=1); deux=((off['S']+off['Q'])==2).astype(float)
REG={"Relais : 3 pays les plus forts, 1x":lambda f:relais(w3,1.,f),"Relais : 3 pays les plus forts, 2x":lambda f:relais(w3,2.,f),"Relais : le pays le plus fort, 1x":lambda f:relais(w1,1.,f),"Relais : Europe-Asie ou émergents, 2x":lambda f:relais(wz,2.,f),
 "Dual Momentum : secteurs US + 19 pays":dmonde,"Dual Momentum : moitié secteurs, moitié pays":dpays,
 "En plus : 3 pays les plus forts, toujours":lambda f:poche(fort,un,f),"En plus : 3 pays, seulement si US à l'arrêt":lambda f:poche(fort,deux,f),"En plus : pays forts contre pays faibles":lambda f:poche(nls,un,f,jambes=2),
 "En plus : panier Europe-Asie, tendance 3 mois":lambda f:poche(panier,td(panier),f),"En plus : panier, tendance achat/vente":lambda f:poche(panier,td(panier,63,True),f),"En plus : panier en tendance, si US à l'arrêt":lambda f:poche(panier,td(panier)*deux,f)}
if __name__=="__main__":
    print('référence',[f"{q[0]:+.1%} {q[2]:.1%} S {q[1]:.2f}" for q in B]); print('part du temps à l\'arrêt 2011-26 : S&P %.0f %%, Nasdaq %.0f %%, les deux %.0f %% | 2000-10 : les deux %.0f %%'%tuple(100*z for z in (off['S']['2011':].mean(),off['Q']['2011':].mean(),deux['2011':].mean(),deux['2000':'2010'].mean())))
    for n,h in REG.items(): juge(n,h(1),h(2))
    print('\n=== Le cas qui t\'inquiète : 2000-2010, les US ne montent plus (partie rejouable : Dual Momentum, tendance, or, obligations, Trésor 2 ans)')
    base_=(bon[0].reindex(I).fillna(0)+g2.reindex(I).fillna(0)); per=(('2000','2002'),('2003','2007'),('2008','2010'),('2000','2010'),('2011','2026'))
    def l(n,s): print(f"{n:48s}"+' | '.join(f"{a}-{b_[2:]} {m(s[a:b_])[0]:+.1%} p {m(s[a:b_])[2]:.0%}" for a,b_ in per))
    l('S&P 500',R.SPY.fillna(0)); l('Nasdaq 100',R.QQQ.fillna(0)); l('Europe-Asie (EFA)',RW.EFA.fillna(0)); l('Émergents (EEM)',RW.EEM.fillna(0)); l('robot, partie rejouable',base_)
    for n in list(REG)[:6]: l('  + '+n,base_+REG[n](1))
    print('\n=== Robot complet 2011-26 selon l\'état des US (gain par an pendant ces jours-là)')
    d=MF_.df_; z=N0['2011':]; h=deux.shift(1)['2011':]; o1=((off['S']+off['Q']).shift(1)['2011':]>0).astype(float)
    print(f"US en hausse (les deux) : {z[o1==0].mean()*25200:+.0f} %/an sur {(o1==0).mean():.0%} des jours | au moins un à l'arrêt {z[o1>0].mean()*25200:+.0f} ({(o1>0).mean():.0%}) | les deux à l'arrêt {z[h>0].mean()*25200:+.0f} ({(h>0).mean():.0%}) | S&P ces jours-là {R.SPY['2011':][h>0].mean()*25200:+.0f}")
    Pz={'base':bon[0],'2 ans':g2,'fin de mois':f30+CA(.6)+AU(.6),'fonds':reeq(.5)}; Pz.update({c:d[c] for c in d.columns if pd.api.types.is_numeric_dtype(d[c]) and d[c].abs().max()<.5 and d[c].std()>0})
    for n,s in Pz.items(): s=s.reindex(I).fillna(0)['2011':]; print(f"   {n:14s} US en hausse {s[o1==0].mean()*25200:+6.1f} | les deux à l'arrêt {s[h>0].mean()*25200:+6.1f}")
    an=pd.DataFrame({'robot':(1+z).groupby(z.index.year).prod()-1,'S&P':(1+R.SPY['2011':]).groupby(z.index.year).prod()-1,'à l arrêt':h.groupby(h.index.year).mean()}); print((100*an).round(0).astype(int).T.to_string())
