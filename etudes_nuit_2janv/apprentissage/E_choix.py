from E_lib import *; from B_lib import french
r = french()[:"2006-12-31"]; c = CASHL.reindex(r.index).fillna(.03 / 252 * 0); x = r.sub(c, axis=0)
for n in (0, 5, 20):
    P = dmn(x, n, (1946, 2006), graines=2, pas_j=10, tous=5); v = x.rolling(63, min_periods=40).std() * RAC
    for nom, Q in (("tel quel", P), ("moins la moyenne entre secteurs et temps", P - P.expanding(252).mean().mean(axis=1).to_numpy()[:, None])):
        w = (Q * (.05 / v)).ewm(span=1).mean(); g = ((w.shift(1) * x).mean(axis=1) - w.diff().abs().mean(axis=1) * 2e-4)["1946":]
        print(n, nom, "S %.2f" % sh(g), "46-75 %.2f 76-06 %.2f" % (sh(g[:"1975"]), sh(g["1976":])), "position moy %.2f" % P.stack().mean(), "echange/j %.3f" % (w.diff().abs().mean(axis=1).mean() / w.abs().mean(axis=1).mean()), flush=True)
