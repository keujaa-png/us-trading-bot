"""Idées 1 à 9. `python3 A_run.py` inscrit au journal (une seule fois) ; signaux gardés dans A_sig.pkl pour les contrôles."""
from A_modeles import *
LAM, ALP, CONF = 1, .03, (3, 100, .03)
class RSZ:
    def fit(s, A, y): s.b0 = y.mean(); s.b = (A - A.mean(0)).T @ (y - s.b0) / len(y) / A.shape[1]; return s
    def predict(s, A): return A @ s.b + s.b0
FM = pd.Series(CAL.to_period("M"), CAL); FML = FM.ne(FM.shift(-1))

def norm_m(p, mini=60):
    """signal mensuel : écart à la moyenne passée / écart-type passé"""
    return ((p - p.expanding(mini).mean()) / p.expanding(mini).std()).clip(-2, 2)

def kmz(decal=0, P=6000, T=12, z=1000., gam=2., tirages=20, perm=None):
    c = COM.copy(); c["tb"] = TB3.shift(1); c["d10"] = sur(fred_brut("DGS10"), 2); c["dp"] = dy; c["svar"] = R.SPY.rolling(21).var()
    V = c[["ep", "dp", "infl", "dinfl", "chom", "pente", "tb", "d10", "bo21", "credit", "dcredit", "svar", "sp21", "dtb", "petr63"]].shift(decal)[FML]["1963":]
    V = (V / V.expanding(36).std()).clip(-10, 10).fillna(0)
    x = X.SPY.groupby(FM.to_numpy()).sum(); x.index = FML[FML].index; v = x.rolling(12).std()
    y = (x.shift(-1) / v).reindex(V.index)                       # gain du mois suivant / agitation des 12 derniers mois
    A, Y = V.to_numpy(), y.to_numpy(); out = np.zeros(len(V)); rng = np.random.default_rng(0)
    for _ in range(tirages):
        W = rng.standard_normal((A.shape[1], P // 2)) * gam
        S = np.c_[np.sin(A @ W), np.cos(A @ W)]
        for t in range(T + 36, len(V)):
            a = S[t - T:t]; out[t] += S[t] @ a.T @ np.linalg.solve(a @ a.T + z * T * np.eye(T), Y[t - T:t]) / tirages
    out[:T + 36] = np.nan
    return norm_m(pd.Series(out, V.index)).reindex(CAL).ffill()

def voisins(decal=0, part=.15, exclu=36):
    d10 = sur(fred_brut("DGS10"), 2); tb = TB3.shift(1)
    rv = R.SPY.rolling(21).std() * RAC * 100
    N = dict(sp=np.log(G.reindex(CAL).ffill()), pente=d10 - tb, petr=np.log(mens(fred_brut("WTISPLC"), 50)), cuiv=np.log(mens(fred_brut("PCOPPUSDM"), 50)),
             tb=tb, vol=np.log(VIXL.fillna(rv)), corr=R.SPY.rolling(756, min_periods=500).corr(R.IEF))
    M = pd.DataFrame(N).shift(decal)[FML]["1962":]
    D = M.diff(12); Z_ = (D / D.rolling(120, min_periods=60).std()).clip(-3, 3).to_numpy()
    out = {}
    for a in ACT:
        y = cible(X[a], 21).reindex(CAL)[FML].reindex(M.index).to_numpy(); p = np.full(len(M), np.nan)
        for t in range(120, len(M)):
            if np.isfinite(Z_[t]).sum() < 4: continue
            pas = np.arange(t - exclu); d = np.nanmean((Z_[pas] - Z_[t]) ** 2, axis=1)
            bon = np.isfinite(d) & np.isfinite(y[pas]) & (np.isfinite(Z_[pas]).sum(1) >= 4)
            if bon.sum() < 60: continue
            pas, d = pas[bon], d[bon]; k = pas[d <= np.quantile(d, part)]
            p[t] = y[k].mean() - y[pas].mean()
        p = pd.Series(p, M.index); out[a] = (p / p.expanding(36).std()).clip(-2, 2).reindex(CAL).ffill()
    return out

def signaux(decal=0, quoi=None):
    Y = {(a, h): cible(X[a], h) for a in ACT for h in (1, 5, 21)}; S = {}
    for n, h in (("ridge21", 21), ("ridge5", 5), ("ridge1", 1)):
        S[n] = pd.DataFrame({a: lisse(marche(FA[a], Y[a, h], h, lambda: Ridge(LAM), 1985, decal=decal), h) for a in ACT})
    S["enet21"] = pd.DataFrame({a: lisse(marche(FA[a], Y[a, 21], 21, lambda: ElasticNet(alpha=ALP, l1_ratio=.5), 1985, pas=3, decal=decal), 21) for a in ACT})
    e = empile(FA, {a: Y[a, 21] for a in ACT}, 21, CONF, 1985, 2026, decal=decal)
    S["arbres21"] = pd.DataFrame({a: lisse(e[a], 21) for a in ACT})
    S["rsz"] = pd.DataFrame({"SPY": lisse(marche(FA["SPY"], Y["SPY", 21], 21, RSZ, 1985, decal=decal), 21)})
    S["kmz"] = pd.DataFrame({"SPY": kmz(decal)})
    S["voisins"] = pd.DataFrame(voisins(decal))
    S["moyenne"] = sum(S[n].fillna(0) for n in ("ridge21", "ridge5", "ridge1", "enet21", "arbres21", "voisins")) / 6
    return S
NOMS = {"ridge21": "ML ridge 21 j, 5 actifs", "ridge5": "ML ridge 5 j, 5 actifs", "ridge1": "ML ridge 1 j, 5 actifs", "enet21": "ML elastic net 21 j, 5 actifs",
        "arbres21": "ML arbres boostés 21 j, 5 actifs", "rsz": "ML combinaison Rapach-Strauss-Zhou S&P", "kmz": "ML complexité Kelly-Malamud-Zhou S&P",
        "voisins": "ML mois voisins (régimes) 5 actifs", "moyenne": "ML moyenne de 6 modèles, 5 actifs"}
if __name__ == "__main__":
    S = signaux(); pickle.dump(S, open(D + "A_sig.pkl", "wb"))
    for n, nom in NOMS.items():
        juger(nom, gain_A(S[n], list(S[n])))
