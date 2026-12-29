from moinsdeperte import *
v=yf.download(["VWEHX","VEIEX","JNK"],start="1998-01-01",auto_adjust=True,progress=False).Close.reindex(I).ffill()
def suite(a,b): r=a.pct_change(); r=r.where(r.notna(),b.pct_change()).fillna(0); return (1+r).cumprod()
HY=suite(d2.HYG,v.VWEHX); EM=suite(d2.VWO,v.VEIEX); hyf=lambda x,n:(x>x.rolling(n).mean()).fillna(True); emf=lambda n:(EM.pct_change(n)>0).fillna(True)
U=lambda a,j:float(up[a].at[j]); P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2007'),('2008','2010'))
def lig(n,x,o=[None]):
    q=[m(x[a:b]) for a,b in P]; s=x['2011':]; s=s[(s.index<'2015-07-01')|(s.index>'2016-03-01')]; w=(1+x).groupby(x.index.to_period('M')).prod()-1
    print(f"{n:56s} {q[0][0]:+.1%} ({q[0][2]:.0%}) S {q[0][1]:.2f} | {q[1][0]:+.1%} ({q[1][2]:.0%}) | {q[2][0]:+.1%} ({q[2][2]:.0%}) | sans 2015-16 : {m(s)[0]:+.1%} ({m(s)[2]:.0%}) | 2000-07 {q[3][0]:+.1%} ({q[3][2]:.0%}) | 2008-10 {q[4][0]:+.1%} ({q[4][2]:.0%})")
print(f"{'':56s} 2011-26 | 2011-18 | 2019-26 | ..."); lig('RÉFÉRENCE',ref)
for n in (100,150,200,250): h=hyf(HY,n); lig(f'HYG sous sa moyenne {n} j : pas de levier',J(b=V(f'h{n}',taux=lambda a,j:U(a,j)*float(h.at[j]))))
h=hyf(HY,200); hj=hyf(suite(v.JNK,v.VWEHX),200); lig('Idem avec JNK au lieu de HYG',J(b=V('jnk',taux=lambda a,j:U(a,j)*float(hj.at[j])))); lig('HYG : levier réduit de moitié seulement',J(b=V('h05',taux=lambda a,j:U(a,j)*(1. if h.at[j] else .5)))); lig('HYG, vérifié chaque jour',J(b=V('hq',taux=lambda a,j:U(a,j)*float(h.at[j]),quot=True)))
for n in (63,126,252): e=emf(n); lig(f'Émergents en baisse sur {n} j : levier moitié',J(b=V(f'e{n}',taux=lambda a,j:U(a,j)*(1. if e.at[j] else .5))))
e=emf(126); lig('Émergents : pas de levier du tout',J(b=V('e0',taux=lambda a,j:U(a,j)*float(e.at[j]))))
two=lambda a,j:U(a,j)*(.5*float(h.at[j])+.5*float(e.at[j]))
def or_(b,p=.2): r,mg=b; return ((1-p)*r+p/2*(R.GLD+R.IEF).reindex(r.index).fillna(0),mg*(1-p)+p*.5)
print('-- combinaisons'); BX={}
BX['1. HYG']=V('h200',taux=lambda a,j:U(a,j)*float(h.at[j])); BX['2. HYG et émergents, moitié chacun']=V('two',taux=two); BX['3. HYG + 20 % or/obligations']=or_(BX['1. HYG']); BX['4. HYG et émergents + 20 % or/obligations']=or_(BX['2. HYG et émergents, moitié chacun']); BX['5. = 4 avec levier x1,5']=or_(V('two15',taux=two,lev=.1875)); BX['6. 20 % or/obligations seul']=or_(B0())
Z={n:J(b=b) for n,b in BX.items()}; [lig(n,x) for n,x in Z.items()]
x2={n:jouer(depuis='2011',b=b,cout=6e-4) for n,b in BX.items()}; print('frais x2 :',{n[:2]:f(x) for n,x in x2.items()},'| réf',f(jouer(cout=6e-4)))
T=pd.DataFrame({'réf':Yr(ref['2011':]),**{n[:2]:Yr(x['2011':]) for n,x in Z.items()},'S&P':Yr(R.SPY[i]['2011':])}); print(T.map(lambda v:f"{v*100:+.1f}").T.to_string())
print('jours où HYG coupe alors que la tendance est bonne, par an',((~h)&(s200|q200)).reindex(i)['2011':].groupby(i[i>='2011-01-01'].year).sum().to_dict())
for n in ('1. HYG','4. HYG et émergents + 20 % or/obligations'):
    y=Z[n]['2011':]; e_=(1+y).cumprod(); dd=e_/e_.cummax()-1; q=dd.copy(); print(n)
    for _ in range(4): b_=q.idxmin(); a_=e_[:b_].idxmax(); r_=dd[b_:][dd[b_:]>=-1e-9].index; r_=r_[0] if len(r_) else dd.index[-1]; print('   ',a_.date(),b_.date(),f"{q.min():.1%}",r_.date()); q[a_:r_]=0
rng=np.random.default_rng(1)
for n,y in (('réf',ref),('1. HYG',Z['1. HYG']),('4.',Z['4. HYG et émergents + 20 % or/obligations'])):
    a=y['2011':].to_numpy()
    for t_,dec in (('tel quel',0),('moitié',a.mean()/2)): s=rng.integers(0,len(a)-63,(4000,21)); u=np.stack([a[s+j]-dec for j in range(63)],2).reshape(4000,-1)[:,:1260]; c=np.cumprod(1+u,1); w_=(c/np.maximum.accumulate(np.maximum(c,1),1)-1).min(1); print(n,t_,f"médiane {np.median(c[:,-1]**.2-1):+.0%} | perte>20 % {(w_<-.2).mean():.0%} >30 % {(w_<-.3).mean():.0%}")
