"""Fin de mois à l'étranger avec les taux officiels (Banque du Canada, Bundesbank, RBA, MoF Japon, Banque d'Angleterre), obligation à 10 ans reconstituée. Années d'avant les ETF jamais vues. Puis tableau sur 15 ans."""
import sys,io as _io,re
_o=sys.stdout; sys.stdout=_io.StringIO()
from science2 import *
sys.stdout=_o
D_='/tmp/fut/taux/'
def num(s): return pd.to_numeric(s,errors='coerce').dropna()
def lire():
    o={}; t=open(D_+'ca.csv',encoding='utf-8-sig').read(); i=t.index('"OBSERVATIONS"'); c=pd.read_csv(_io.StringIO(t[i:].split('\n',1)[1]),index_col=0); c.index=pd.to_datetime(c.index); lab=re.findall(r'"(BD\.[^"]+)"',t[:i]); col=[x for x in c.columns if '10YR' in x][0]; o['Canada']=num(c[col])
    c=pd.read_csv(D_+'de.csv',skiprows=9,header=None,encoding='utf-8-sig'); c=c[c[0].astype(str).str.match(r'\d{4}-')]; o['Allemagne']=num(pd.Series(c[1].to_numpy(),pd.to_datetime(c[0])))
    L_=open(D_+'au.csv',encoding='utf-8-sig',errors='replace').read().split('\n'); r=[x.split(',') for x in L_ if re.match(r'\d{2}-\w{3}-\d{4}',x) and x.count(',')>=4]; o['Australie']=num(pd.Series([x[4] for x in r],pd.to_datetime([x[0] for x in r],format='%d-%b-%Y')))
    c=pd.read_csv(D_+'jp.csv',skiprows=1); o['Japon']=num(pd.Series(c['10Y'].to_numpy(),pd.to_datetime(c['Date'],errors='coerce'))); c=pd.read_csv(D_+'uk.csv'); o['Royaume-Uni']=num(pd.Series(c.iloc[:,1].to_numpy(),pd.to_datetime(c.iloc[:,0],format='%d %b %Y')))
    return {k:v[v.index.notna()].sort_index() for k,v in o.items()}
def oblig(y,n=10): y=y/100; D=(1-(1+y/2)**(-2*n))/y; dy=y.diff(); gap=y.index.to_series().diff().dt.days; r=-D.shift(1)*dy+.5*(D.shift(1)*dy)**2; return r.where((gap<=7)&(dy.abs()<.008),0).fillna(0)
if __name__=="__main__":
    TX=lire()
    for k,y in TX.items():
        r=oblig(y); q=jours(r.index,5,5); h=q*r-q.diff().abs().fillna(0)*F1; u=r.index[0].year
        print(f"{k:12s} depuis {r.index[0].date()} : "+' | '.join(f"{a}-{b} S {sh(h[a:b]):+.2f}" for a,b in (('1975','1989'),('1990','1999'),('2000','2009'),('2010','2017'),('2018','2026')) if len(h[a:b])>600)+f" | 2000-26 t {h['2000':].mean()/h['2000':].std()*len(h['2000':])**.5:+.1f} | placebo -5j {sh(jours(r.index,5,5,-5)['2000':]*r['2000':]):+.2f} +5j {sh(jours(r.index,5,5,5)['2000':]*r['2000':]):+.2f}",flush=True)
    AL=pd.read_pickle('/tmp/etudes2/AL.pkl'); g_f=reeq(.5)+panier(.5); N=add(base_ib+g_f,fut); SP=R.SPY.reindex(REF.index).fillna(0); T=pd.DataFrame({'alpaca':AL,'ibkr':IB,'ibkr+':N,'sp':SP})['2012':]; an=(1+T).groupby(T.index.year).prod()-1; print((100*an).round(1).to_string())
    for k in T: e=(1+T[k]).cumprod(); print(k,f"{m(T[k])[0]:+.1%}/an perte {(e/e.cummax()-1).min():.1%} 100k -> {e.iloc[-1]/10:.2f} M$ Sharpe {m(T[k])[1]:.2f} années négatives {(an[k]<0).sum()} pire {an[k].min():+.1%}")
    # économies : SSO et QLD remplacés par des futures (1,6 %/an de frais d'ETF, moins 0,4 % de financement des futures)
    eco=.012/252; L_=(R.SSO.notna()).astype(float); print('gain si SSO et QLD passent en futures, à 30 %% de poids moyen : environ +%.1f point'%(100*.012*.30))
    for nom,c_ in (('frais x2 sur les nouvelles poches',add(base_ib+reeq(.5,f=2)+panier(.5,2),fut)),('frais x3',add(base_ib+reeq(.5,f=3)+panier(.5,3),fut)),('un jour de retard sur le rééquilibrage',add(base_ib+reeq(.5).shift(0)*0+((-S1.shift(2)/.015).fillna(0)+poids_cal().shift(1).fillna(0)).div(2).clip(-3,3).mul(.5)*(es-t10).fillna(0)+panier(.5),fut)),('rééquilibrage nul depuis 2023, comme observé',N)): print(f"{nom:46s} {m(c_['2011':])[0]:+.1%} perte {m(c_['2011':])[2]:.1%}")
    w=((-S1.shift(1)/.015).fillna(0)+poids_cal().fillna(0))/2*.5; print('poids S&P du rééquilibrage : moyen %.2f max %.2f'%(w['2011':].abs().mean(),w['2011':].abs().max()),'plus gros jours',N['2011':].nsmallest(4).round(3).to_dict())
