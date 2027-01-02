from A_modeles import *

for conf in ((1, 300, .03), (2, 150, .03), (3, 100, .03)):
    S = empile({a: FA[a][:FIN_V] for a in ACT}, {a: Y[a, 21][:FIN_V] for a in ACT}, 21, conf, 1972, 2010)
    print("arbres", conf, score(S, 21), flush=True)
