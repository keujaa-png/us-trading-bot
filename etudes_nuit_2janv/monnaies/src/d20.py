from vague1 import *
L=["D01","D03","D04","D05","D06","D09","D11","D12","D13","D14","D15","D16","D17","D18"]
RES=pickle.load(open(S,"rb")); f=lambda k: sum(RES[r]["f%d"%k] for r in L)/len(L)**.5
print("=== D20 panier de tous les jours d'impot"); juger("monnaies D20 tous les jours d'impot",f)
# mesure groupée : chaque trade en unités d'écart-type de sa fenêtre
Z,O=[],[]
for r in L:
    x=RES[r]; v=pd.Series(x["mv"],x["J"]).rolling(63,min_periods=40).std().shift(1).to_numpy(); z=x["y"]/v; an=x["J"].year.to_numpy(); k=np.isfinite(z)&(abs(z)<10)
    Z.append(pd.DataFrame(dict(z=z[k],g=x["g"][k],an=an[k],d=x["J"][k],r=r)))
Z=pd.concat(Z)
for i,j in PER+((2011,2026),):
    q=Z[(Z.an>=i)&(Z.an<=j)]; a1,b1=q[q.g].groupby("d").z.mean(),q[~q.g].groupby("d").z.mean(); print(f"  {i}-{j} actifs {a1.mean():+.3f} é-t par jour (t {a1.mean()/a1.std()*len(a1)**.5:+.1f}, n {len(a1)}) ; autres {b1.mean():+.3f} (t {b1.mean()/b1.std()*len(b1)**.5:+.1f}) ; écart {a1.mean()-b1.mean():+.3f} (t {(a1.mean()-b1.mean())/(a1.var()/len(a1)+b1.var()/len(b1))**.5:+.1f})")
