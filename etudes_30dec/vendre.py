import sys; sys.path.insert(0,'/tmp/etudes2')
from vixy_fort import *
Y=lambda x:(1+x).groupby(x.index.year).prod()-1; f=lambda x:f"{m(x)[0]:+6.1%} S {m(x)[1]:.2f} perte {m(x)[2]:6.1%}"
def sig(p=200): return (al&(S<S.rolling(p).mean())).reindex(i).fillna(False)
def vend(s,b,part,fr=5e-4): return base+k.coupe(1-s.astype(float),b,part,fr)
V={"aujourd'hui":total(w0),"VIXY 20 % si fort":total(w0.where(~sig(),.2)),"VIXY 30 % si fort":total(w0.where(~sig(),.3)),"vendre SSO/QLD si fort":total(w0,b=vend(sig(),k.TR,.5)),"vendre toute la base si fort":total(w0,b=vend(sig(),k.base,1)),"VIXY 20 % + vendre SSO/QLD":total(w0.where(~sig(),.2),b=vend(sig(),k.TR,.5))}
for n,x in V.items():
    x=x[:'2026-12-29']; a=x[D:]; h=a[(a.index<'2020-02-15')|(a.index>'2020-04-15')]; h2=a[(a.index<'2015-08-01')|(a.index>'2016-02-29')]
    print(f"{n:32s} 2011-26 {f(a)} | 2006-10 (VIXY absent) {f(x['2006-08-01':'2010-12-31'])} | sans 2020 {f(h)} | sans 2015-16 {f(h2)}")
print(pd.DataFrame({n:Y(x['2008-01-01':'2026-12-29']) for n,x in V.items()}).map(lambda v:f"{v:+.1%}").T.to_string())
for p in (150,250): print(p,"vendre base",f(total(w0,b=vend(sig(p),k.base,1))[D:]),"| VIXY 20",f(total(w0.where(~sig(p),.2))[D:]))
print('frais x2 vendre base',f(total(w0,1e-3,b=vend(sig(),k.base,1,1e-3))[D:]),'| jours fort/an',sig()[D:].groupby(sig()[D:].index.year).sum().to_dict())
T=pd.read_pickle('/tmp/etudes2/T2000.pkl')
for c in ('tout','spy'):
    e=(1+T[c]).cumprod(); dd=e/e.cummax()-1; b=dd.idxmin(); h=e[:b].idxmax(); r=dd[b:][dd[b:]>=-1e-9].index[0]; print(c,'pire baisse',h.date(),'->',b.date(),f"{dd.min():.1%}",'récupéré le',r.date())
    for a0,b0 in (('2003','2026'),('2008','2026')): x=T[c][a0:b0]; print('  ',a0,b0,f(x))
