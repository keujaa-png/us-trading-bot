"""10 M$ placés début 2021 : robot actuel (x1, avec le Canada), version prudente à 35 %/an, S&P 500 dividendes compris."""
import sys,io as _io,json
_o=sys.stdout; sys.stdout=_io.StringIO()
from neuf4 import *
sys.stdout=_o
s=Z0['2021':].fillna(0); sp=R.SPY.reindex(s.index).fillna(0); d=(np.log(1+m(s)[0])-np.log(1.35))/252; c=s-d; C_={'sim':s,'prud':c,'sp':sp}; E={k:10*(1+v).cumprod() for k,v in C_.items()}
print(s.index[0].date(),s.index[-1].date())
for k,v in E.items(): dd=v/v.cummax()-1; j=dd.idxmin(); hh=(v<v.cummax()).astype(int); g=(hh==0).cumsum(); print(k,'fin %.1f'%v.iloc[-1],'an %.1f %%'%(100*m(C_[k])[0]),'pire recul %.1f %% le %s'%(100*dd.min(),j.date()),'max sous le plus haut',int(hh.groupby(g).sum().max()),'séances',{a:round(100*x) for a,x in ((1+C_[k]).groupby(s.index.year).prod()-1).items()},{a:round(x,1) for a,x in v.groupby(v.index.year).last().items()})
M=pd.DataFrame(E); M=M.groupby(M.index.to_period('M')).last(); mo_='janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.'.split(); print(json.dumps(['début 2021']+[f"{mo_[p.month-1]} {p.year}" for p in M.index],ensure_ascii=False))
for k in M: print(k,json.dumps([10]+[round(float(x),1) for x in M[k]]))
