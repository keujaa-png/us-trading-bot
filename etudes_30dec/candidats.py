"""Les deux candidats dans le robot complet. Critères fixés avant : plus de gain sur 2011-18 ET 2019-26, perte max pas pire de plus de 0,5 point, encore vrai avec des frais doublés."""
import sys,io as _io,glob,re
_o=sys.stdout; sys.stdout=_io.StringIO()
from booster3 import *
import final2011 as F2, booster as BB
sys.stdout=_o
def lire_(f,n):
    for l in open(f,errors='ignore'):
        m_=re.search(rf"SERIES {n} (\S+)$",l.strip())
        if m_: return pd.read_csv(io.BytesIO(__import__('gzip').decompress(base64.b64decode(m_[1]))),index_col=0,parse_dates=True)
K=pd.read_pickle('/tmp/monde/kspy.pkl'); K.index=pd.to_datetime(K.index); N=lire_('/tmp/monde/z_avant.log','USATECHIDXUSD'); X=lire_('/tmp/monde/z_alpaca.log','QQQ')
Z=pd.concat([K[:'2011-12-31'],N['2012-01-01':'2016-02-01'],X['2016-02-02':]]).reindex(I).fillna(0)
orig=F2.monter
def monter_(v):
    def f_(cout=3e-4):
        n=lambda k:Z[k+'_g']-2*cout/3*Z[k+'_n']; return orig(cout)+n(v)-n('actuel')
    return f_
def avec(v,**k):
    F2.monter=monter_(v); r=F2.jouer(b=bon,zexpo=ZR,**k); F2.monter=orig; return r
P=(('2011','2026'),('2011','2018'),('2019','2026'),('2011','2015'),('2016','2020'),('2021','2026'))
z0=(orig()); za=Z.actuel_g-2e-4*Z.actuel_n; print('contrôle, zone du moteur contre nouveau simulateur, corr par période :',{a:round(z0[a:b].corr(za[a:b]),3) for a,b in (('2011','2011'),('2012','2015'),('2016-02-02','2026'))})
for c in (3e-4,6e-4):
    r0=[m(avec('actuel',cout=c)[a:b]) for a,b in P]; print('== frais par ordre sur ETF x3',c)
    for v in ('actuel','A','B','C'):
        y=avec(v,cout=c); q=[m(y[a:b]) for a,b in P]; print(f"{v:7s} {q[0][0]:+.1%} S {q[0][1]:.2f} perte {q[0][2]:.1%} | écarts "+" ".join(f"{a}-{b} {100*(q[k][0]-r0[k][0]):+.1f}" for k,(a,b) in enumerate(P) if k)+f" | AMJ 2026 {(1+y['2026-04':'2026-06']).prod()-1:+.1%}")
s0=avec('actuel'); print('zone retirée :',f(F2.jouer(b=bon,zexpo=ZR,z_on=False)))
print(pd.DataFrame({v:Yr(avec(v)['2011':]) for v in ('actuel','A','B','C')}).map(lambda v:f"{v*100:+.1f}").T.to_string())
