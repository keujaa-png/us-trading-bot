from combos import *
g=lambda s:(O[s]/C[s].shift(1)-1); jr=lambda s:(C[s]/O[s]-1); k_=(I>='2010-03-01')
for n,f_ in (('nuit',g),('journée',jr)): a,b=f_('TQQQ')[k_],3*f_('QQQ')[k_]; z_=(a-b); print(f"TQQQ réel contre 3 x QQQ, {n} : corr {a.corr(b):.4f}, écart moyen {z_.mean()*1e4:+.2f} pb/j, écart type {z_.std()*1e4:.0f} pb ; les nuits d'achat du soir {z_[ibs.shift(1).fillna(False).astype(bool)[k_]].mean()*1e4:+.2f} pb")
a,b=jr('SQQQ')[k_],-3*jr('QQQ')[k_]; print('SQQQ journée corr',round(a.corr(b),4),'écart moyen pb',round((a-b).mean()*1e4,2))
f=lambda x:f"{m(x)[0]:+.1%} S {m(x)[1]:.2f} perte {m(x)[2]:.1%}"
def sans(x,a,b): return x[(x.index<a)|(x.index>b)]
for n in ('A. Actuel (limites réelles, QQQ)','B. Zone et soir via TQQQ','C. B + zone au maximum possible','D. C + VIXY 50 % si signal très fort','E. D + sortie des ETF le jour même','G. E avec 50 % TQQQ'):
    x=evg(n)['2008':]; b_,kw=G[n]; x3=total(b_(1e-3),**kw,fz=3e-4,fb=1e-3)['2008':]; z8=sans(x,'2008-01-01','2008-12-31'); print(f"{n:38s} {f(x)} | sans 2008 {f(z8)} | sans 2008 ni fév-avr 2020 {f(sans(z8,'2020-02-15','2020-04-15'))} | frais zone et soir x3 {f(x3)} | 2024-26 {f(x['2024-06':])}")
y,d=total(B0(),**G['C. B + zone au maximum possible'][1],det=True); print('expo zone moyenne C',d['ez']['2008':].groupby(d['ez']['2008':].index.year).mean().round(2).to_dict())
x=evg('G. E avec 50 % TQQQ'); e=(1+x).cumprod(); dd=e/e.cummax()-1
for a_,b_ in (('2000','2007'),('2008','2026')): w=dd[a_:b_]; bas=w.idxmin(); print('G pire baisse',e[:bas].idxmax().date(),bas.date(),f"{w.min():.0%}",'retour',(lambda r:r[0].date() if len(r) else None)(dd[bas:][dd[bas:]>=-1e-9].index))
