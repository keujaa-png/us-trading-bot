import sys; sys.path.insert(0, "/tmp/nuit/agents/options")
import io as _io, contextlib
with contextlib.redirect_stdout(_io.StringIO()):
    from controles import *
L = s17.clip(lower=0)
gl = poche_vx(yc, L, chg, F, 1, cout_pt=cpt); fiche("17 décomposition : côté acheteur seul (vu après coup)", gl)
ligne("(a) un jour de retard en plus", poche_vx(yc, L.shift(1).fillna(0), chg, F, 1, cout_pt=cpt))
ligne("(a) deux jours de retard", poche_vx(yc, L.shift(2).fillna(0), chg, F, 1, cout_pt=cpt))
ligne("frais x2", poche_vx(yc, L, chg, F, 2, cout_pt=cpt)); ligne("frais x3", poche_vx(yc, L, chg, F, 3, cout_pt=cpt))
for s in (-.05, -.025, .025, .05): ligne(f"(b) acheté si (prévision-contrat)/contrat > {s:+.1%}", poche_vx(yc, ((pr / F) > s).astype(float).where(pr.notna(), 0), chg, F, 1, cout_pt=cpt))
ligne("temoin : toujours acheteur couvert", poche_vx(yc, pd.Series(1., I), chg, F, 1, cout_pt=cpt))
ligne("même signal, seulement la jambe S&P (sans VIX)", poche(X.SPY, L, 1))
ligne("même signal, seulement la jambe VIX", poche_vx(dF / F.shift(1), L, chg, F, 1))
for a, b in (("2011", "2026"), ("2011", "2018"), ("2019", "2026")):
    i = (L[a:b] > 0); print(a, b, "part du temps acheteur", round(i.mean(), 2), "| changements de sens par an", round(s17[a:b].diff().ne(0).sum() / (len(i) / 252), 1))
w_ = (.05 / (yc.rolling(63, min_periods=40).std() * 252 ** .5)).clip(upper=2)["2011":]; print("taille VIX moyenne (part du capital)", w_.mean().round(3), "jambe S&P", (w_ * (k.abs() / F)["2011":]).mean().round(2))
# hors échantillon de l'article (données jusqu'en 2015)
for n_, g_ in (("17 complet", g17), ("17 acheteur", gl)): print(n_, "2016-2026 :", round(g_["2016":].mean() * 25200, 1), "pt/an, Sharpe", round(sharpe(g_["2016":]), 2), "| t 2011-26", round(sharpe(g_["2011":]) * 15.95 ** .5, 2), "| recul max seul %.1f%%" % (100 * mesures(g_["2011":] + CASH["2011":])[2]))
