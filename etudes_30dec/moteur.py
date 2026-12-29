"""Moteur commun aux 4 stratégies avec les VRAIES marges du compte Alpaca (lues le 29 déc. 2026, compte x2) :
marge initiale 50 % pour un titre normal, 100 % pour SSO/QLD, 75 % pour TQQQ/SQQQ (supposé pareil pour UPRO/SOXL).
Pouvoir d'achat = 2 x (capital - marges). QQQ permet donc 2 x E d'exposition, TQQQ 4 x E (E = marge libre)."""
import os,sys,base64,zlib,io,pickle; os.environ.setdefault("ALPACA_API_KEY","x"); os.environ.setdefault("ALPACA_SECRET_KEY","x"); sys.path[:0]=['/tmp/etude','/tmp']
import pandas as pd,numpy as np,yfinance as yf,base_strategy as bs,warnings; warnings.filterwarnings('ignore')
F='/tmp/etudes2/donnees.pkl'
def lire(f):
    l=[x for x in open(f,encoding='utf8',errors='ignore').read().split('\n') if 'SERIES H4s' in x][0]
    return pd.read_csv(io.StringIO(zlib.decompressobj(31).decompress(base64.b64decode(l.split('SERIES ')[1].strip())).decode()),index_col=0,parse_dates=True)
def charger():
    if os.path.exists(F): return pickle.load(open(F,'rb'))
    u=sorted(set(bs.SIGNAL_TICKERS+bs.HOLDABLE)); x=["TQQQ","UPRO","SOXL","SMH","IWM","MDY","EFA","EEM","VNQ","TLT","DBC","VIXY","SVXY","PSQ"]
    d=yf.download(u+x+["GC=F","^IRX","VFITX","VFISX","^NDX","^VIX","^VIX3M"],start="1998-12-01",auto_adjust=True,progress=False); C,O,H,L=(d[k].copy() for k in ("Close","Open","High","Low"))
    ok=C.SPY.notna()&C.XLK.notna(); C,O,H,L=C[ok],O[ok],H[ok],L[ok]; tx=C["^IRX"].ffill()/100/252
    def colle(x,ret):
        r=C[x].pct_change(); r=r.where(r.notna(),ret).fillna(0); p=(1+r).cumprod(); f=C[x].last_valid_index(); v=C[x].isna(); C[x]=p/p[f]*C.at[f,x]; O[x]=O[x].where(~v&O[x].notna(),C[x].shift(1)).fillna(C[x])
    colle("QQQ",C["^NDX"].pct_change()); colle("IEF",C.VFITX.pct_change()); colle("SHY",C.VFISX.pct_change()); colle("GLD",C["GC=F"].ffill().pct_change().fillna(0)); colle("BIL",tx)
    for a,b,n,fr in (("SPY","SSO",2,.009),("QQQ","QLD",2,.0095),("SPY","UPRO",3,.009),("QQQ","TQQQ",3,.0095)):
        v=C[b].isna(); g=O[a]/C[a].shift(1)-1; colle(b,n*C[a].pct_change()-(n-1)*tx-fr/252); O.loc[v,b]=(C[b].shift(1)*(1+n*g))[v].fillna(C[b][v])
    C,O=C.ffill(),O.ffill(); r=(C,O,H,L); pickle.dump(r,open(F,'wb')); return r
C,O,H,L=charger(); C,O,H,L=(x[x.index<='2026-12-28'] for x in (C,O,H,L)); I=C.index; R=C.pct_change()
i=I[I>='2000-01-03']; bil=R.BIL; S,Q=C.SPY,C.QQQ; V,V3=C["^VIX"],C["^VIX3M"]; ratio=(V/V3); al=(V>V3)&V3.notna(); s200=S>S.rolling(200).mean(); q200=Q>Q.rolling(200).mean(); fort=al&~s200
t=lire('/tmp/trois.log'); a_=lire('/tmp/avant.log').zone; sp_=pd.read_pickle('/tmp/etudes2/zspy.pkl'); q0=t.index[0]
zone=pd.concat([sp_[:'2011-12-31'],a_['2012-01-01':][lambda s:s.index<q0],t.zone]).reindex(I).fillna(0)
ibs=((Q-L.QQQ)/(H.QQQ-L.QQQ))<.2; gap=(O.QQQ/Q.shift(1)-1); gap=gap.where(gap.abs()<.2,0); nuits=pd.Series(I,I).diff().dt.days
MARGE={"SSO":1.,"QLD":1.,"TQQQ":.75,"UPRO":.75,"SOXL":.75}
def vals(s,d=False): return s.reindex(I).fillna(d)
_cache={}
def base(nom,cible,quand='semaine',frais=5e-4,debut=253):
    """cible(c,j,sem,mois,etat) -> poids voulus ou None. Renvoie (rendements, marge initiale prise à la clôture)."""
    if (nom,frais) in _cache: return _cache[(nom,frais)]
    s=pd.Series(I,index=I); iso=I.isocalendar(); sem=set(s.groupby([iso.year.values,iso.week.values]).tail(1)); mois=set(s.groupby(I.to_period("M")).tail(1)); cols={x:n for n,x in enumerate(C.columns)}; cv,ov=C.to_numpy(),O.to_numpy()
    pos,cash,att,etat,val,out,mg={},1.,None,{},1.,{},{}
    for n in range(debut,len(I)):
        j=I[n]
        if att is not None:
            v=cash+sum(q*ov[n,cols[x]] for x,q in pos.items()); v-=sum(abs(att.get(x,0)*v-pos.get(x,0)*ov[n,cols[x]]) for x in set(att)|set(pos))*frais; pos={x:w*v/ov[n,cols[x]] for x,w in att.items() if w>0}; cash=v-sum(q*ov[n,cols[x]] for x,q in pos.items()); att=None
        v=cash+sum(q*cv[n,cols[x]] for x,q in pos.items())
        if pos: out[j]=v/val-1; mg[j]=sum(q*cv[n,cols[x]]*MARGE.get(x,.5) for x,q in pos.items())/v
        val=v; att=cible(j,j in sem,j in mois,etat)
    r=(pd.Series(out),pd.Series(mg)); _cache[(nom,frais)]=r; return r
