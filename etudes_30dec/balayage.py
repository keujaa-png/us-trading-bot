"""Maximum d'idées, règles fixées avant résultats. Référence : les 4 stratégies, zone et soir via TQQQ/SQQQ (exposition 1x), VIXY 10/20.
Choix fait sur 2008-2016 SEULEMENT, puis vérifié sur 2017-2026 et sur 2000-2007 (2 stratégies)."""
from moteur import *
haut52=S>=.97*S.rolling(252).max(); fou=s200&q200&(V<20)&(ratio.fillna(.9)<.95)&haut52; mou=s200&(S.pct_change(20).abs()<.02)&(V<20); hausse2=s200&q200
v20=(C.QQQ.pct_change()).rolling(14).std(); vz=zone.rolling(60).std()
X=lambda a,b,p=.25,q=.25:(lambda j:{"SPY":(a,p),"QQQ":(b,q)})
def L(si,oui,non): return lambda j: oui if si.at[j] else non
n2={"SPY":("SSO",.25),"QQQ":("QLD",.25)}; n3={"SPY":("UPRO",.25),"QQQ":("TQQQ",.25)}
B=lambda nom,**k:(lambda f=5e-4:base(nom,cible(**k),frais=f)); D={}
ref=dict(z=1.,s=1.,zt=True,st=True,vixy=VX)
def idee(n,b=B0,**k): D[n]=(b,{**ref,**k})
idee('RÉFÉRENCE')
# --- périodes folles : plus de levier
idee('F1 ETF x3 au lieu de x2, toujours',B('x3',lev=lambda j:n3)); idee('F2 ETF x3 en hausse folle seulement',B('x3f',lev=L(fou,n3,n2))); idee('F3 ETF x3 si VIX < 20',B('x3v',lev=L(V<20,n3,n2)))
idee('F4 tout en ETF x2 en hausse folle',B('x2full',lev=lambda j:n2,dm=.5)) if False else None
idee('F5 TQQQ 50 % à la place de SSO + QLD',B('tq50',lev=lambda j:{"SPY":("UPRO",0.),"QQQ":("TQQQ",.5)})); idee('F6 QLD 50 % (Nasdaq seul)',B('qld50',lev=lambda j:{"SPY":("SSO",0.),"QQQ":("QLD",.5)}))
idee('F7 meilleur secteur seul (top 1)',B('top1',top=1)); idee('F8 25 % secteurs, 75 % ETF x2',B('dm25',lev=X("SSO","QLD",.375,.375),dm=.25)); idee('F9 25 % secteurs, 75 % ETF x3',B('dm25x3',lev=X("UPRO","TQQQ",.375,.375),dm=.25)); idee('F10 100 % ETF x3 (sans secteurs)',B('dm0x3',lev=X("UPRO","TQQQ",.5,.5),dm=0.))
idee('F11 semi-conducteurs x3 au lieu de SSO',B('soxl',lev=lambda j:{"SPY":("SOXL",.25),"QQQ":("QLD",.25)}))
# --- zone et soir plus gros
for z_ in (1.5,2.,3.): idee(f'Z{z_:g} zone à {z_:g}x',z=z_)
cv=(.02/v20).clip(upper=4).shift(1); idee('Zv zone réglée sur 2 % de risque par jour (max 4x)',z=vals(cv,1.)); idee('Zf zone 2x si marché agité (VIX > 20)',z=vals((1+(V>20).astype(float)).shift(1),1.)); idee('Zm zone 2x si marché calme (VIX < 15)',z=vals((1+(V<15).astype(float)).shift(1),1.))
for s_ in (1.5,2.): idee(f'S{s_:g} soir à {s_:g}x',s=s_)
idee('S+ soir seulement si S&P en hausse',soir_ok=s200); idee('S2+ soir 2x, seulement si S&P en hausse',s=2.,soir_ok=s200); idee('S- soir jamais pendant alerte VIX',soir_ok=~al)
# --- chutes : plus de couverture
for a,b_ in ((.1,.3),(.1,.5),(.2,.2),(.2,.4),(.3,.5)): idee(f'H VIXY {a:.0%} puis {b_:.0%}',vixy=(a*al.astype(float)).where(~fort,b_))
r105=al&(ratio>=1.05); idee('H VIXY 50 % si VIX > 1,05 x VIX3M',vixy=(.1*al.astype(float)).where(~r105,.5))
idee('H tout vendre si alerte forte',B('pan',panique=fort)); idee('H tout vendre si alerte simple',B('pan1',panique=al)); idee('H tout vendre + VIXY 30 %',B('pan',panique=fort),vixy=(.1*al.astype(float)).where(~fort,.3)); idee('H tout vendre + VIXY 50 %',B('pan',panique=fort),vixy=(.1*al.astype(float)).where(~fort,.5))
idee('H sortie des ETF x2 le jour même',B('sortie',sortie=True)); idee('H short Nasdaq 50 % si alerte forte',plus=[(.5*fort.astype(float),-R.QQQ+2*bil,.5)]); idee('H short Nasdaq 50 % si les 2 indices en baisse',plus=[(.5*(~s200&~q200).astype(float),-R.QQQ+2*bil,.5)])
idee('H secteurs en BIL si S&P en baisse',B('panS',panique=~s200))
# --- marché mou / merdique
sv=R.SVXY.where(I>='2018-02-28',R.SVXY/2); calme=(ratio<=.9)&s200; rs=S.diff(); u_=rs.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); d_=(-rs.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); rsi=100-100/(1+u_/d_)
def etat(a,b):
    p,o=0,[]
    for x,y in zip(a.fillna(False),b.fillna(False)): p=1 if x else 0 if y else p; o.append(p)
    return pd.Series(o,a.index,dtype=float)
