"""Couper la zone de bruit quand le marché est trop calme. Règles et critères écrits AVANT de voir les résultats (30 déc. 2026).
Décision prise la veille au soir, pour la séance suivante. Trois règles, pas une de plus :
 A (règle principale, choisie d'avance) : on ne trade que si le mouvement moyen |clôture/ouverture-1| de QQQ sur 14 séances (mémoire de la zone) >= 0,60 %.
 B : on ne trade que si le VIX de la veille >= 15.
 C : on ne trade que si ce mouvement moyen 14 j dépasse sa médiane sur 1 an (aucun seuil fixe).
Adoptée seulement si : Sharpe de la zone meilleur sur CHACUNE des deux moitiés, ET rendement total des 4 stratégies pas plus bas de plus de 1 point/an sur chacune, ET perte max pas pire.
"""
import base64,zlib,io,sys,pandas as pd,numpy as np,yfinance as yf
def lire(f):
    l=[x for x in open(f,encoding='utf8',errors='ignore').read().split('\n') if 'SERIES H4s' in x][0]
    return pd.read_csv(io.StringIO(zlib.decompressobj(31).decompress(base64.b64decode(l.split('SERIES ')[1].strip())).decode()),index_col=0,parse_dates=True)
a=lire('/tmp/avant.log').zone; b=lire('/tmp/trois.log').zone; z=pd.concat([a[a.index<b.index[0]],b]); z=z[z.index>='2012-01-01']
if len(sys.argv)>1: z=pd.read_pickle(sys.argv[1])
q=yf.download("QQQ",start="2004-06-01",auto_adjust=True,progress=False,multi_level_index=False); v=yf.download("^VIX",start="2004-06-01",progress=False,multi_level_index=False).Close
mv=(q.Close/q.Open-1).abs().rolling(14).mean()
R={"A mouvement 14 j >= 0,60 %":mv>=.006,"B VIX veille >= 15":v.reindex(q.index).ffill()>=15,"C mouvement > mediane 1 an":mv>mv.rolling(252).median()}
R={n:s.shift(1).reindex(z.index).fillna(False).astype(bool) for n,s in R.items()}
def m(x): e=(1+x).cumprod(); return e.iloc[-1]**(252/len(x))-1,x.mean()/x.std()*252**.5,(e/e.cummax().clip(lower=1)-1).min()
f=lambda x:"%+6.1f%% S %.2f perte %5.1f%%"%(m(x)[0]*100,m(x)[1],m(x)[2]*100)
if __name__=="__main__":
    mi=z.index[len(z)//2]; print("de",z.index[0].date(),"a",z.index[-1].date(),"coupure",mi.date())
    P={"tout":z.index==z.index,"moitie 1":z.index<mi,"moitie 2":z.index>=mi,"2012-2016":z.index.year<=2016,"2017-2026":z.index.year>=2017}
    for p,k in P.items():
        if not k.any(): continue
        print("==",p); print("  sans regle                  ",f(z[k]))
        for n,s in R.items():
            y=z.where(s,0)[k]; c=z[k][~s[k]]; print(f"  {n:28s}",f(y),f"| joue {s[k].mean():.0%} | jours coupes : {c.mean()*1e4:+.1f} pb/j, joues : {z[k][s[k]].mean()*1e4:+.1f} pb/j")
