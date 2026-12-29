from balayage import *
sm=C.SMH.pct_change(); C['SOXL']=C.SOXL.where(C.SOXL.notna(),(1+(3*sm-2*bil-.0095/252).fillna(0)).cumprod()); 
v0=C.SOXL.first_valid_index(); r_=pd.Series(np.where(I<'2010-03-12',3*sm-2*bil-.0095/252,C.SOXL.pct_change()),I).fillna(0); C['SOXL']=(1+r_).cumprod(); O['SOXL']=(C.SOXL.shift(1)*(1+3*(O.SMH/C.SMH.shift(1)-1).clip(-.2,.2))).fillna(C.SOXL)
vfort=(.1*al.astype(float)).where(~r105,.5); vdeux=(.1*al.astype(float)).where(~(r105|fort),.5); v2030=(.1*al.astype(float)).where(~(r105|fort),.3)
tq=lambda j:{"SPY":("UPRO",0.),"QQQ":("TQQQ",.5)}; sx=lambda j:{"SPY":("SOXL",.25),"QQQ":("TQQQ",.25)}
BT=D['M Bitcoin 10 % si en tendance (2015->)'][1]['plus']
G={}
def c(n,b=B0,**k): G[n]=(b,{**ref,**k})
c('A. Actuel (limites réelles, QQQ)',zt=False,st=False); c('B. Zone et soir via TQQQ'); c('C. B + zone au maximum possible',z=3.); c('D. C + VIXY 50 % si signal très fort',z=3.,vixy=vfort); c('D2. C + VIXY 30 % si très fort ou fort',z=3.,vixy=v2030)
S_=B('sortie',sortie=True); c('E. D + sortie des ETF le jour même',S_,z=3.,vixy=vfort)
c('F. E avec ETF x3 (UPRO + TQQQ)',B('sx3',lev=lambda j:n3,sortie=True),z=3.,vixy=vfort); c('G. E avec 50 % TQQQ',B('stq',lev=tq,sortie=True),z=3.,vixy=vfort); c('G+ G + Bitcoin 10 %',B('stq',lev=tq,sortie=True),z=3.,vixy=vfort,plus=BT)
c('H. E avec TQQQ + semi-conducteurs x3',B('ssx',lev=sx,sortie=True),z=3.,vixy=vfort); c('I. 25 % secteurs, 75 % TQQQ',B('stq75',lev=lambda j:{"SPY":("UPRO",0.),"QQQ":("TQQQ",.75)},dm=.25,sortie=True),z=3.,vixy=vfort); c('J. 100 % TQQQ',B('stq100',lev=lambda j:{"SPY":("UPRO",0.),"QQQ":("TQQQ",1.)},dm=0.,sortie=True),z=3.,vixy=vfort)
def evg(n,f=1): b,k=G[n]; return total(b(5e-4*f),**k,fz=1e-4*f,fb=5e-4*f)
if __name__=="__main__":
    print(f"{'':42s} 2000-07 | 2008-16 S | 2017-26 S | 2008-26 (perte) | 2000-26 (perte) | frais x2 08-26 | pire jour, pire mois")
    W={}
    for n in G:
        x=W[n]=evg(n); q=[m(x[a:b]) for a,b in P_] if (P_:=(('2000','2007'),('2008','2016'),('2017','2026'),('2008','2026'),('2000','2026'))) else 0; x2=m(evg(n,2)['2008':]); mo=(1+x).groupby(x.index.to_period('M')).prod()-1
        print(f"{n:42s} {q[0][0]:+6.1%} ({q[0][2]:.0%}) | {q[1][0]:+6.1%} ({q[1][2]:.0%}) {q[1][1]:.2f} | {q[2][0]:+6.1%} ({q[2][2]:.0%}) {q[2][1]:.2f} | {q[3][0]:+6.1%} ({q[3][2]:.0%}) | {q[4][0]:+6.1%} ({q[4][2]:.0%}) | {x2[0]:+.1%} ({x2[2]:.0%}) | {x.min():+.1%} {mo.min():+.1%}")
    print(pd.DataFrame({n[:14]:Yr(x) for n,x in W.items()}|{'S&P':Yr(R.SPY[i])}).map(lambda v:f"{v*100:+.0f}").to_string())
    pickle.dump(W,open('/tmp/etudes2/W.pkl','wb')); rng=np.random.default_rng(1)
    def boot(x,ans=5,bloc=63,n=4000,dec=0.):
        a=x['2008':].to_numpy()-dec; N=ans*252; k_=N//bloc+1; s=rng.integers(0,len(a)-bloc,(n,k_)); y=np.stack([a[s+j] for j in range(bloc)],2).reshape(n,-1)[:,:N]; e=np.cumprod(1+y,1); g=e[:,-1]**(1/ans)-1; dd=(e/np.maximum.accumulate(np.maximum(e,1),1)-1).min(1); return g,dd
    print("\n5 ans tirés au sort dans 2008-2026 (blocs de 3 mois) : rendement/an médian [10 % pires ; 10 % meilleurs], chance de >= 50 %/an, chance de perdre 40 % en route ; puis en enlevant la moitié du gain")
    for n in ('A.','C.','E.','F.','G.','H.','J.'):
        q=next(a for a in G if a.startswith(n)); x=W[q]; mu=x['2008':].mean()
        for d_,t_ in ((0,'tel quel'),(mu/2,'moitié du gain')): g,dd=boot(x,dec=d_); print(f"{q:42s} {t_:15s} {np.median(g):+.0%} [{np.quantile(g,.1):+.0%} ; {np.quantile(g,.9):+.0%}] >=50 % : {(g>=.5).mean():.0%} | perte > 40 % : {(dd<-.4).mean():.0%}, > 30 % : {(dd<-.3).mean():.0%}")
