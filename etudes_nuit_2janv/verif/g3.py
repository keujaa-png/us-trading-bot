import sys; exec(open('/tmp/nuit/verif/g2.py').read().split("R={}\n")[0].split("# 1. l'étiquette")[0]); exec("us=fred('DFF')"+open('/tmp/nuit/verif/g2.py').read().split("us=fred('DFF')")[1].split("R={}\n")[0].replace("print('écart","0 and print('écart"))
et=lambda h1: pd.Series({pd.Timestamp(d): sum(px(d,9,k) for k in range(50,55))/5/(px(d,*h1) if d.weekday()==0 else px(d-dt.timedelta(1),23,59))-1 for d in J})
r=et((7,14)); r8=et((8,5)); lun=pd.Series(r.index.dayofweek==0,r.index)
def l(n,x):
    o=[]
    for a,b in(('2001','2010'),('2011','2018'),('2019','2022'),('2023','2026')): y=x[a:b].dropna(); o.append('%.1f (t %.1f n %d)'%(1e4*y.mean(),y.mean()/y.std()*len(y)**.5,len(y)))
    print(f'{n:40s}',' | '.join(o))
q=r+car; l('tous',q[g]); l('lundi, achat 7h15',q[g&lun]); l('lundi, achat 8h05 (6J ouvert)',(r8+car)[g&lun]); l('sans les lundis',q[g&~lun])
l('autres jours hors lundi',q[~g&~lun])
for k,n in((1,'mar'),(2,'mer'),(3,'jeu'),(4,'ven')): l('  '+n,q[g&(pd.Series(q.index.dayofweek==k,q.index))])
def poc(r,cible,co,G,n,maxi=2.):
    v=r.rolling(63,min_periods=40).std().shift(1); w=(cible/(v*n**.5)).clip(upper=maxi)
    return lambda f: ((w*(r-co*f)).where(G).dropna()).pipe(lambda s: s.groupby(I.searchsorted(s.index).clip(max=len(I)-1)).sum().rename(index=dict(enumerate(I))))
m=q.where(~lun,r8+car); juger('VERIF3 gotobi 6J, lundi à 8h05',poc(m,.03,1.4e-4,g,71)); juger('VERIF3 gotobi 6J, sans lundi',poc(q,.03,1.4e-4,g&~lun,71))
p=poc(q,.03,1.4e-4,g&~lun,71)(1); print('sans lundi, simple/an : 2011-26 %.1f ; 2023-26 %.1f'%(100*p['2011':].sum()/16,100*p['2023':].sum()/4)); p.to_pickle('gotobi_final.pkl'); print({k:round(v,1) for k,v in (100*p.groupby(p.index.year).sum()).items() if k>2010})
