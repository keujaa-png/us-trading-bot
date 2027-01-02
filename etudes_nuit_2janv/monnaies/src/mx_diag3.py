from vague1 import *
m=mm("USDMXN"); J,g=jours("D01"); an=J.year.to_numpy(); r=m.r(a(J,"09:00",TZ["MX"]),a(J,"12:00",TZ["MX"])); i=np.flatnonzero(g&(an>=2010)); i=i[i+1<len(J)]; x=-r[i]+r[i+1]; mo=J[i].month.to_numpy()
print("mois impairs (IMSS + Infonavit/retraite en plus) %+.1f (t %+.1f, n %d) ; pairs %+.1f (t %+.1f, n %d)"%(tpb(x[mo%2==1])+tpb(x[mo%2==0])))
print("sans le 17 fév. 2016 (hausse surprise de Banxico) : %+.1f (t %+.2f)"%tpb(x[J[i]!=pd.Timestamp("2016-02-17")])[:2])
rng=np.random.default_rng(7); c=[]
for _ in range(20000):
    k=rng.integers(-9,10,len(i)); k=np.where(abs(k)<2,k+np.sign(k+.5)*3,k).astype(int); p=(i+k).clip(0,len(J)-2); z=-r[p]+r[p+1]; z=z[np.isfinite(z)]; c.append(z.mean()/z.std()*len(z)**.5)
c=np.array(c); print("20000 tirages de jours au hasard : max t %.2f ; proba de faire mieux que %.2f : %.5f"%(c.max(),tpb(x)[1],(c>=tpb(x)[1]).mean()))
gg=pd.Series(x,J[i]).dropna(); print("gain par an en pb (2 opérations x 12) moins 3 pb chacune :",{int(y):int(round(1e4*v.sum()-6*len(v))) for y,v in gg.groupby(gg.index.year)})
