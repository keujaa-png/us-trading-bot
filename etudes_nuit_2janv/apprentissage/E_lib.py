"""Réseau sur tendance à volatilité cible (Lim-Zohren-Roberts), numpy."""
from lib import *
def car_dmn(x):
    """x : gains quotidiens au-dessus du cash (un actif). 8 caractéristiques."""
    v = x.ewm(span=60, min_periods=40).std(); p = x.fillna(0).cumsum()
    f = {f"r{n}": x.rolling(n, min_periods=max(1, int(.8 * n))).sum() / (v * n ** .5) for n in (1, 21, 63, 126, 252)}
    for s, l in ((8, 24), (16, 48), (32, 96)):
        hl = lambda k: np.log(.5) / np.log(1 - 1 / k)
        q = (p.ewm(halflife=hl(s)).mean() - p.ewm(halflife=hl(l)).mean()) / (v * 63 ** .5); f[f"macd{s}"] = q / q.rolling(252, min_periods=120).std()
    return pd.DataFrame(f).clip(-5, 5).where(x.notna())
class Reseau:
    """position = tanh(...) ; perte = − Sharpe des gains ramenés à l'unité de risque ; Adam ; arrêt sur les 10 % les plus récents de l'entraînement"""
    def __init__(s, n, graine, pas=300, lr=.01, l2=1e-4): s.n, s.g, s.pas, s.lr, s.l2 = n, graine, pas, lr, l2
    def av(s, W, A):
        if s.n: H = np.tanh(A @ W[0] + W[1]); return H, np.tanh(H @ W[2] + W[3])
        return None, np.tanh(A @ W[2] + W[3])
    def fit(s, A, y):                                   # A trié par date
        rng = np.random.default_rng(s.g); k = A.shape[1]; c = int(.9 * len(y)); Av, yv, A, y = A[c:], y[c:], A[:c], y[:c]
        W = [rng.normal(0, .3, (k, s.n)), np.zeros(s.n), rng.normal(0, .3, s.n), 0.] if s.n else [None, None, rng.normal(0, .05, k), 0.]
        m = [0 if w is None else np.zeros_like(w) for w in W]; v = [0 if w is None else np.zeros_like(w) for w in W]; best, s.W = -np.inf, W
        for t in range(1, s.pas + 1):
            b = rng.integers(0, len(y), min(8192, len(y))); a, yb = A[b], y[b]; H, p = s.av(W, a); r = p * yb; mu, sd = r.mean(), r.std() + 1e-9
            dL = -(1 / sd - mu * (r - mu) / sd ** 3) / len(r) * yb * (1 - p ** 2)
            if s.n:
                d2 = np.outer(dL, W[2]) * (1 - H ** 2); G = [a.T @ d2 + s.l2 * W[0], d2.sum(0), H.T @ dL + s.l2 * W[2], dL.sum()]
            else: G = [None, None, a.T @ dL + s.l2 * W[2], dL.sum()]
            W = list(W)
            for i, g in enumerate(G):
                if g is None: continue
                m[i] = .9 * m[i] + .1 * g; v[i] = .999 * v[i] + .001 * g ** 2; W[i] = W[i] - s.lr * (m[i] / (1 - .9 ** t)) / (np.sqrt(v[i] / (1 - .999 ** t)) + 1e-8)
            if t % 10 == 0:
                r = s.av(W, Av)[1] * yv; q = r.mean() / (r.std() + 1e-9)
                if q > best: best, s.W = q, W
        return s
    def predict(s, A): return s.av(s.W, A)[1]
def dmn(x, n, annees, graines=5, pas_j=3, h=1, tous=1, decal=0, perm=None, lissage=1):
    """positions tanh pas à pas pour un tableau x (jours × actifs) ; `tous` = années entre deux entraînements"""
    F = {a: car_dmn(x[a]).shift(decal) for a in x}; v = x.ewm(span=60, min_periods=40).std(); y = (x.shift(-1) / v).clip(-6, 6)
    A = np.stack([F[a].to_numpy() for a in x], 1); Y = y.to_numpy(); ix = x.index
    if perm is not None: A = A[np.random.default_rng(perm).permutation(len(A))]
    ok = np.isfinite(A).all(2); okY = ok & np.isfinite(Y); P = np.full(Y.shape, np.nan)
    for an in range(annees[0], annees[1] + 1, tous):
        t0, t1 = ix.searchsorted(pd.Timestamp(an, 1, 1)), ix.searchsorted(pd.Timestamp(an + tous, 1, 1)); jours = np.arange(0, t0 - 6, pas_j); k = okY[jours]
        a, b = A[jours][k], Y[jours][k]                 # ordre par date puis actif
        if len(b) < 2000 or t1 <= t0: continue
        q = np.zeros((t1 - t0, x.shape[1])); B = np.nan_to_num(A[t0:t1])
        for g in range(graines): q += Reseau(n, 1000 * an + g).fit(a, b).predict(B.reshape(-1, B.shape[2])).reshape(q.shape) / graines
        P[t0:t1] = np.where(ok[t0:t1], q, np.nan)
    return pd.DataFrame(P, ix, x.columns)
