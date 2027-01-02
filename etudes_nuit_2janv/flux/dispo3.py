from outils import *
for lot in (["PFF","EPI"],["IITB.L","SITB.L","IITB.MI","BTP10.MI"],["IFRB.L","SFRB.L","FRXB.PA","MTD.PA","MTE.PA"]):
    d=brut(lot) if True else None
    for t in d["Close"]:
        s=d["Close"][t].dropna(); r=s.pct_change(); k=(r.abs()>.02)&((r+r.shift(-1)).abs()<.3*r.abs())
        print(t,s.index[0].date(),s.index[-1].date(),len(s),"max",round(r.abs().max(),3),"pics",k.sum(),"r=0",round((r==0).mean(),3),"vol",round(r.std()*252**.5,3),flush=True)
