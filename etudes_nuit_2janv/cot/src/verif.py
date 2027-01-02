from vague2 import *
# 1. Les dates sont-elles bien alignées ? Variation des spéculateurs et prix de la MÊME semaine doivent aller ensemble (fait connu).
q = etf(Q, TOUT)["2011":]; d = dP[TOUT]["2011":]
print("même semaine  :", q.corrwith(d).round(2).to_dict())
print("semaine avant :", round(q.corrwith(d.shift(1)).mean(), 2), "| semaine après (mardi-mardi, non négociable) :", round(q.corrwith(d.shift(-1)).mean(), 3))
# 2. Tendance sans filtre, pour savoir ce que les positions apportent
def res(n, g, k=1):
    g = g.reindex(I).fillna(0) * k; q_ = [mesures((Z + g)[a:b]) for a, b in PERIODES]
    dd = (1 + (Z + g)["2011":]).cumprod(); dd = dd / dd.cummax() - 1
    print(f"{n:46s} ajout {[round(100*(x[0]-r[0]),1) for x, r in zip(q_, REF)]} perte {q_[0][2]:.1%} le {dd.idxmin().date()} | S {[round(sharpe(g[a:b]),2) for a,b in PERIODES]} avant {sharpe(g[:'2010'][g[:'2010'].ne(0).cumsum()>0]):.2f} perte seule {mesures(g['2011':]+CASH['2011':])[2]:.1%}")
e = (1 + Z["2011":]).cumprod(); print("pire recul du robot le", (e / e.cummax() - 1).idxmin().date())
res("X2 (rappel)", R["X2 Tendance 12 mois coupée si spéculateurs entassés"](1))
res("tendance 12 mois sans filtre", chacun(TR.where(p3.notna(), 0), TOUT, 1))
res("X6 (rappel)", R["X6 Tendance 12 mois confirmée par l'intérêt ouvert"](1))
a5 = R["A5 Pression spéculative entre indices, 1 contre 1"]
res("A5 (rappel)", a5(1)); res("A5 demi-taille", a5(1), .5); res("X2 demi-taille", R["X2 Tendance 12 mois coupée si spéculateurs entassés"](1), .5)
for n in (26, 104):
    res(f"A5 fenêtre {n}", classe(jour(etf(((NCl-NCs)/(NCl+NCs)).rolling(n, min_periods=n*3//4).mean(), I4)), I4, 1, 1, FM))
res("A5 avec fonds à levier", classe(jour(etf(M52((fin["lev_money_positions_long"]-fin["lev_money_positions_short"])/(fin["lev_money_positions_long"]+fin["lev_money_positions_short"])), I4)), I4, 1, 1, FM))
s = jour(etf(SPEC, I4)); res("A5 un jour de retard", classe(s.shift(1), I4, 1, 1, FM))
g = a5(1)["2011":]; print("A5 par an", (100*g.groupby(g.index.year).sum()).round(1).to_dict()); print("sans 5 meilleurs jours", round(sharpe(g.drop(g.nlargest(5).index)),2))
rk = s["2011":].where(FIN).dropna(); print("A5 achat", rk.idxmax(axis=1).value_counts().to_dict(), "vente", rk.idxmin(axis=1).value_counts().to_dict())
m = pd.DataFrame(0., index=I, columns=I4); m["IWM"], m["DIA"] = -1, 1
fx = classe(pd.DataFrame({"SPY":0.,"QQQ":.0,"IWM":-1.,"DIA":1.}, index=I), I4, 1, 1, FM); res("témoin fixe DIA contre IWM", fx)
fx = classe(pd.DataFrame({"SPY":0.,"QQQ":1,"IWM":-1.,"DIA":0.}, index=I), I4, 1, 1, FM); res("témoin fixe QQQ contre IWM", fx)
g2 = R["X2 Tendance 12 mois coupée si spéculateurs entassés"](1)["2011":]; print("X2 par an", (100*g2.groupby(g2.index.year).sum()).round(1).to_dict())
print("corr A5", {c: round(g.corr(ROBOT[c]["2011":]),2) for c in ROBOT if c!="cash"}); print("corr X2", {c: round(g2.corr(ROBOT[c]["2011":]),2) for c in ROBOT if c!="cash"})
