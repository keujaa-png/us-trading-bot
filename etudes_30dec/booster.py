"""Gagner plus SANS augmenter la perte max. Règles et critères fixés AVANT les résultats (30 déc. 2026).
Référence = version en ligne (filtres, réserve 20 %, zone à 2,5 % de risque par jour).
Retenue si : au moins +1 point/an sur 2011-26, gain positif sur CHACUNE des moitiés, perte max pas pire de plus de 0,5 point, et 2000-2010 ni moins rentable ni plus d'1 point de perte max en plus."""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from plusfort import *
sys.stdout=_o
s14=R.QQQ.rolling(14).std(); ZR=(.025/s14).clip(upper=2.).shift(1).reindex(i).fillna(1.); JJ=lambda b=bon,**k: jouer(depuis='2000',b=b,**{'zexpo':ZR,**k}); ref=JJ(); D3={}
F2=lambda a,j,c=.5:U(a,j)*max(0.,1-c*sum(not x.at[j] for x in (h,e)))
def Bx(nom,etfs,lev,dm=.5,top=3,taux=F2,extra_marge=None):
    """Variante : autres ETF (étiquette SPY/QQQ -> titre) et autres parts."""
    def g(sc=sum(C[list(bs.OFFENSIVE)+["IEF","SHY"]].pct_change(n) for n in bs.LOOKBACKS)/3,b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126))):
        def f(j,sem,mois,e_):
            ch=False
            if mois:
                x=sc.loc[j]; w={}
                for a in x[bs.OFFENSIVE].dropna().nlargest(top).index: d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+dm/top
                e_['dm']=w; ch=True
            if sem:
                n={a:round(taux(a,j),2) for a in etfs}
                if n!=e_.get('t'): e_['t']=n; ch=True
            if not ch or 'dm' not in e_ or 't' not in e_: return None
            w=dict(e_['dm'])
            for a,etf in etfs.items(): p=e_['t'][a]; w[etf]=w.get(etf,0)+lev*p; d="IEF" if b126.at[j] else "BIL"; w[d]=w.get(d,0)+lev*(1-p)
            return {a:p for a,p in w.items() if p>1e-9}
        return f
    return base(nom,g())
x2={"SPY":"SSO","QQQ":"QLD"}; x3={"SPY":"UPRO","QQQ":"TQQQ"}
# levier : plus fort, mais seulement quand les filtres sont bons
D3['Levier x3 au lieu de x2 (UPRO/TQQQ)']=JJ(res(Bx('x3f',x3,.25),GI(.2))); D3['Levier x3, réserve 30 %']=JJ(res(Bx('x3f',x3,.25),GI(.3))); D3['Poches de levier 30 % + 30 %, secteurs 40 %']=JJ(res(Bx('l30',x2,.30,dm=.40),GI(.2)))
calme=(C['^VIX']<20)&(h&e); D3['Levier x3 si VIX < 20 et filtres bons']=JJ(res(V('x3c',taux=F2),GI(.2))) if False else JJ(res(base('mix3',(lambda A2,A3:(lambda j,s,m_,e_:None))(0,0)) if False else Bx('x3f',x3,.17),GI(.2)))
D3['(ci-dessus = x3 à 17 % : même exposition que x2, moins de marge)']=D3.pop('Levier x3 si VIX < 20 et filtres bons')
m6={a:C[a].pct_change(126) for a in ("SPY","QQQ")}; fortf=lambda a,j:F2(a,j)*(2. if m6[a].at[j]>=m6["QQQ" if a=="SPY" else "SPY"].at[j] else 0.); D3['Tout le levier sur le plus fort de S&P / Nasdaq']=JJ(res(Bx('fort',x2,.25,taux=fortf),GI(.2))); D3['Levier sur le Nasdaq seul (QLD)']=JJ(res(Bx('qld',{"QQQ":"QLD"},.5),GI(.2)))
sm=(C.SMH>C.SMH.rolling(200).mean()).where(C.SMH.rolling(200).mean().notna(),True).astype(bool); D3['3e filtre : semi-conducteurs (SMH)']=JJ(res(B('xsmh',.5,[sm]),GI(.2)))
D3['Secteurs : 2 meilleurs au lieu de 3']=JJ(res(Bx('top2',x2,.25,top=2),GI(.2))); D3['Secteurs : le meilleur seul']=JJ(res(Bx('top1',x2,.25,top=1),GI(.2)))
# réserve plus active
def refuge(k_=126,noms=("GLD","IEF","TLT","DBC","BIL")):
    M_=C[list(noms)].pct_change(k_); fin=pd.Series(I,I).groupby(I.to_period('M')).transform('max')==I; ch=M_.fillna(-9).idxmax(axis=1).where(M_.notna().any(axis=1),'BIL').where(fin).ffill().fillna('BIL'); q=ch.shift(1).fillna('BIL'); r=pd.Series([R[a].get(j,0) for a,j in zip(q,I)],I).fillna(0); return r-(ch!=ch.shift(1)).astype(float)*5e-4
