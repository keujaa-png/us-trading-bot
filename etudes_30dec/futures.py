"""Pistes trouvées en ligne, hors actions ou en futures (2 janv. 2027). Règles écrites AVANT les résultats. Poches en futures chez IBKR : gain au-delà du taux court, 0,01 % par ordre (0,03 % pour pétrole, gaz, matières premières), marge négligée.
RETENUE si : +1 point/an au moins dans le robot, gain sur 2011-18 ET 2019-26, perte max pas pire de plus de 0,5 point, gain avec frais doublés, et Sharpe propre > 0,2 sur chaque moitié."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from enligne import *
import nouvelles as NV
sys.stdout=_o
E=pd.read_pickle('/tmp/fut/etf.pkl'); P=E['Close'].reindex(I); RP=P.pct_change(fill_method=None); xs=lambda t:(RP[t]-cash).where(RP[t].notna(),0); F1,F3=1e-4,3e-4
fin=pd.Series(I.to_period('M')!=pd.Series(I.to_period('M')).shift(-1).to_numpy(),I)
def poc(w,t,fr): w=w.reindex(I).fillna(0); q=w.shift(1).fillna(0); return q*(xs(t) if isinstance(t,str) else t)-w.diff().abs().fillna(0)*fr
def rsi(x,n): d=x.diff(); a=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); b=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+a/b)
sg=lambda x,ns:sum(np.sign(x/x.shift(n)-1) for n in ns)/len(ns); cum=lambda r_:(1+r_).cumprod()
ibq=(Q-L.QQQ)/(H.QQQ-L.QQQ); ibp=(S-L.SPY)/(H.SPY-L.SPY); rq,rp_=R.QQQ-cash,R.SPY-cash
def euphorie(k,s=1): return lambda f:poc(-.4*(ibq>k).astype(float),rq,F1*f)+poc(-.4*(ibp>k).astype(float),rp_,F1*f)
def courbe1m(f): x=cum(xs('IEF')); return poc(mens((x/x.shift(21)-1>0).astype(float)),'IEF',F1*f)
ton2=pd.to_numeric(pd.read_csv('/tmp/macro/DGS2.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').reindex(I).ffill(); choc=(ton2-ton2.shift(1)).reindex(NV.fomc).dropna(); choc=choc[choc.index<=I[-1]]
def postfed(n):
    s=pd.Series(0.,I)
    for j,c in choc.items(): a=I.get_loc(j); s.iloc[a+1:a+1+n]=-np.sign(c) if abs(c)>=.02 else 0
    return lambda f:poc(s*3,'SHY',F1*f)
w2=pd.Series((I.weekday==2)&(I.day>=8)&(I.day<=14),I); pos2=np.flatnonzero(w2.to_numpy())      # adjudication du 10 ans : mercredi de la 2e semaine (approximation)
def adjud(f):
    s=np.zeros(len(I))
    for a in pos2: s[max(0,a-4):a-1]=-1; s[a:a+4]=1
    return poc(pd.Series(s,I),'IEF',F1*f)
def saison(f):
    sec=['DBE','DBB','DBA','DBP']; M=(1+RP[sec].fillna(0)).groupby(I.to_period('M')).prod()-1; M=M.where(P[sec].groupby(I.to_period('M')).count()>10); sig=M.shift(10); W_=pd.DataFrame(0.,I,sec); k=sig.reindex(I.to_period('M')).set_axis(I)      # fin de mois t : classement par le mois t+2 de l'an dernier (t-10)
    rk=k.rank(axis=1); ok_=k.notna().all(axis=1); W_=((rk>2).astype(float)-(rk<=2).astype(float)).where(ok_,0)*.25; W_=W_.where(fin,np.nan,axis=0).ffill().fillna(0); return sum(poc(W_[t],t,F3*f) for t in sec)
def saison_mois_suivant(f):      # saison classique : même mois l'an dernier (t-11)
    sec=['DBE','DBB','DBA','DBP']; M=(1+RP[sec].fillna(0)).groupby(I.to_period('M')).prod()-1; M=M.where(P[sec].groupby(I.to_period('M')).count()>10); k=M.shift(11).reindex(I.to_period('M')).set_axis(I); rk=k.rank(axis=1); W_=((rk>2).astype(float)-(rk<=2).astype(float)).where(k.notna().all(axis=1),0)*.25; W_=W_.where(fin,np.nan,axis=0).ffill().fillna(0); return sum(poc(W_[t],t,F3*f) for t in sec)
gldx=R.GLD-cash; iex=R.IEF-cash
def or_tresor(f): return poc(mens(((C.GLD/C.GLD.shift(252)>1)&(C.IEF/C.IEF.shift(252)>1)).astype(float)*.3),gldx,F1*f)
def or_tendance(f): return poc(mens(sg(cum(gldx),(126,252))*.3),gldx,F1*f)
def gaz(f): w=pd.Series(.3,I).where(P.UNL.notna()&P.UNG.notna(),0); return w.shift(1).fillna(0)*(RP.UNL-RP.UNG).fillna(0)-.6*F3*f/21
def petrole(f): x=(P.USL/P.USO); s=mens(np.sign(x/x.shift(63)-1)*.5); q=s.shift(1).fillna(0); return q*(RP.USL-RP.USO).fillna(0)-s.diff().abs().fillna(0)*2*F3*f
FX=['FXE','FXY','FXB','FXA','FXC','FXF']
def devises(f): return sum(poc(mens(sg(cum(xs(t)),(252,)).fillna(0)*.15),t,F1*f) for t in FX)
def portage(f):
    T_={}
    for t,c in zip(FX,('EZ','JP','GB','AU','CA','CH')): z=pd.read_csv(f'/tmp/fut/IR3TIB01{c}M156N.csv',index_col=0,parse_dates=True).iloc[:,0]; z=pd.to_numeric(z,errors='coerce').dropna(); z.index=z.index+pd.DateOffset(months=2); T_[t]=z.reindex(z.index.union(I)).ffill(limit=90).reindex(I)
    k=pd.DataFrame(T_).where(P[FX].notna()); rk=k.rank(axis=1,method='first'); W_=((rk>4).astype(float)-(rk<=2).astype(float)).where(k.notna().all(axis=1),0)*.25; W_=W_.where(fin,np.nan,axis=0).ffill().fillna(0); return sum(poc(W_[t],t,F1*f) for t in FX)
def vixm(n,k): x=rsi(P.VIXM,n); s=((x>=k)&(x.shift(1)<k)).astype(float)*.2; return lambda f:poc(s,'VIXM',F3*f)
ex25=pd.Series(0,I); 
for p_ in pd.period_range('2006-01','2026-12',freq='M'):
    d=pd.Timestamp(p_.year,p_.month,25); b=I[I<d]; b2=b[-3] if len(b)>3 else None
    if b2 is not None and d<=I[-1]: ex25[b2]=1
def expir(f): s=-.5*(ex25.shift(-1).fillna(0)); return poc(s,'USO',F3*f)
def t5(f): x=cum(xs('IEI')); return poc(mens(sg(x,(189,252)).fillna(0)*1.25),'IEI',F1*f)
def spread(a,b,ns,t): 
    def g(f): x=C[a]/C[b]; s=mens(sg(x,ns).fillna(0)*t); q=s.shift(1).fillna(0); return q*(R[a]-R[b]).fillna(0)-s.diff().abs().fillna(0)*2*F1*f
    return g
TT={"Ne pas garder le levier après une clôture euphorique (IBS > 0,8)":euphorie(.8),"   voisin : IBS > 0,9":euphorie(.9),"   voisin : IBS > 0,7":euphorie(.7),"Obligations 10 ans après un mois positif":courbe1m,"Suivre la réaction à la Fed, 2 ans x3, 10 jours":postfed(10),"   voisin : 20 jours":postfed(20),"Cycle des adjudications du 10 ans":adjud,
 "Saison des matières premières, un mois en avance":saison,"   voisin : même mois":saison_mois_suivant,"Or si or ET Trésor montent sur 12 mois, 30 %":or_tresor,"Or, tendance 6-12 mois, achat et vente, 30 %":or_tendance,"Gaz : long échéances lointaines, court proche, 30 %":gaz,"Pétrole : tendance de la courbe (USL contre USO), 50 %":petrole,
 "Devises : tendance 12 mois, 6 x 15 %":devises,"Devises : portage (2 taux hauts contre 2 bas)":portage,"VIXM 1 jour quand son RSI 5 passe 90, 20 %":vixm(5,90),"   voisin : RSI 2":vixm(2,90),"   voisin : RSI 14, seuil 80":vixm(14,80),"Vendre le pétrole le jour d'expiration, 50 %":expir,"Trésor 5 ans, tendance 9-12 mois, 1,25x":t5,
 "Nasdaq contre petites valeurs, tendance 6-12 mois, 50 %":spread('QQQ','IWM',(126,189,252),.5),"Émergents contre US, tendance 6-12 mois, futures, 50 %":spread('EEM','SPY',(126,189,252),.5),"Monde hors US contre US, tendance 6-12 mois, 50 %":spread('EFA','SPY',(126,189,252),.5)}
def sh(s): return s.mean()/s.std()*252**.5 if s.std()>0 else 0
def add(g,b=bon): return J2(b=(b[0]+g.reindex(b[0].index).fillna(0),b[1]))
if __name__=="__main__":
    a=[m(REF[p:q]) for p,q in (('2011','2026'),('2011','2018'),('2019','2026'))]
    for n,fn in TT.items():
        g=fn(1).fillna(0); s=g['2011':]; x,x2_=add(g),add(fn(2).fillna(0)); q=[m(x[p:k]) for p,k in (('2011','2026'),('2011','2018'),('2019','2026'))]; d=[100*(q[k][0]-a[k][0]) for k in range(3)]; g2=100*(m(x2_['2011':])[0]-a[0][0]); S2=(sh(s[:'2018']),sh(s['2019':])); h=g['2000':'2010']; h=h[h.ne(0).cumsum()>0]
        print(f"{n:66s} seule {s.mean()*25200:+.1f} pt S {sh(s):+.2f} [{S2[0]:+.2f} {S2[1]:+.2f}] avant 2011 {sh(h) if len(h)>250 else float('nan'):+.2f} corr {s.corr(REF['2011':]):+.2f} | robot {q[0][0]:+.1%} ({d[0]:+.1f} ; {d[1]:+.1f} {d[2]:+.1f}) perte {q[0][2]:.1%} frais x2 {g2:+.1f} {'<<< RETENUE' if d[0]>=1 and d[1]>0 and d[2]>0 and g2>0 and min(S2)>.2 and 100*(q[0][2]-a[0][2])>=-.5 else ''}",flush=True)
