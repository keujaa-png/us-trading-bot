"""Modèles de A (fonctions), seulement sur 1975-2010 (hors échantillon, pas à pas)."""
from lib import *
from sklearn.linear_model import ElasticNet
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
FIN_V = "2010-12-31"
def score(S, h):
    g = pd.DataFrame({a: poche_l(X[a][:FIN_V], lisse(S[a], h)[:FIN_V]) for a in S})["1975":]
    return sh(g.mean(axis=1)), {a: round(sh(g[a]), 2) for a in g}
Y = {(a, h): cible(X[a], h) for a in ACT for h in (1, 5, 21)}
def empile(F, Y, h, conf, debut, fin, pas=5, mini=1000, decal=0, perm=None):
    """arbres empilés sur tous les actifs (colonne = numéro de l'actif)"""
    d, n, e = conf; out = {a: pd.Series(np.nan, F[a].index) for a in F}
    M = {a: (F[a].shift(decal).to_numpy(float) if decal else F[a].to_numpy(float)) for a in F}
    ix = next(iter(F.values())).index
    for an in range(debut, fin + 1):
        t0, t1 = ix.searchsorted(pd.Timestamp(an, 1, 1)), ix.searchsorted(pd.Timestamp(an + 1, 1, 1)); lim = t0 - h - 5
        As, Ys, k = [], [], []
        for j, a in enumerate(F):
            y = Y[a].to_numpy(); tr = np.flatnonzero(np.isfinite(y[:lim]) & (np.isfinite(M[a][:lim]).mean(1) > .3))[::pas]
            if len(tr) * pas < mini: continue
            As.append(np.c_[M[a][tr], np.full(len(tr), j)]); Ys.append(y[tr] - y[tr].mean()); k.append((j, a))
        if not As: continue
        vide = ~np.isfinite(np.vstack(As)).any(0)
        for B in As: B[:, vide] = 0.
        m = HGB(max_depth=d, max_iter=n, learning_rate=e, min_samples_leaf=200, early_stopping=False, random_state=0).fit(np.vstack(As), np.concatenate(Ys))
        for (j, a), B in zip(k, As):
            p0 = m.predict(B); p = m.predict(np.c_[M[a][t0:t1], np.full(t1 - t0, j)])
            out[a].iloc[t0:t1] = np.clip((p - p0.mean()) / max(p0.std(), 1e-9), -2, 2)
    return out
