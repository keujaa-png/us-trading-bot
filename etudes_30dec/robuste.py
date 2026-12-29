import sys; sys.path.insert(0,'/tmp/etudes2')
from vixy_fort import *
r1=total(w0)[D:]; mi=r1.index[len(r1)//2]; f=lambda x:f"{m(x)[0]:+6.1%} S {m(x)[1]:.2f} perte {m(x)[2]:6.1%}"
def two(n,w):
    x=total(w)[D:]; h=x[(x.index<'2020-02-15')|(x.index>'2020-04-15')]; h15=x[(x.index<'2015-08-01')|(x.index>'2016-02-29')]; print(f"{n:40s} {f(x)} | 1re {f(x[x.index<mi])} | 2e {f(x[x.index>=mi])} | sans 2020 {f(h)} | sans 2015-16 {f(h15)}")
two("aujourd'hui 10 %",w0)
for p in (150,200,250): s=al&(S<S.rolling(p).mean()); two(f"30 % si S&P sous moy. {p} j",w0.where(~s,.3))
for c in (1.02,1.05,1.08,1.10): two(f"30 % si ratio >= {c}",w0.where(~(ratio>=c),.3))
for p in (.15,.2,.25,.3,.35,.4): two(f"{p:.0%} si S&P sous moy. 200 j",w0.where(~F['alerte + S&P sous moy. 200 j'],p))
for n in ('alerte + S&P sous moy. 200 j','VIX/VIX3M >= 1,05'):
    s=F[n].reindex(i).fillna(False)[D:].astype(int); g=(s.diff()!=0).cumsum(); ep=[]; v=vix.reindex(i)[D:]
    for _,y in s.groupby(g):
        if y.iloc[0]: a0=s.index.get_loc(y.index[0]); a1=s.index.get_loc(y.index[-1]); ep.append((y.index[0].date(),len(y),(1+v.iloc[a0+1:a1+2]).prod()-1))
    e=pd.DataFrame(ep,columns=['debut','jours','vixy']); print('\n',n,len(e),'épisodes, gagnants',f"{(e.vixy>0).mean():.0%}",'gain moyen',f"{e[e.vixy>0].vixy.mean():+.0%}",'perte moyenne',f"{e[e.vixy<=0].vixy.mean():+.0%}",'médiane',e.jours.median(),'j'); print(e.nlargest(5,'vixy').to_string(index=False)); print(e.nsmallest(5,'vixy').to_string(index=False)); print('par an',e.groupby([x.year for x in e.debut]).size().to_dict())
nw=w0.where(~F['alerte + S&P sous moy. 200 j'],.3); Y=lambda x:(1+x).groupby(x.index.year).prod()-1; a_,b_=total(w0)[D:],total(nw)[D:]; print(pd.DataFrame({'10%':Y(a_),'30% fort':Y(b_)}).map(lambda v:f"{v:+.1%}").T.to_string())
print('\n== zone sur SPY ajoutée à 2008-2011'); spy=k.r('SPY')
for a0,b0 in (('2008-01-23','2011-12-31'),('2006-08-01','2016-12-31')):
    x=total(w0)[a0:b0]; y=(base+.95*so+k.ajout(w0,vix,5e-4))[a0:b0]; print(a0,b0,'avec zone',f(x),'| sans zone',f(y),'| S&P',f(spy[a0:b0])); 
print(pd.DataFrame({'avec zone':Y(total(w0)['2008-01-23':'2011-12-31']),'sans':Y((base+.95*so+k.ajout(w0,vix,5e-4))['2008-01-23':'2011-12-31']),'S&P':Y(spy['2008-01-23':'2011-12-31'])}).map(lambda v:f"{v:+.1%}").to_string())
