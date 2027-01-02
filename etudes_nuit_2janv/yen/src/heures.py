from series import *
from gotobi import jours_gotobi, JP
U=pd.read_pickle(D+"USDJPY_long.pkl"); G=jours_gotobi()
g=set(JP[G])
a_=U.pct_change(fill_method=None).abs(); t=a_.index.tz_convert(TK); tl=t.tz_localize(None)
q=(t.hour*60+t.minute>=540)&(t.hour*60+t.minute<=660); a_=a_[q]; tl=tl[q]; jg=np.isin(tl.normalize().values,np.array(list(g),dtype="datetime64[ns]"))
# le prix minute est étiqueté au début de la minute : 9h54 = minute qui finit à 9h55
ny=tl.tz_localize(TK).tz_convert(NY); ete=np.array([x.seconds for x in (ny.tz_localize(None)-ny.tz_convert("UTC").tz_localize(None))])!=(19*3600)
print("USDJPY pic absolu entre 9h et 11h Tokyo, jours gotobi, par an et saison (heure d'été US)")
for y in range(2001,2027):
    o=[]
    for s in (False,True):
        k=(tl.year==y)&jg&(ete==s); m=pd.Series(a_.to_numpy()[k],tl[k].strftime("%H:%M")).groupby(level=0).mean(); med=m.median(); o.append(" ".join(f"{i}x{v/med:.1f}" for i,v in m.nlargest(3).items()))
    print(y,"hiver",o[0],"| ete",o[1])
del U
for p in ("EURUSD","AUDUSD","NZDUSD"):
    c=longue(p); r=c.pct_change(fill_method=None).abs(); n=r.index.tz_convert(NY); k=(n.dayofweek==4)&(n.day<=7)&(n.hour>=6)&(n.hour<=11); r=r[k]; n=n[k]; print(p,"pic NFP (attendu 08:30)")
    for y in range(n.year.min(),2027):
        o=[]
        for s in (4,5):
            h=(n.year==y)&(np.array([int(-x.total_seconds()//3600)==s for x in [z.utcoffset() for z in n]])); m=pd.Series(r.to_numpy()[h],n[h].strftime("%H:%M")).groupby(level=0).mean(); o.append(m.idxmax() if len(m) else "-")
        print("  ",y,"ete",o[0],"hiver",o[1],end=";")
    print()
