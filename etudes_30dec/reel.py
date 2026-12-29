from moteur import *
b=B0(); T=pd.read_pickle('/tmp/etudes2/T2000.pkl'); f=lambda x:f"{m(x)[0]:+.1%} S {m(x)[1]:.2f} perte {m(x)[2]:.1%}"
A={'annoncé (T2000)':T.tout,'moteur, sans limite de marge':total(b,vixy=VX10,theorie=True),'RÉEL : limites du compte, VIXY 10':total(b,vixy=VX10),'RÉEL + VIXY 10/20 (actuel)':total(b,vixy=VX),'zone via TQQQ':total(b,vixy=VX,zt=True),'zone et soir via TQQQ':total(b,vixy=VX,zt=True,st=True)}
for n,x in A.items(): print(f"{n:36s} 2000-26 {f(x)} | 2008-26 {f(x['2008':])} | 2011-26 {f(x['2011':])} | 2017-26 {f(x['2017':])}")
y,d=total(b,vixy=VX,det=True); print('exposition moyenne de la zone par an',d['ez'].groupby(i.year).mean().round(2).to_dict()); print('S&P',f(R.SPY[i]),f(R.SPY['2011':]),f(R.SPY['2017':]))
print(pd.DataFrame({**{n[:22]:Yr(x) for n,x in A.items()},'S&P':Yr(R.SPY[i])}).map(lambda v:f"{v*100:+.1f}").to_string())
