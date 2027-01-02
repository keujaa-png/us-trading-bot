from vague2 import *
T = {**R, **W}; rng = np.random.default_rng(1)
if "RS" in os.environ:
    for n in T:
        if n.startswith(("M2", "X1")):
            g = T[n](1); print("RS", os.environ["RS"], n, [round(sharpe(g[a:b]), 2) for a, b in PERIODES])
    raise SystemExit
x2 = R["X2 Tendance 12 mois coupée si spéculateurs entassés"]; tr = lambda f: chacun(TR.where(p3.notna(), 0), TOUT, f)
for n, h in (("X2", x2), ("tendance nue", tr)):
    for f in (1, 2):
        g = .5 * h(f); q_ = [mesures((Z + g)[a:b]) for a, b in PERIODES]; print("demi-taille", n, "frais x", f, [round(100*(x[0]-r[0]), 1) for x, r in zip(q_, REF)], f"{q_[0][2]:.2%}", "référence", f"{REF[0][2]:.2%}")
# hasard : mêmes stratégies, sens tiré à pile ou face par trimestre, mêmes critères que le juge (sauf frais doublés)
q3 = pd.Series(I.to_period("Q"), I); tr_ = q3.unique(); passe = []
for n, h in T.items():
    g = h(1).reindex(I).fillna(0); k = 0
    for _ in range(100):
        s = pd.Series(rng.choice([-1., 1.], len(tr_)), tr_); y = g * q3.map(s).to_numpy()
        S = [sharpe(y[a:b]) for a, b in PERIODES[1:]]
        if min(S) <= .2: continue
        q_ = [mesures((Z + y)[a:b]) for a, b in PERIODES]; d = [100*(x[0]-r[0]) for x, r in zip(q_, REF)]
        k += d[0] >= 1 and min(d[1:]) > 0 and 100*(q_[0][2]-REF[0][2]) >= -.5
    passe.append(k / 100)
print("fausses gagnantes attendues sur 35 :", round(sum(passe), 2), "| par règle", round(np.mean(passe), 3))
