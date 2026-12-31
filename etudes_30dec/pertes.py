"""D'où viennent les grosses baisses du robot en ligne (zone au VWAP, VIXY filtré à 50 j) ?"""
import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from scie import *
from egal import pires
sys.stdout=_o
vx50=VX.where(S<m50,0); REF,dd_=jouer(depuis='2007',b=bon,zexpo=ZR,vixy=vx50,det=True)
if __name__=="__main__":
    print('en ligne maintenant',f(REF['2011':]),'| 2007-10',f(REF['2007':'2010']))
    x=REF; e_=(1+x).cumprod(); dd=e_/e_.cummax()-1; z=dd.copy(); K=['base','zone','soir','vixy']
    for _ in range(14):
        b_=z.idxmin(); a_=e_[:b_].idxmax(); r2=dd[b_:][dd[b_:]>=-1e-9].index; fin=r2[0] if len(r2) else dd.index[-1]; w=dd_[K][a_:b_].iloc[1:]; s_=S[a_:b_]; print(f"{a_.date()} -> {b_.date()} ({len(w):3d} j) {z.min():.1%} | "+' '.join(f"{k} {100*w[k].sum():+5.1f}" for k in K)+f" | S&P {100*(s_.iloc[-1]/s_.iloc[0]-1):+.0f} % | pire jour {100*x[a_:b_].min():.1f}"); z[a_:fin]=0
    j=x['2011':].nsmallest(12); print('\npires jours'); print((100*dd_.loc[j.index,K]).round(1).assign(total=(100*j).round(1)).to_string())
