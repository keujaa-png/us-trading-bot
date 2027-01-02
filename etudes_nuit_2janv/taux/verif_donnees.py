from base import *
d=adj(); print(d.groupby('ech').size()); print(d[['bid_to_cover_ratio','primary_dealer_accepted','comp_accepted','offering_amt']].describe().round(2))
print((d.auction_date-d.announcemt_date).dt.days.describe())
q=dealers(); print(q.iloc[[0,300,600,612,613,614,1000,-1]]); print(q.isna().sum())
f,t=tga(); print(f.iloc[[0,500,2000,3900,4022,4157,4158,-1]]); print(f.diff().abs().nlargest(5)); w=lit('WTREGEN'); print(pd.concat([f,w],axis=1).dropna().iloc[[10,200,400,700,-1]])
e=dette(); print(e.groupby(e.index.year).sum()/1e3)
r=retenues(); print(r.groupby(r.index.year).sum()/1e3)
g=repo(); print(g.iloc[[0,1000,3000,-1]]); 
y=gsw(); print(y[[1,5,10]].iloc[[0,5000,-2]].round(4)); print(y[10].first_valid_index(), y[10].last_valid_index())
