"""Vérifier la tendance tous les jours au lieu d'une fois par semaine. Trois versions, fixées avant résultats."""
import sys; sys.path.insert(0,'/tmp/etudes2')
from idees import *
bs=k.bs
def robot(c,o,mode,frais=.0005):                                 # copie de backtest_combine.robot ; mode : semaine / jour / sortie (sortie chaque jour, entrée en fin de semaine)
    idx=c.index; s=pd.Series(idx,index=idx); iso=idx.isocalendar(); sem=set(s.groupby([iso.year.values,iso.week.values]).tail(1)); mois=set(s.groupby(idx.to_period("M")).tail(1))
    pos,cash,att,tend,dm,out,val,nb={},1.0,None,None,None,{},1.0,0
    for n in range(bs.MIN_HISTORY,len(idx)):
        j=idx[n]
        if att is not None:
            v=cash+sum(q*o.at[j,x] for x,q in pos.items()); v-=sum(abs(att.get(x,0)*v-pos.get(x,0)*o.at[j,x]) for x in set(att)|set(pos))*frais; pos={x:w*v/o.at[j,x] for x,w in att.items()}; cash=v-sum(q*o.at[j,x] for x,q in pos.items()); att=None; nb+=1
        v=cash+sum(q*c.at[j,x] for x,q in pos.items())
        if pos: out[j]=v/val-1
        val=v; nt=tend
        if j in sem or mode=='jour': nt=bs.trend_weights(c,j)
        elif mode=='sortie' and tend is not None:
            t=bs.trend_weights(c,j)
            if any(x in tend and x not in t for x in ('SSO','QLD')):
                nt={x:w for x,w in tend.items() if x not in ('SSO','QLD') or x in t}; r=.5-sum(nt.values()); f=next((x for x in t if x in ('IEF','BIL')),'BIL'); nt[f]=nt.get(f,0)+r
        nd=bs.dm_weights(c,j) if j in mois else dm
        if nd is not None and nt is not None and (j in mois or nt!=tend): att=bs.merge(nd,nt)
        tend,dm=nt,nd
    return pd.Series(out),nb
c,o=k.c,k.o; T=pd.read_pickle('T2000.pkl'); Yr=lambda x:(1+x).groupby(x.index.year).prod()-1; res={}
for md in ('semaine','jour','sortie'):
    b,nb=robot(c,o,md); b2,_=robot(c,o,md,.001); b=b.reindex(i).fillna(0); b2=b2.reindex(i).fillna(0); x,x2=tot(b=b),tot(1e-3,b=b2); res[md]=x; h=x[D:]; mi=h.index[len(h)//2]
    f=lambda z:f"{m(z)[0]:+.1%} S {m(z)[1]:.2f} perte {m(z)[2]:.1%}"
    print(f"{md:8s} réaménagements/an {nb/20.4:.0f} | total 2011-26 {f(h)} | 1re {f(h[h.index<mi])} | 2e {f(h[h.index>=mi])} | frais x2 {f(x2[D:])} | 2006-10 {f(x['2006-08-01':'2010-12-31'])} | base seule 2006-26 {f(b)}")
print(pd.DataFrame({a:Yr(b['2007':]) for a,b in res.items()}).map(lambda v:f"{v:+.0%}").T.to_string())
r=tot(); print('contrôle semaine = référence, corr',round(res['semaine'][D:'2016'].corr(r[D:'2016']),4))
sp=M(k.r('SPY')[deb0:]) if (deb0:='2011-10-05') else 0; mou=sp[sp.abs()<=.02].index; g=pd.cut(sp,[-1,-.05,-.02,.02,.05,1],labels=['chute < -5','baisse -5 à -2','mou -2 à +2','hausse 2 à 5','forte > 5']); mr=M(r[deb0:]); print(pd.DataFrame({'mois':g.value_counts(),'robots':mr.groupby(g,observed=True).mean(),'S&P':sp.groupby(g,observed=True).mean(),'robots gagnants':(mr>0).groupby(g,observed=True).mean()}).round(4).to_string())
