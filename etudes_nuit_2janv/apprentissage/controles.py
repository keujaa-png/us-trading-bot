"""Contrôles hors journal : (1) un jour de retard de plus ; (2) dates mélangées ; (3) signal injecté (le circuit sait-il apprendre ?)."""
import A_run as A, B_run as B, C_run as C, E_run as E, sys
from lib import *
def ev(nom, idee):
    g = idee(1).reindex(I).fillna(0); q = [mesures((Z + g)[a:b]) for a, b in PERIODES]; d = [100 * (x[0] - r[0]) for x, r in zip(q, REF)]
    print(f"{nom:60s} {d[0]:+.1f} ({d[1]:+.1f} {d[2]:+.1f}) perte {100 * q[0][2]:.1f} S [{sh(g['2011':'2018']):+.2f} {sh(g['2019':]):+.2f}] avant {sh(g[:'2010']):+.2f}", flush=True); return sh(g["2011":])
q = sys.argv[1] if len(sys.argv) > 1 else ""
if q == "retard":
    S = A.signaux(1)
    for n, nom in A.NOMS.items(): ev("+1 j " + nom, A.gain_A(S[n], list(S[n])))
    for n, i in B.idees(1).items(): ev("+1 j " + n, i)
    for n, i in C.idees(1).items(): ev("+1 j " + n, i)
    ev("+1 j DMN", E.gain_E(pd.read_pickle(D + "E_pos.pkl").shift(1)))
if q == "melange":
    def mel(F, k): r = np.random.default_rng(k); return pd.DataFrame(F.to_numpy()[r.permutation(len(F))], F.index, F.columns)
    Y = {a: cible(X[a], 21) for a in ACT}; T = {}
    for k in range(8):
        FP = {a: mel(FA[a], k) for a in ACT}
        T.setdefault("ridge21", []).append(ev(f"mélange {k} ridge21", A.gain_A(pd.DataFrame({a: lisse(marche(FP[a], Y[a], 21, lambda: Ridge(1), 1985), 21) for a in ACT}))))
        if k < 4:
            e = A.empile(FP, Y, 21, A.CONF, 1985, 2026); T.setdefault("arbres21", []).append(ev(f"mélange {k} arbres21", A.gain_A(pd.DataFrame({a: lisse(e[a], 21) for a in ACT}))))
            for n, i in B.idees(0, k + 1, [10, 11, 12, 15]).items(): T.setdefault(n, []).append(ev(f"mélange {k} " + n, i))
        T.setdefault("méta ridge", []).append(ev(f"mélange {k} méta ridge", C.ajuste(C.meta_ridge(perm=k), C.RS, 2e-4)))
    print({k: (round(np.mean(v), 2), round(np.std(v), 2), len(v)) for k, v in T.items()})
if q == "injecte":
    Y = {a: cible(X[a], 21) for a in ACT}; r = np.random.default_rng(0)
    for b in (3, 10, 30):
        FP = {a: FA[a].assign(oracle=Y[a] + b * r.standard_normal(len(CAL))) for a in ACT}
        ev(f"oracle bruité x{b} ridge21 (info réelle injectée)", A.gain_A(pd.DataFrame({a: lisse(marche(FP[a], Y[a], 21, lambda: Ridge(1), 1985), 21) for a in ACT})))