rf=refuge(); r_,mg_=b0; D3['Réserve 20 % sur le refuge le plus fort (or, obligations, matières)']=JJ((.8*r_+.2*rf.reindex(r_.index),mg_*.8+.1))
# achat du soir
sx=lambda c:(c/s14).clip(upper=2.).reindex(i).fillna(1.); D3['Soir jusqu\'à 1,5x, 2,5 % de risque']=JJ(sexpo=(.025/s14).clip(upper=1.5).reindex(i).fillna(1.)); D3['Soir jusqu\'à 2x, 2,5 % de risque']=JJ(sexpo=sx(.025)); D3['Soir jusqu\'à 2x, 2 % de risque']=JJ(sexpo=sx(.02))
def soirs(noms,part=None,seuil=.2):
    """Achat du soir sur plusieurs indices : 1x au total, partagé entre ceux qui donnent le signal ; QQQ garde les vrais signaux de 15h59."""
    y,d=jouer(depuis='2000',b=bon,zexpo=ZR,det=True); S_={}
    for n in noms: S_[n]=(((C[n]-L[n])/(H[n]-L[n]))<seuil) if n!='QQQ' else ibs.where(~rl,vr.soir==1).astype(bool)
    S_=pd.DataFrame(S_).reindex(i).fillna(False).astype(float); w=S_.div(S_.sum(axis=1).clip(lower=1),axis=0); g=pd.DataFrame({n:(O[n]/C[n].shift(1)-1) for n in noms}).where(lambda z:z.abs()<.15,0).reindex(i).fillna(0); g['QQQ']=(O.TQQQ/C.TQQQ.shift(1)-1).reindex(i).fillna(0)/3; g['QQQ']=g.QQQ.where(~rl.shift(1).fillna(False).astype(bool).reindex(i),(vr.sx/3).shift(1).reindex(i)).fillna(0)
    q=w.shift(1).fillna(0); dn=nuits.reindex(i); tx=bil.reindex(i).fillna(0); mg=bon[1].reindex(i).ffill().fillna(.5); E=(1-mg-.5*VX.reindex(i).fillna(0)).clip(lower=0); cap=np.minimum(1.,.95*E*4).shift(1).fillna(0)
    return y-d.soir+cap*((q*g).sum(axis=1)-q.sum(axis=1)*(2*3e-4/3)-q.sum(axis=1)/3*(tx+.025/360*dn)-q.sum(axis=1)*1e-4*(q.sum(axis=1)>0))
D3['(contrôle : soir QQQ seul, même calcul)']=soirs(['QQQ']); D3['Soir : QQQ + S&P 500']=soirs(['QQQ','SPY']); D3['Soir : QQQ + S&P + petites valeurs']=soirs(['QQQ','SPY','IWM']); D3['Soir : QQQ + S&P + petites valeurs + semi-conducteurs']=soirs(['QQQ','SPY','IWM','SMH'])
# poches en plus
rs=S.diff(); u_=rs.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); w_=(-rs.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); rsi=100-100/(1+u_/w_)
def etat(a,b):
    p,o_=0,[]
    for q_,z_ in zip(a.fillna(False),b.fillna(False)): p=1 if q_ else 0 if z_ else p; o_.append(p)
    return pd.Series(o_,a.index,dtype=float)
def poche(sig,part,x,pris='BIL'): q=(sig*part).reindex(i).fillna(0).shift(1).fillna(0); return q*(R[x].reindex(i).fillna(0)-bil.reindex(i).fillna(0)-.025/252)-(sig*part).reindex(i).diff().abs().fillna(0)*5e-4
rep=etat((rsi<10)&s200,S>S.rolling(5).mean()); D3['Achat des replis du S&P (UPRO 15 %)']=ref+poche(rep,.15,'UPRO'); D3['Achat des replis, seulement si filtres bons (UPRO 25 %)']=ref+poche(rep*(h&e).astype(float),.25,'UPRO')
D3['VIXY 10 / 30 %']=JJ(vixy=(.1*al.astype(float)).where(~fort,.3)); D3['Réserve à 10 %']=JJ(res(b0,GI(.1)))
if __name__=="__main__":
    P=(('2011','2026'),('2011','2018'),('2019','2026'),('2000','2010')); mr=[m(ref[a:b]) for a,b in P]
    def lig(n,x):
        q=[m(x[a:b]) for a,b in P]; dp=100*(q[0][2]-mr[0][2]); g=[100*(q[k][0]-mr[k][0]) for k in range(4)]; dv=100*(q[3][2]-mr[3][2]); ok='<<< RETENUE' if g[0]>=1 and g[1]>0 and g[2]>0 and dp>=-.5 and dv>=-1 and g[3]>=0 else ''
        print(f"{n:62s} {q[0][0]:+.1%} ({g[0]:+.1f}) perte {q[0][2]:.1%} ({dp:+.1f}) S {q[0][1]:.2f} | {g[1]:+.1f} {g[2]:+.1f} | 2000-10 {q[3][0]:+.1%} {q[3][2]:.0%} {ok}")
    lig('EN LIGNE',ref); [lig(n,x) for n,x in D3.items()]