rep=etat((rsi<10)&s200,S>S.rolling(5).mean()); per=pd.Series(I,I).groupby(I.to_period('M')); rg=per.cumcount(); rs_=per.transform('size')-1-rg; fdm=((rs_<=1)|(rg<=1)).astype(float)
idee('M vendre la peur : SVXY 20 % si calme',plus=[(.2*calme.astype(float),sv,.5)]); idee('M achat des replis S&P 50 %',plus=[(.5*rep,R.SPY,.5)]); idee('M achat des replis via UPRO 25 %',plus=[(.25*rep,R.UPRO,.75)]); idee('M fin/début de mois 50 %',plus=[(.5*fdm,R.SPY,.5)])
idee('M nuit QQQ tous les soirs si mou, 50 %',plus=[(.5*mou.astype(float),(O.QQQ/Q.shift(1)-1).where(lambda x:x.abs()<.2,0),.5)]); idee('M or 25 % si or en tendance',plus=[(.25*(C.GLD>C.GLD.rolling(200).mean()).astype(float),R.GLD,.5)]); idee('M obligations 20 ans 25 % si en tendance',plus=[(.25*(C.TLT>C.TLT.rolling(200).mean()).astype(float),R.TLT,.5)])
U2=bs.OFFENSIVE+["IWM","MDY","EFA","EEM","VNQ","TLT","DBC"]; idee('M univers élargi (monde, immo, matières)',B('univ',univers=U2)); idee('M marché mou : ETF x2 remplacés par secteurs',B('mou',lev=L(mou,{"SPY":("SSO",.1),"QQQ":("QLD",.1)},n2)))
try:
    bt=yf.download("BTC-USD",start="2014-09-17",auto_adjust=True,progress=False,multi_level_index=False).Close; ok=(bt>bt.rolling(200).mean()); bj=bt.reindex(I,method='ffill'); idee('M Bitcoin 10 % si en tendance (2015->)',plus=[(.10*ok.reindex(I,method='ffill').fillna(False).astype(float),bj.pct_change().fillna(0)-.002/20,1.)])
except Exception as e: print('btc',e)
def ev(n,f=1): b,k=D[n]; return total(b(5e-4*f),**k,fz=1e-4*f,fb=5e-4*f)
if __name__=="__main__":
    r=ev('RÉFÉRENCE'); P=(('2000','2007'),('2008','2016'),('2017','2026'),('2008','2026')); mr=[m(r[a:b]) for a,b in P]; sp=(1+R.SPY[i]).groupby(i.to_period('M')).prod()-1; sp=sp['2008':]; MO=sp[sp.abs()<=.02].index; HA=sp[sp>.02].index; BA=sp[sp<-.02].index; mm=lambda x:(1+x).groupby(x.index.to_period('M')).prod()-1
    print('jours fou',f"{fou['2008':].mean():.0%}",'mou',f"{mou['2008':].mean():.0%}"); print(f"{'':52s} 2000-07 (perte) | 2008-16 (perte) S | 2017-26 (perte) S | 2008-26 (perte) | mois : baisse, mou, hausse | frais x2")
    rows=[]
    for n in D:
        x=ev(n); q=[m(x[a:b]) for a,b in P]; o=mm(x['2008':]); x2=m(ev(n,2)['2008':]); ok='A' if q[1][0]>mr[1][0]+.01 and q[1][1]>=mr[1][1]-.02 else ''; ok+='B' if q[2][0]>mr[2][0]+.01 and q[2][1]>=mr[2][1]-.02 else ''; rows.append((n,q))
        print(f"{n:52s} {q[0][0]:+6.1%} ({q[0][2]:4.0%}) | {q[1][0]:+6.1%} ({q[1][2]:4.0%}) {q[1][1]:.2f} | {q[2][0]:+6.1%} ({q[2][2]:4.0%}) {q[2][1]:.2f} | {q[3][0]:+6.1%} ({q[3][2]:4.0%}) | {o[BA].mean():+.1%} {o[MO].mean():+.1%} {o[HA].mean():+.1%} | {x2[0]:+.1%} {ok}")
