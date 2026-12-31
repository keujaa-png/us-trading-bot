"""Avril-juin 2026 : quelles règles, décidées à l'avance et sans regarder la suite, auraient pris la hausse ? Et que donnent-elles sur 2011-2026 ?
Fixé avant résultats (31 déc. 2026). Signal à la clôture, ordre à l'ouverture suivante, 0,05 % par ordre, le reste en BIL. Une règle entre dans le robot (poche de 15 %) si : +1 pt/an au moins, gain sur 2011-18 ET 2019-26, perte max pas pire de plus d'1 point."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from booster3 import *
sys.stdout=_o
def tenir(etat,t,part=1.,fr=5e-4):
    """etat : vrai à la clôture = détenu à partir de l'ouverture suivante."""
    h=etat.reindex(I).fillna(False).astype(bool); p=h.shift(1).fillna(False).astype(bool); a=p.shift(1).fillna(False).astype(bool); pc=C[t].shift(1)
    x=pd.Series(0.,I); x=x.where(~(p&a),C[t]/pc-1); x=x.where(~(p&~a),C[t]/O[t]-1-fr); x=x.where(~(~p&a),O[t]/pc-1-fr); return part*x+R.BIL.fillna(0)*(1-part*p),p
def donch(s,n=20,k=10):
    hi=s>=s.rolling(n).max(); lo=s<=s.rolling(k).min(); e=pd.Series(np.nan,I); e[hi]=1; e[lo]=0; return e.ffill().fillna(0)>0
def duree(sig,n,stop):
    out=np.zeros(len(I),bool); r=0; s,st_=sig.to_numpy(bool),stop.to_numpy(bool)
    for a in range(len(I)):
        if s[a] and r==0: r=n
        if r>0 and st_[a]: r=0
        out[a]=r>0; r=max(0,r-1)
    return pd.Series(out,I)
Q,S,K=C.QQQ,C.SPY,C.SMH; mm=lambda s,n:s.rolling(n).mean(); q2=Q>mm(Q,200); croise=q2&~q2.shift(1).fillna(False).astype(bool)&((~q2).shift(1).rolling(10).sum()>=8)
m3=C[['SPY','QQQ','SMH']].pct_change(63).fillna(-9); fort_=m3.idxmax(axis=1); LX={'SPY':'UPRO','QQQ':'TQQQ','SMH':'SOXL'}
REG={'1. TQQQ si QQQ > moyenne 200 j':[(q2,'TQQQ')],'2. TQQQ si QQQ > moyenne 50 j':[(Q>mm(Q,50),'TQQQ')],'3. TQQQ sur plus haut 20 j, sortie plus bas 10 j':[(donch(Q),'TQQQ')],'4. SOXL sur plus haut 20 j des semis, sortie plus bas 10 j':[(donch(K),'SOXL')],
 '5. TQQQ 60 j quand QQQ repasse sa moyenne 200 j':[(duree(croise,60,~q2),'TQQQ')],'6. TQQQ 60 j après +8 % en 10 j, sortie sous moyenne 50 j':[(duree((Q/Q.shift(10)-1>=.08)&(Q>mm(Q,50)),60,Q<mm(Q,50)),'TQQQ')],
 '7. ETF x3 du plus fort sur 3 mois (S&P, Nasdaq, semis) si > moyenne 200 j':[((fort_==a)&(C[a]>mm(C[a],200)),LX[a]) for a in LX]}
A,B='2026-04-01','2026-06-30'; per=lambda x:(1+x[A:B]).prod()-1; pire=lambda x:(lambda e:(e/e.cummax()-1).min())((1+x[A:B]).cumprod())
print('références AMJ 2026 :',{t:f"{per(R[t]):+.0%} (creux {pire(R[t]):.0%})" for t in ('SPY','QQQ','SMH','TQQQ','SOXL')})
y=jouer(b=bon,zexpo=ZR); P=(('2011','2026'),('2011','2018'),('2019','2026')); mr=[m(y[a:b]) for a,b in P]; print('robot',f"AMJ {per(y):+.1%} (creux {pire(y):.1%})",f(y))
for n,l in REG.items():
    x=sum(tenir(e,t)[0]-R.BIL.fillna(0) for e,t in l)+R.BIL.fillna(0); pos=sum(tenir(e,t)[1] for e,t in l); ent=pos.astype(int).diff()==1; d1=[str(k.date()) for k in I[ent] if str(k.date())>='2026-03-15' and str(k.date())<='2026-07-01']
    z=x['2011':]; w=jouer(b=(.85*bon[0]+.15*x.reindex(bon[0].index).fillna(0),bon[1]*.85+.15*.75*pos.reindex(bon[1].index).fillna(0)),zexpo=ZR); g=[m(w[a:b]) for a,b in P]; ok=g[0][0]-mr[0][0]>=.01 and g[1][0]>mr[1][0] and g[2][0]>mr[2][0] and g[0][2]-mr[0][2]>=-.01
    print(f"{n:72s} AMJ {per(x):+.0%} (creux {pire(x):.0%}) entrées {d1} | 2011-26 {m(z)[0]:+.1%} perte {m(z)[2]:.0%} S {m(z)[1]:.2f} | années rouges {(Yr(z)<0).sum()}/16 | poche 15 % : {g[0][0]-mr[0][0]:+.1%} ({g[1][0]-mr[1][0]:+.1%}, {g[2][0]-mr[2][0]:+.1%}), perte {g[0][2]:.1%}, AMJ {per(w):+.1%} {'<<< RETENUE' if ok else ''}")