CU=C[sorted(set(bs.SIGNAL_TICKERS+bs.HOLDABLE))]
def cible(lev=lambda j:{"SPY":("SSO",.25),"QQQ":("QLD",.25)},sortie=False,panique=None,univers=None,top=3,dm=.5):
    """Dual Momentum + tendance. lev(j) : ETF et part par indice. sortie : vend l'ETF à levier dès le jour où l'indice passe sous sa moyenne. panique(j) : tout en BIL."""
    U=univers or bs.OFFENSIVE; sc=sum(C[list(set(U+["IEF","SHY"]))].pct_change(n) for n in bs.LOOKBACKS)/3; up={"SPY":s200,"QQQ":q200}; b126=(C.IEF.pct_change(126)>C.SHY.pct_change(126))
    def f(j,sem,mois,e):
        ch=False
        if mois:
            x=sc.loc[j]; w={}
            for a in x[U].dropna().nlargest(top).index:
                d=a if x[a]>x.SHY else "IEF" if x.IEF>x.SHY else "BIL"; w[d]=w.get(d,0)+dm/top
            e['dm']=w; ch=True
        P=lev(j)
        if sem: e['t']={a:bool(up[a][j]) for a in up}
        elif sortie and 't' in e:
            for a in up:
                if e['t'][a] and not up[a][j]: e['t'][a]=False
        pan=bool(panique is not None and panique.at[j])
        if 'dm' not in e or 't' not in e: return None
        w=dict(e['dm'])
        for a,(etf,p) in P.items():
            d=etf if e['t'][a] else "IEF" if b126[j] else "BIL"; w[d]=w.get(d,0)+p
        if pan: w={"BIL":1.}
        r=1-sum(w.values())
        if r>1e-9: w["BIL"]=w.get("BIL",0)+r
        cle=(tuple(sorted(e['t'].items())),pan,tuple(sorted(P.items())),bool(b126[j]) if sem or ch else e.get('b'))
        if sem or ch: e['b']=bool(b126[j])
        if ch or cle!=e.get('cle'): e['cle']=cle; return w
        return None
    return f
def total(b,z=1.,s=1.,zt=False,st=False,vixy=None,plus=None,fz=1e-4,fb=5e-4,theorie=False,soir_ok=None,det=False):
    """z, s : exposition visée de la zone et du soir (nombre ou série décidée la veille). zt/st : via TQQQ/SQQQ. vixy : part à la clôture. plus : [(poids à la clôture, rendement, marge)]."""
    r,mg=b; r=r.reindex(i).fillna(0); mg=mg.reindex(i).ffill().fillna(.5); w=(vixy if vixy is not None else pd.Series(0.,I)).reindex(i).fillna(0).where(R.VIXY.reindex(i).shift(-1).notna()|(i==i[-1]),0)
    x=r.copy(); prise=mg+.5*w
    for pw,pr,pm in (plus or []):
        pw=pw.reindex(i).fillna(0); q=pw.shift(1).fillna(0); prise=prise+pw*pm; x+=q*(pr.reindex(i).fillna(0)-(bil.reindex(i)+.025/252))-pw.diff().abs().fillna(0)*fb
    E=(1-prise).clip(lower=0); cap=lambda e,tq:.95*e*(4 if tq else 2)
    zz=(z if np.isscalar(z) else z.reindex(i).fillna(0)); ss=(s if np.isscalar(s) else s.reindex(i).fillna(0))
    ez=np.minimum(.95*zz if theorie else zz,.95 if theorie else cap(E.shift(1).fillna(.5),zt)); es=np.minimum(.95*ss if theorie else ss,.95 if theorie else cap(E,st))
    sig=ibs if soir_ok is None else ibs&soir_ok; es=pd.Series(es,i)*sig.reindex(i).fillna(False)
    h=es.shift(1).fillna(0); d=nuits.reindex(i); tx=bil.reindex(i).fillna(0); cout=(tx/ d.clip(lower=1)*0+tx+.025/360*d)
    gz=pd.Series(ez,i)*zone.reindex(i)-(pd.Series(ez,i)*(zone.reindex(i)!=0)*2*(fz-1e-4)*1.); gs=h*(gap.reindex(i)-2e-4*(fz/1e-4))-(h/3 if st else h)*cout-(h*2/3*tx if st else 0)
    q=w.shift(1).fillna(0); gv=q*(R.VIXY.reindex(i).fillna(0)-tx-.025/252)-w.diff().abs().fillna(0)*fb; y=x+gz+gs+gv
    return (y,dict(E=E,ez=pd.Series(ez,i),base=r,zone=gz,soir=gs,vixy=gv)) if det else y
def m(x): e=(1+x).cumprod(); return e.iloc[-1]**(252/len(x))-1,x.mean()/x.std()*252**.5,(e/e.cummax().clip(lower=1)-1).min()
Yr=lambda x:(1+x).groupby(x.index.year).prod()-1
VX=(.10*al.astype(float)).where(~fort,.20); VX10=.10*al.astype(float)
B0=lambda f=5e-4:base('B0',cible(),frais=f)
