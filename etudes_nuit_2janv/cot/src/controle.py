from commun import *
# aucun gain calculé ici : seulement les positions
for n,x in dict(NC=NC,CM=CM,NR=NR,DL=DL,AM=AM,LF=LF,MM=MM).items():
    print(n, x.index[0].date(), x.index[-1].date(), len(x)); print(x["2011":].describe().T[["count","mean","min","max"]].round(2).T.to_string())
print(OI.loc["2017-05":"2018-09",["RTY","SP","NQ"]].iloc[::6].round(0).to_string())
j=OI.pct_change(); print(j["2010":].abs().max().round(2).sort_values().tail(12)); print(j["2010":].abs().idxmax()[j["2010":].abs().max()>.6])
k=connus(NC.index); z=pd.DataFrame({"releve":NC.index,"utilisable":[I[i] if i<len(I) else None for i in k]}); z["j"]=(pd.to_datetime(z.utilisable)-z.releve).dt.days
print(z["2010" <= z.releve.astype(str)].j.value_counts()); print(z.tail(8)); print(z[(z.releve>"2013-09-20")&(z.releve<"2013-11-20")])
d=pd.Series(NC.index).diff().dt.days; print(d[NC.index>"1999"].value_counts())
