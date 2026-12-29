"""Suite de booster.py : presque-gagnants, réglages voisins, zone sur plusieurs marchés (vrais cours). Mêmes critères."""
import sys,io as _io,gzip as _gz
_o=sys.stdout; sys.stdout=_io.StringIO()
from booster import *
sys.stdout=_o
l=[x for x in open('/tmp/xb.log',encoding='utf8',errors='ignore').read().split('\n') if 'SERIES XB ' in x][0]; XB=pd.read_csv(io.StringIO(_gz.decompress(base64.b64decode(l.split('SERIES XB ')[1].strip())).decode()),index_col=0,parse_dates=True).reindex(i)
D4={}
D4['ETF x3 à 17 % + 17 % (même exposition, moins de marge)']=JJ(res(Bx('x3_17',x3,1/6,dm=.5),GI(.2))); D4['ETF x3 à 20 % + 20 %']=JJ(res(Bx('x3_20',x3,.20,dm=.5),GI(.2)))
for k_ in (63,126,189,252): z_=refuge(k_); D4[f'Réserve sur le refuge le plus fort ({k_} j)']=JJ((.8*r_+.2*z_.reindex(r_.index),mg_*.8+.1))
D4['Refuge parmi or et obligations seulement']=JJ((.8*r_+.2*refuge(126,("GLD","IEF","BIL")).reindex(r_.index),mg_*.8+.1)); D4['Refuge parmi or, obligations, matières']=JJ((.8*r_+.2*refuge(126,("GLD","IEF","DBC","BIL")).reindex(r_.index),mg_*.8+.1)); D4['Les 2 refuges les plus forts, 10 % chacun']=None
def refuge2(k_=126,noms=("GLD","IEF","TLT","DBC","BIL")):
    M_=C[list(noms)].pct_change(k_).fillna(-9); fin=pd.Series(I,I).groupby(I.to_period('M')).transform('max')==I; W=(M_.rank(axis=1,ascending=False,method='first')<=2).astype(float)/2; W=W[fin.to_numpy()].reindex(I).ffill().fillna(0); return (W.shift(1).fillna(0)*R[list(noms)].fillna(0)).sum(axis=1)-W.diff().abs().sum(axis=1).fillna(0)*5e-4
D4['Les 2 refuges les plus forts, 10 % chacun']=JJ((.8*r_+.2*refuge2().reindex(r_.index),mg_*.8+.1))
for n in (150,250): sm_=(C.SMH>C.SMH.rolling(n).mean()).where(C.SMH.rolling(n).mean().notna(),True).astype(bool); D4[f'3e filtre SMH, moyenne {n} j']=JJ(res(B(f'xsmh{n}',.5,[sm_]),GI(.2)))
yb,db=jouer(depuis='2000',b=bon,zexpo=ZR,det=True); nette=lambda k: ((XB[k+'_zx']-XB[k+'_nz']*6e-4)/3).fillna(0)
print('corr des zones',XB[[c for c in XB if c.endswith('_zx')]].corr().round(2).to_string())
q0_=XB.index>=pd.Timestamp('2016-02-02')
def zones(poids,frais15=False): z_=sum(p*nette(k) for k,p in poids.items()); return yb-(db.zone-0).where(q0_,0)+(db.ez*z_).where(q0_,0)
D4['(contrôle : zone QQQ 30 min, mêmes données)']=zones({'QQQ':1.}); D4['Zone QQQ toutes les 15 min (depuis 2016)']=zones({'QQQ15':1.}); D4['Zone moitié QQQ, moitié semi-conducteurs (2016->)']=zones({'QQQ':.5,'SMH':.5}); D4['Zone tiers QQQ, SMH, IWM (2016->)']=zones({'QQQ':1/3,'SMH':1/3,'IWM':1/3}); D4['Zone quart QQQ, SPY, SMH, IWM (2016->)']=zones({k:.25 for k in ('QQQ','SPY','SMH','IWM')})
# combinaisons, écrites d'avance : refuge + filtre SMH, puis avec ETF x3 à 17 %, puis VIXY 10/30
f3=lambda a,j:U(a,j)*max(0.,1-.5*sum(not x.at[j] for x in (h,e,sm))); mel=lambda b,p=.2:((1-p)*b[0]+p*rf.reindex(b[0].index),b[1]*(1-p)+p*.5); v30=(.1*al.astype(float)).where(~fort,.3)
b3=B('xsmh',.5,[sm]); D4['A. refuge + filtre SMH']=JJ(mel(b3)); D4['B. A + VIXY 10/30']=JJ(mel(b3),vixy=v30); bx=Bx('x3_17s',x3,1/6,taux=f3); D4['C. A avec ETF x3 à 17 %']=JJ(mel(bx)); D4['D. C + VIXY 10/30']=JJ(mel(bx),vixy=v30); D4['E. A avec ETF x3 à 20 %']=JJ(mel(Bx('x3_20s',x3,.20,taux=f3))); D4['F. refuge + ETF x3 à 17 % (sans SMH)']=JJ(mel(Bx('x3_17',x3,1/6)))
if __name__=="__main__":
    P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010')); mr=[m(ref[a:b]) for a,b in P]
    def lig(n,x):
        q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g=[100*(q[k][0]-mr[k][0]) for k in range(4)]; dv=100*(q[3][2]-mr[3][2]); ok='<<< RETENUE' if g[0]>=1 and g[1]>0 and g[2]>0 and dp>=-.5 and dv>=-1 and g[3]>=0 else ''
        print(f"{n:62s} {q[0][0]:+.1%} ({g[0]:+.1f}) perte {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} | {g[1]:+.1f} {g[2]:+.1f} | 2000-10 {q[3][0]:+.1%} {q[3][2]:.0%} | 2016-02-> {m(x['2016-02-02':])[0]:+.1%} {m(x['2016-02-02':])[2]:.1%} {ok}")
    lig('EN LIGNE',ref); [lig(n,x) for n,x in D4.items()]
