import sys; sys.path.insert(0, "/tmp/nuit/agents/options")
import io as _io, contextlib
with contextlib.redirect_stdout(_io.StringIO()):
    from vague2 import *
Ro = ROBOT.drop(columns=["robot", "cash"])
def ligne(nom, g):
    g = g.reindex(I).fillna(0); q = [mesures((Z + g)[a:b]) for a, b in PERIODES]; d = [100 * (x[0] - r[0]) for x, r in zip(q, REF)]
    s = [sharpe(g[a:b]) for a, b in PERIODES]
    print(f"{nom:52s} {d[0]:+.1f} ({d[1]:+.1f} {d[2]:+.1f}) perte {100*q[0][2]:.1f} | S robot {q[0][1]:.2f} (ref {REF[0][1]:.2f}) | S seule {s[0]:+.2f} [{s[1]:+.2f} {s[2]:+.2f}]", flush=True)
def fiche(nom, g):
    g = g.reindex(I).fillna(0); print("\n###", nom); ligne("base", g)
    print("  par an (pts):", {y: round(100 * v, 1) for y, v in g["2006":].groupby(g["2006":].index.year).sum().items()})
    b = g["2011":].copy(); top = b.nlargest(5); b[top.index] = 0; ligne("  sans les 5 meilleurs jours", b); print("  5 meilleurs jours:", {str(k.date()): round(100 * v, 2) for k, v in top.items()})
    w = g["2011":].nsmallest(3); print("  pires jours:", {str(k.date()): round(100 * v, 2) for k, v in w.items()})
    print("  corrélations:", {c: round(g["2011":].corr(Ro[c]["2011":]), 2) for c in Ro})
    z = (Z + g)["2011":]; e = (1 + z).cumprod(); dd = e / e.cummax() - 1; print("  creux robot+idée:", dd.idxmin().date(), "| creux robot seul:", (lambda e: (e / e.cummax() - 1).idxmin().date())((1 + Z["2011":]).cumprod()))
pr = prev - F
# ---- 35
k35 = lambda m: m * ROBOT.krach - (m.diff().abs() * 5e-4 * (ROBOT.krach != 0))
fiche("35 krach si contrat VIX bon marché", k35(m35))
ligne("(a) un jour de retard en plus", k35(m35.shift(1).fillna(0)))
for s in (-.05, -.025, .025, .05): ligne(f"(b) seuil prime/contrat {s:+.1%}", k35(pm(pr / F > s, pr)))      # pr = -prime
act = ROBOT.krach["2011":] != 0; print("jours krach actifs", act.sum(), "dont prime<0", (act & (m35["2011":] > 0)).sum()); k = ROBOT.krach["2011":]
print("krach : somme pts avec prime<0", 100 * k[m35["2011":] > 0].sum(), " prime>0", 100 * k[m35["2011":] < 0].sum())
# ---- 17
g17 = poche_vx(yc, s17, chg, F, 1, cout_pt=cpt); fiche("17 Cheng", g17)
ligne("(a) un jour de retard en plus", poche_vx(yc, s17.shift(1).fillna(0), chg, F, 1, cout_pt=cpt))
for mini in (5, 7, 13, 16):
    j_ = contrat(mini); F_, n_, d_, c_ = serie(j_); k_ = couverture(d_, n_); y_ = (d_ - k_.shift(1) * X.SPY) / F_.shift(1)
    p_ = pd.Series(hh[np.arange(len(I)), n_.clip(0, 60).fillna(0).astype(int).to_numpy()], I); ligne(f"(b) contrat à {mini} séances au moins", poche_vx(y_, np.sign(p_ - F_).fillna(0), c_, F_, 1, cout_pt=.0275 + k_.abs() * .3e-4))
ligne("vendeur seulement", poche_vx(yc, s17.clip(upper=0), chg, F, 1, cout_pt=cpt)); ligne("acheteur seulement", poche_vx(yc, s17.clip(lower=0), chg, F, 1, cout_pt=cpt))
ligne("temoin : toujours vendeur", poche_vx(yc, pd.Series(-1., I), chg, F, 1, cout_pt=cpt))
ligne("sans couverture, comparaison", poche_vx(dF / F.shift(1), s17, chg, F, 1))
# ---- 04
fiche("04 zone selon GEX", mult * ROBOT.zone)
b0 = bas - .5
ligne("(a) un jour de retard en plus", b0.shift(3).fillna(0) * ROBOT.zone); ligne("(a') GEX de la veille au soir (sans marge)", b0.shift(1).fillna(0) * ROBOT.zone)
for n_ in (63, 126, 504): mm = med(S.GEX, n_); ligne(f"(b) médiane {n_} j", ((S.GEX < mm).astype(float) - .5).where(mm.notna()).shift(2).fillna(0) * ROBOT.zone)
for q in (.3, .4, .6, .7): r_ = rang(S.GEX); ligne(f"(b) rang < {q}", ((r_ < q).astype(float) - .5).where(r_.notna()).shift(2).fillna(0) * ROBOT.zone)
g4, g27 = (mult * ROBOT.zone)["2011-05":], (m27 * ROBOT.zone)["2011-05":]
import statsmodels.api as sm
for a, b, na in ((g4, g27, "04 sur 27"), (g27, g4, "27 sur 04")):
    r = sm.OLS(a, sm.add_constant(b)).fit(); print(f"  {na}: alpha {r.params.iloc[0]*25200:+.2f} pt/an t={r.tvalues.iloc[0]:+.2f}, pente {r.params.iloc[1]:.2f}, R2 {r.rsquared:.2f}")
zz = ROBOT.zone["2011-05":]; on = zz != 0
for nom_, c_ in (("GEX bas", mult["2011-05":] > 0), ("GEX haut", mult["2011-05":] < 0)):
    for a, b in (("2011", "2018"), ("2019", "2026")): x_ = zz[c_][a:b]; print(f"  zone, {nom_} {a}-{b}: {x_.mean()*25200:+.1f} pt/an, agitation {x_.std()*25200**.5*10**.5/10**.5*.1:.1f}, Sharpe {x_.mean()/x_.std()*252**.5:+.2f}, jours actifs {(x_!=0).mean():.0%}")
