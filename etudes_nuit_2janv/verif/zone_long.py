# Contrôle indépendant : le VRAI code de décision du robot (zone_strategy.py), rejoué sur des minutes Nasdaq 2010-2026 d'une autre source
import sys; sys.path.insert(0,'/tmp/nuit/kit'); sys.path.insert(0,'/tmp/ibkr'); from juge import *; import zone_strategy as zs
d=pd.read_pickle('/tmp/nuit/agents/seance/hist/NQ_long.pkl'); d=d[~d.index.duplicated()].sort_index(); d.index=d.index.tz_convert('America/New_York')
d['minute']=d.index.hour*60+d.index.minute-570; d['jour']=d.index.date; d=d[(d.minute>=0)&(d.minute<390)&(d.index.dayofweek<5)]
v=d[d.v>0].groupby('minute').v.mean(); courbe=(v/v.sum()).reindex(range(390)).interpolate().bfill()
d['volume']=np.where(d.v>0,d.v,d.minute.map(courbe)*1e5); S=[];Zn={};So={};veille=None;att=None
def simule(retard=0,f=1,cout=.5e-4):
    passees=[];veille=None;out={};soir={};pend=None
    for j,g in d.groupby('jour'):
        g=g.set_index('minute'); s=zs.seance(g)
        if pend is not None and 0 in g.index: soir[j]=(g.open.loc[0]/pend-1)-2*cout*f; pend=None
        elif pend is not None and s is None: pend=None
        if s and len(passees)>=zs.MEMOIRE and veille and 0 in g.index:
            c=np.array([x['cloture'] for x in passees[-15:]]); a=np.std(c[1:]/c[:-1]-1,ddof=1); e=min(2.,.025/a); pos=0;r=0.;pr=None
            o=g.open.reindex(range(390)).bfill().ffill(); cl=g.close.reindex(range(390)).ffill().bfill()
            tp=((g.high+g.low+g.close)/3*g.volume).reindex(range(390)).fillna(0).cumsum(); vo=g.volume.reindex(range(390)).fillna(0).cumsum()
            for m in zs.CONTROLES:
                h,b=zs.bornes(passees,float(g.open.loc[0]),veille,m); n=zs.decider(pos,float(cl[m-1]),h,b,float(tp[m-1]/vo[m-1]))
                if n!=pos:
                    p=float(o[m+retard]); 
                    if pos: r+=pos*(p/pr-1)-cout*f
                    if n: pr=p; r-=cout*f
                    pos=n
            if pos: r+=pos*(float(o[388])/pr-1)-cout*f
            out[j]=e*r
        if s:
            lo,hi=g.low.min(),g.high.max(); fin=float(g.close.reindex(range(390)).ffill()[388])
            if hi>lo and (fin-lo)/(hi-lo)<=.2: pend=fin
            passees.append(s); passees=passees[-16:]; veille=s['cloture']
    q=lambda o: pd.Series(o,dtype=float).pipe(lambda s:s.set_axis(pd.to_datetime(s.index)))
    return q(out),q(soir)
z,so=simule(); z1,_=simule(1); z2,_=simule(0,2)
def l(n,g,p=None):
    o=[]
    for a,b in(('2011','2018'),('2019','2022'),('2023','2026'),('2011','2026')):
        x=g[a:b].reindex(I[(I>=pd.Timestamp(a))&(I<=pd.Timestamp(b+'-12-23'))]).fillna(0); o.append('%+.1f pts/an S %.2f'%(100*x.mean()*252,sharpe(x)))
    print(f'{n:44s}',' | '.join(o),'' if p is None else '| corrélation avec la simulation du robot %.2f'%g.reindex(I).fillna(0)['2011':].corr(p['2011':]))
l('ZONE, simulation du robot',ROBOT.zone.fillna(0)); l('ZONE, source indépendante + code réel',z,ROBOT.zone.fillna(0)); l('  ordre exécuté une minute plus tard',z1); l('  frais doublés',z2); l('SOIR, simulation du robot',ROBOT.soir.fillna(0)); l('SOIR, source indépendante',so,ROBOT.soir.fillna(0))
t=pd.DataFrame({'robot':ROBOT.zone.fillna(0),'indep':z.reindex(I).fillna(0),'soir':ROBOT.soir.fillna(0),'soir_ind':so.reindex(I).fillna(0)})['2011':]; print((100*t.groupby(t.index.year).sum()).round(1).T.to_string()); print('séances',len(z))
z.to_pickle('/tmp/nuit/verif/zone_ind.pkl'); so.to_pickle('/tmp/nuit/verif/soir_ind.pkl')
