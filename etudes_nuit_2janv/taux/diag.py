"""Diagnostic des règles déjà jugées (aucune nouvelle règle) : par année, retard d'un jour, perte max, contrôle des signaux."""
from vague2 import *
tous = {**IDEES, **J}
pd.set_option("display.width", 250)
G = pd.DataFrame({n[:3].strip(): g(1).reindex(I).fillna(0) for n, g in tous.items()})
S16 = G["2011":].apply(sharpe).sort_values(); print("Sharpe 2011-26 :", S16.round(2).to_dict())
print("moyenne", S16.mean().round(2), "écart-type", S16.std().round(2), "| avant frais :", pd.Series({n[:3].strip(): sharpe((2 * g(1) - g(2)).reindex(I).fillna(0)["2011":]) for n, g in tous.items()}).describe()[["mean", "std", "min", "max"]].round(2).to_dict())
A_ = G[["T07", "T08", "T18", "W3", "W6", "T01"]]; print((100 * A_.groupby(I.year).sum()).round(1).to_string())
g = G["T07"]; e = (1 + (Z + g)["2011":]).cumprod(); dd = e / e.cummax() - 1; b = dd.idxmin(); print("T07 creux", b.date(), "depuis", e[:b].idxmax().date(), "robot seul sur la période", (1 + Z[e[:b].idxmax():b]).prod() - 1, "poche", g[e[:b].idxmax():b].sum())
h = g["2011":]; print("T07 sans les 5 meilleurs jours", sharpe(h.drop(h.nlargest(5).index)), "Sharpe", sharpe(h))
s7 = np.sign(sur(nl.diff(13), 2)); print("T07 un jour de retard", sharpe(AC(s7.shift(1).fillna(0))(1)["2011":]), "part du temps acheteur", (s7["2011":] > 0).mean().round(2), (s7["2019":] > 0).mean().round(2), "corr SPY", G["T07"]["2011":].corr(X.SPY["2011":]).round(2))
print("T07 signal moyen par an", s7.groupby(I.year).mean().round(2)["2008":].to_dict() if False else s7.groupby(I.year).mean().round(2).to_dict())
print("SPY toujours acheté, même poche : Sharpe", sharpe(AC(S(np.ones(len(I))))(1)["2011":"2018"]).round(2), sharpe(AC(S(np.ones(len(I))))(1)["2019":]).round(2))
t = t10.shift(2) > .05; print("T10 jours actifs par an", t.groupby(I.year).sum().to_dict())
print("T04 z moyen", b1(sur(z(charge, 156, 104), 7)).groupby(I.year).mean().round(2).to_dict())
print("T18 prévision 10 ans", pc.groupby(pc.index.year).mean().round(3).loc[2003:].to_dict())
print("adjudications par an (L)", L.groupby(L.auction_date.dt.year).size().to_dict())
