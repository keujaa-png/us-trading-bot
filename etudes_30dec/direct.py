"""Rejoue 2000-2026 avec les fonctions du robot en ligne (base_strategy du dépôt) et compare à l'étude."""
from final2011 import *
import base_strategy as live
assert live.__file__.startswith('/home/claude/us-trading-bot'), live.__file__
v=yf.download(["HYG","VWO","VWEHX","VEIEX"],start="1998-01-01",auto_adjust=True,progress=False).Close.reindex(I).ffill()
def suite(a,b): r=a.pct_change(); r=r.where(r.notna(),b.pct_change()).fillna(0); return (1+r).cumprod()
HY,EM=suite(v.HYG,v.VWEHX),suite(v.VWO,v.VEIEX); CL=C.assign(HYG=HY,VWO=EM)[list(dict.fromkeys(live.SIGNAL_TICKERS))]
def cible_live():
    def f(j,sem,mois,e):
        if not (sem or mois): return None
        try:
            t=live.trend_weights(CL,j) if sem else e.get('t'); d=live.dm_weights(CL,j) if mois else e.get('d')
        except ValueError: return None
        ch=mois or t!=e.get('t'); e['t'],e['d']=t,d
        return live.avec_reserve(live.merge(d,t)) if ch and t and d else None
    return f
if __name__=="__main__":
    b=base('live',cible_live(),debut=254); x=jouer(depuis='2000',b=b); y=x['2011':]
    print('robot en ligne, 2011-26',f(y),'| 2011-18',f(y[:'2018']),'| 2019-26',f(y['2019':]),'| 2000-07',f(x['2000':'2007']),'| 2008-10',f(x['2008':'2010'])); print('étude annonçait +28,1 % et 17 %'); print({int(a):f"{v_*100:+.1f}" for a,v_ in Yr(y).items()}); print('frais x2',f(jouer(b=b,cout=6e-4)))
    j=CL.index[-1]; print(j.date(),'filtres',live.filtres(CL,j),'HYG/moy',round(float(CL.HYG.iloc[-1]/CL.HYG.iloc[-200:].mean()-1)*100,2),'% VWO 126 j',round(float(CL.VWO.iloc[-1]/CL.VWO.iloc[-127]-1)*100,2),'%'); print('cibles',live.decide(CL.loc[:j],True,True)['targets'])
