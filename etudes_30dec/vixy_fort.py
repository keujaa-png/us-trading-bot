"""Plus de VIXY quand le signal est puissant. Règles écrites AVANT de voir les résultats (30 déc. 2026).
Aujourd'hui : 10 % de VIXY quand VIX > VIX3M. Testé : monter à 20, 30 ou 50 % seulement quand le signal est « fort ».
Signal fort, 5 définitions : ratio VIX/VIX3M >= 1,05 ; >= 1,10 ; alerte et VIX >= 30 ; alerte et S&P sous sa moyenne 200 j ; alerte et S&P au plus bas de 20 j.
Critères : perte max du total réduite d'au moins 2 points ET moins de 1 point/an perdu sur CHACUNE des deux moitiés, frais doublés compris.
VIXY n'est pas finançable : chaque point de VIXY retire 2 points de pouvoir d'achat à la zone et à l'achat du soir.
"""
import os,sys,base64,zlib,io; os.environ.setdefault("ALPACA_API_KEY","x"); os.environ.setdefault("ALPACA_SECRET_KEY","x"); sys.path[:0]=['/tmp/etude','/tmp']
import pandas as pd,numpy as np,backtest_krach as k
def lire(f):
    l=[x for x in open(f,encoding='utf8',errors='ignore').read().split('\n') if 'SERIES H4s' in x][0]
    return pd.read_csv(io.StringIO(zlib.decompressobj(31).decompress(base64.b64decode(l.split('SERIES ')[1].strip())).decode()),index_col=0,parse_dates=True)
t=lire('/tmp/trois.log'); a=lire('/tmp/avant.log').zone; sp=pd.read_pickle('/tmp/etudes2/zspy.pkl'); i=k.i; q0=t.index[0]
zone=pd.concat([sp[:'2011-12-31'],a['2012-01-01':][lambda s:s.index<q0],t.zone]).reindex(i).fillna(0)          # SPY avant 2012, Nasdaq CFD 2012-01/2017, QQQ ensuite
d=k.yf.download("QQQ",start="2004-11-19",auto_adjust=True,progress=False,multi_level_index=False); ibs=((d.Close-d.Low)/(d.High-d.Low))<.2; j=pd.Series(d.index,d.index).diff().dt.days
so=(d.Open/d.Close.shift(1)-1-.025/360*j-k.bil.reindex(d.index).fillna(0)-2e-4).where(ibs.shift(1).fillna(False).astype(bool),0).reindex(i).fillna(0); so=so.where(so.index<q0,t.soir.reindex(i)).fillna(0)
base=k.base.where(k.base.index<q0,t.robot.reindex(i)).fillna(0); vix=k.r("VIXY"); S=k.S; ratio=(k.V/k.V3); al=k.alerte
F={"VIX/VIX3M >= 1,05":ratio>=1.05,"VIX/VIX3M >= 1,10":ratio>=1.10,"alerte + VIX >= 30":al&(k.V>=30),"alerte + S&P sous moy. 200 j":al&(S<k.s200),"alerte + S&P plus bas 20 j":al&k.bas20}
def total(w,f=5e-4,b=base,so=so):
    w=w.reindex(i).fillna(0); tenu=w.shift(1).fillna(0); wz=.95*(1-2*tenu).clip(lower=0); ws=.95*(1-2*tenu.shift(1).fillna(0)).clip(lower=0)
    return b+wz*zone+ws*so+k.ajout(w,vix,f)
def m(x): e=(1+x).cumprod(); return e.iloc[-1]**(252/len(x))-1,x.mean()/x.std()*252**.5,(e/e.cummax().clip(lower=1)-1).min()
w0=.10*al.astype(float); D='2011-01-10'
if __name__=="__main__":
    r0=total(0*w0)[D:]; r1=total(w0)[D:]; mi=r1.index[len(r1)//2]; print('de',r1.index[0].date(),'à',r1.index[-1].date(),'coupure',mi.date())
    KR=dict(a11=("2011-07-22","2011-10-03"),a15=("2015-08-10","2015-09-28"),f18=("2018-01-26","2018-02-08"),d18=("2018-10-03","2018-12-24"),k20=("2020-02-19","2020-03-23"),b22=("2022-01-03","2022-10-12"),a24=("2024-07-16","2024-08-05"),k25=("2025-02-19","2025-04-08"))
    def l(n,x,x2=None):
        A,B=m(x[x.index<mi]),m(x[x.index>=mi]); print(f"{n:44s} {m(x)[0]:+6.1%} S {m(x)[1]:.2f} perte {m(x)[2]:6.1%} | 1re {A[0]:+6.1%} {A[2]:6.1%} | 2e {B[0]:+6.1%} {B[2]:6.1%} | "+" ".join(f"{n2} {(1+x[u:v]).prod()-1:+.0%}" for n2,(u,v) in KR.items())+("" if x2 is None else f" | frais x2 {m(x2)[0]:+.1%}"))
    l("sans VIXY",r0); l("aujourd'hui : 10 %",r1,total(w0,1e-3)[D:])
    for n in (.2,.3,.5): l(f"toujours {n:.0%} en alerte",total(n*al.astype(float))[D:])
    for n,s in F.items():
        print(f"-- fort = {n} : {s.reindex(i)[D:].mean():.1%} des jours, VIXY le lendemain {vix.reindex(i)[s.shift(1).reindex(i).fillna(False).astype(bool)][D:].mean():+.2%}/j")
        for p in (.2,.3,.5): w=w0.where(~s,p); l(f"   10 % puis {p:.0%} si fort",total(w)[D:],total(w,1e-3)[D:])
    print("\n-- autres façons d'agir sur signal fort (VIXY reste à 10 %)")
    for n in ("VIX/VIX3M >= 1,05","alerte + S&P sous moy. 200 j"):
        s=F[n].reindex(i).fillna(False); c=k.coupe(1-s.astype(float),k.TR,.5,5e-4); l(f"vendre SSO/QLD si {n}",total(w0,b=base+c)[D:])
        c2=k.coupe(1-s.astype(float),k.base,1,5e-4); l(f"tout vendre (base) si {n}",total(w0,b=base+c2)[D:])
    e=(1+r1).cumprod(); dd=e/e.cummax()-1; print("\n-- 8 pires baisses du total actuel, et ce que VIXY 10 % y a rapporté"); x=dd.copy(); vx=k.ajout(w0,vix,5e-4)[D:]
    for _ in range(8):
        bas=x.idxmin(); haut=e[:bas].idxmax(); fin=dd[bas:][dd[bas:]>=-1e-9].index; fin=fin[0] if len(fin) else dd.index[-1]
        P=slice(haut,bas); al_=al.reindex(i)[P]; print(f"{haut.date()} -> {bas.date()} ({len(e[P])} j) {x.min():.1%} | jours d'alerte {al_.mean():.0%} | base {(base[P]).sum():+.1%} zone {(.95*zone[P]).sum():+.1%} soir {(.95*so[P]).sum():+.1%} VIXY {vx[P].sum():+.1%} | S&P {(1+k.r('SPY')[P]).prod()-1:+.1%}"); x[haut:fin]=0
