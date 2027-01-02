from B_lib import *
r = french()[:"2006-12-31"]; dt = fin_mois(r.index); F = caract(r)
print(r.shape, r.index[0], list(F))
mod_m = lambda g: g.mean() / g.std() * 12 ** .5
res = {}
for gl in (None, 20):
    for lam in (.001, .01, .1, 1):
        M = entrainer(F, r, dt, lambda: Ridge(lam), 1946, 2006, glissant=gl); g = ls(noter(F, M), r, dt, 10)["1946":]
        res[gl, lam] = mod_m(g); print("ridge", gl, lam, "S %.3f" % mod_m(g), "46-75 %.2f 76-06 %.2f" % (mod_m(g[:"1975"]), mod_m(g["1976":])), flush=True)
b = max(res, key=res.get); print("CHOIX ridge", b)
for c in ((2, 100, .05), (3, 100, .05), (4, 200, .03)):
    M = entrainer(F, r, dt, lambda: HGB(max_depth=c[0], max_iter=c[1], learning_rate=c[2], min_samples_leaf=200, early_stopping=False, random_state=0), 1946, 2006, glissant=b[0])
    g = ls(noter(F, M), r, dt, 10)["1946":]; print("arbres", c, "S %.3f" % mod_m(g), "46-75 %.2f 76-06 %.2f" % (mod_m(g[:"1975"]), mod_m(g["1976":])), flush=True)
for n in ("m12", "r21", "saison", "haut"): g = ls(F[n], r, dt, 10)["1946":]; print("   simple", n, "S %.2f" % mod_m(g))
