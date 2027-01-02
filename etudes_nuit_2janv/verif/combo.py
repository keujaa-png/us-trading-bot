import sys; sys.path.insert(0,'/tmp/nuit/kit'); from juge import *
g=pd.read_pickle('gotobi_final.pkl').reindex(I).fillna(0); c=pd.read_pickle('c01.pkl').reindex(I).fillna(0)
print('corr',round(g['2011':].corr(c['2011':]),3))
def l(n,z): print(f'{n:46s}',' | '.join('%s-%s %+.1f%% perte %.1f%%'%(a,b[2:],100*mesures(z[a:b])[0],100*mesures(z[a:b])[2]) for a,b in(('2011','2026'),('2011','2018'),('2019','2026'),('2023','2026'),('2007','2010'))))
l('robot',Z); l('+ dollar-yen 3 %',Z+g); l('+ retour de férié 3 %',Z+c); l('+ les deux',Z+g+c); l('+ les deux, gain réduit de moitié',Z+g-(g.ne(0)*g[g.ne(0)]['2011':].mean()/2)+c-(c.ne(0)*c[c.ne(0)]['2011':].mean()/2)); l('+ dollar-yen seul, gain de moitié',Z+g-(g.ne(0)*g[g.ne(0)]['2011':].mean()/2))
for n,z in(('robot',Z),('deux',Z+g+c)): print(n,{y:round(100*((1+z[str(y)]).prod()-1)) for y in range(2011,2027)})
