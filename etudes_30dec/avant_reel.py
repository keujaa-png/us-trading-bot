from final2011 import *
def ancien(cout=1e-4,vixy=VX):
    r,mg=B0(); r=r.reindex(i).fillna(0); mg=mg.reindex(i).ffill().fillna(.5); w=vixy.reindex(i).fillna(0).where(i>='2011-01-10',0); q=w.shift(1).fillna(0); tx=bil.reindex(i).fillna(0); E=(1-mg-.5*w).clip(lower=0); cap=.95*E*2
    ez=np.minimum(1.,cap.shift(1).fillna(1.)); es=np.minimum(1.,cap); z=zone.where(~rl,vr.zq-vr.nz*2*cout).reindex(i).fillna(0); fl=ibs.where(~rl,vr.soir==1).astype(bool); g=gap.where(~rl.shift(1).fillna(False).astype(bool),vr.sq.shift(1)).reindex(i).fillna(0); h=(es*fl.reindex(i)).shift(1).fillna(0); d=nuits.reindex(i)
    return (r+ez*z+h*(g-2*cout)-h*(tx+.025/360*d)+q*(R.VIXY.reindex(i).fillna(0)-tx-.025/252)-w.diff().abs().fillna(0)*5e-4)['2011':]
y=jouer(); a=ancien(); sp=R.SPY[i]['2011':]; print('nouveau',f(y)); print('ancien, mêmes signaux réels',f(a),'| 2016-02->',f(a['2016-02-02':]))
T=pd.DataFrame({'nouveau':Yr(y),'ancien':Yr(a),'S&P':Yr(sp)}); print(T.map(lambda v:f"{v*100:+.1f}").T.to_string()); print('nouveau > ancien',int((T.nouveau>T.ancien).sum()),'/16'); print('100 000 $ ->',{n:round(1e5*(1+x).prod()) for n,x in (('n',y),('a',a),('sp',sp))})
