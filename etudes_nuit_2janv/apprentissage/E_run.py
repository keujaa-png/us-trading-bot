from E_lib import *
CH = pd.read_pickle(D + "chaines.pkl")
def gain_E(P, maxi=3.):
    P = P.reindex(I); x = CH.reindex(I); return lambda f: panier([poche(x[a], P[a].fillna(0), f, maxi=maxi, cout=2e-4, pret=.003) for a in x])
def sans_beta(g):
    """retire le bêta au S&P et au 10 ans, estimé sur les 504 séances passées"""
    Z2 = pd.concat([XI.SPY, XI.IEF], axis=1).fillna(0); out = g.copy(); b = pd.DataFrame(0., g.index, [0, 1]); A = Z2.to_numpy(); y = g.to_numpy()
    for t in range(504, len(g), 21):
        q = np.linalg.lstsq(np.c_[np.ones(504), A[t - 504:t]], y[t - 504:t], rcond=None)[0][1:]; b.iloc[t:t + 21] = q
    return g - (b.shift(1).fillna(0).to_numpy() * A).sum(1) - b.diff().abs().sum(axis=1) * 1e-4
if __name__ == "__main__":
    P = dmn(CH, 5, (1990, 2026)); P.to_pickle(D + "E_pos.pkl")
    idee = gain_E(P); juger("ML réseau DMN sur tendance, 25 ETF", idee)
    juger("ML réseau DMN, bêta actions et obligations retiré", lambda f: sans_beta(idee(f)))
    print("position moyenne", P["2011":].mean().round(2).to_dict())
    w = P["2011":]; print("changement quotidien moyen", w.diff().abs().mean().mean() / w.abs().mean().mean())
