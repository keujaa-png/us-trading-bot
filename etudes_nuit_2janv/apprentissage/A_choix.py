"""Choix avant 2011"""
from A_modeles import *
for lam in (.01, .1, 1, 10):
    t = []
    for h in (21, 5, 1):
        S = {a: marche(FA[a][:FIN_V], Y[a, h][:FIN_V], h, lambda: Ridge(lam), 1972, 2010) for a in ACT}
        r = score(S, h); t.append(r[0]); print("ridge", lam, h, round(r[0], 2), r[1], flush=True)
    print("   ==> ridge", lam, "moyenne %.3f" % np.mean(t))
for al in (.003, .01, .03):
    S = {a: marche(FA[a][:FIN_V], Y[a, 21][:FIN_V], 21, lambda: ElasticNet(alpha=al, l1_ratio=.5), 1972, 2010, pas=3) for a in ACT}
    print("enet", al, score(S, 21), flush=True)

for conf in ((1, 300, .03), (2, 150, .03), (3, 100, .03)):
    S = empile({a: FA[a][:FIN_V] for a in ACT}, {a: Y[a, 21][:FIN_V] for a in ACT}, 21, conf, 1972, 2010)
    print("arbres", conf, score(S, 21), flush=True)
