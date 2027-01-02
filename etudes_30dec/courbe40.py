"""40 M$ placés il y a 15 ans (3 janv. 2012) : robot IBKR actuel (x1, plafond Trésor 2 ans 8 %, bascule pays), S&P 500 dividendes compris, et version prudente."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from monde2 import *
from stag2 import poc2,ex_,fi
sys.stdout=_o
pays=(r36.shift(1)*g1).fillna(0); Z=add(base_ib-g2+poc2(ex_,fi,None,.08)+g0+pays,fut); s=Z['2012':]; sp=R.SPY.reindex(s.index).fillna(0); bi=C.BIL.pct_change().reindex(s.index).fillna(0); K=40.
print('robot actuel',[round(float(x),4) for x in m(s)],'| S&P',[round(float(x),4) for x in m(sp)],s.index[0].date(),s.index[-1].date())
a=K*(1+s).cumprod(); b=K*(1+sp).cumprod()
d=(np.log(1+m(s)[0])-np.log(1.35))/252; r=s-d; print('prudent, rendement',[round(float(x),4) for x in m(r)])
def plafonne(r,cap):
    v=K; o=[]
    for x,y in zip(r,bi): w=min(v,cap); v=v+w*x+(v-w)*y; o.append(v)
    return pd.Series(o,s.index)
c={cap:plafonne(r,cap) for cap in (200,300,500)}; print({k:round(v.iloc[-1]) for k,v in c.items()})
for n,x in (('simulation',a),('prudent plafonné 300',c[300]),('S&P',b)): dd=x/x.cummax()-1; j=dd.idxmin(); print(n,'fin',round(x.iloc[-1],1),'pire recul %.1f %% (%.0f M$) le %s'%(100*dd.min(),(x.cummax()-x)[j],j.date()),'| passe 100 M$ le',x[x>100].index[0].date(),'| 300 M$',x[x>300].index[0].date() if (x>300).any() else None,'| 1 Md$',x[x>1000].index[0].date() if (x>1000).any() else None)
q=pd.DataFrame({'sim':a,'prudent':c[300],'sp':b}); an=q.groupby(q.index.year).last(); print(an.round(0).astype(int).T.to_string())
t=q.groupby(q.index.to_period('Q')).last(); print('labels',["début 2012"]+[f"T{p.quarter} {p.year}" for p in t.index]); 
for k in q: print(k,[40]+[round(float(x),1) for x in t[k]])
