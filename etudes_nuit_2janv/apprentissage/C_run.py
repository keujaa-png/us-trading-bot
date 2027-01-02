"""Idées 16 à 23 : régimes, volatilité, méta-modèles."""
from A_modeles import *
from scipy.signal import lfilter
from scipy.optimize import minimize
CONF, NOMS_S = (3, 100, .03), ["dual_momentum", "zone", "soir", "krach", "deux_ans", "fin_de_mois", "pensions"]
XC = X.SPY.dropna()

# ---------- 16 Markov caché ----------
def avant(x, th, garder=True):
    mu, va, P, p0 = th; c0, c1 = -.5 / va[0], -.5 / va[1]; k0, k1 = va[0] ** -.5, va[1] ** -.5
    L0, L1 = k0 * np.exp(c0 * (x - mu[0]) ** 2) + 1e-300, k1 * np.exp(c1 * (x - mu[1]) ** 2) + 1e-300
    a, b = p0; P00, P01, P10, P11 = P[0][0], P[0][1], P[1][0], P[1][1]; F = np.empty((len(x), 2)); L0, L1 = L0.tolist(), L1.tolist()
    for t in range(len(x)):
        u, v = (a * P00 + b * P10) * L0[t], (a * P01 + b * P11) * L1[t]; s = u + v; a, b = u / s, v / s; F[t, 0], F[t, 1] = a, b
    return F
def em(x, th, it):
    for _ in range(it):
        F = avant(x, th); P = np.array(th[2]); Q = F @ P; S = np.empty_like(F); S[-1] = F[-1]; a, b = F[-1]
        R0, Fl, Ql = P.tolist(), F.tolist(), Q.tolist(); N = np.zeros((2, 2))
        for t in range(len(x) - 2, -1, -1):
            f, q = Fl[t], Ql[t]; r0, r1 = a / q[0], b / q[1]
            n00, n01, n10, n11 = f[0] * R0[0][0] * r0, f[0] * R0[0][1] * r1, f[1] * R0[1][0] * r0, f[1] * R0[1][1] * r1
            N[0, 0] += n00; N[0, 1] += n01; N[1, 0] += n10; N[1, 1] += n11; a, b = n00 + n01, n10 + n11; S[t, 0], S[t, 1] = a, b
        w = S.sum(0); mu = (S * x[:, None]).sum(0) / w; va = (S * (x[:, None] - mu) ** 2).sum(0) / w
        th = (mu.tolist(), va.tolist(), (N / N.sum(1, keepdims=True)).tolist(), S[0].tolist())
    return th
def markov(decal=0):
    x = XC.to_numpy() * 100; ix = XC.index; s = pd.Series(np.nan, ix); th = ([.05, -.05], [.4, 2.5], [[.99, .01], [.02, .98]], [.5, .5])
    for an in range(1985, 2027):
        t0, t1 = ix.searchsorted(pd.Timestamp(an, 1, 1)), ix.searchsorted(pd.Timestamp(an + 1, 1, 1))
        th = em(x[:t0], th, 30 if an == 1985 else 6); k = int(np.argmax(th[1])); F = avant(x[:t1], th) @ np.array(th[2]); s.iloc[t0:t1] = F[t0:t1, k]
    return (s > .5).astype(float).where(s.notna()).shift(decal)
# ---------- 17 modèle à sauts ----------
def dp(E, lam):
    """états en ligne (fin de chemin optimal) et chemin complet"""
    V0 = V1 = 0.; n = len(E); el = np.empty(n, int); b0, b1 = np.empty(n, int), np.empty(n, int); e = E.tolist()
    for t in range(n):
        j0, j1 = V1 + lam < V0, V0 + lam < V1
        V0, V1 = (V1 + lam if j0 else V0) + e[t][0], (V0 + lam if j1 else V1) + e[t][1]; b0[t], b1[t] = (1 if j0 else 0), (0 if j1 else 1); el[t] = int(V1 < V0)
    ch = np.empty(n, int); k = el[-1]
    for t in range(n - 1, -1, -1): ch[t] = k; k = b1[t] if k else b0[t]
    return el, ch
def sauts(decal=0, lam=50., fen=3000):
    x = XC; neg = x.clip(upper=0) ** 2
    dd = lambda h: (neg.ewm(halflife=h).mean()) ** .5
    F = pd.DataFrame({"dd": np.log(dd(10)), "s20": x.ewm(halflife=20).mean() / dd(20), "s60": x.ewm(halflife=60).mean() / dd(60)}).iloc[120:]
    ix, A, rx = F.index, F.to_numpy(), x.reindex(F.index).to_numpy(); s = pd.Series(np.nan, ix)
    for an in range(1985, 2027):
        t0, t1 = ix.searchsorted(pd.Timestamp(an, 1, 1)), ix.searchsorted(pd.Timestamp(an + 1, 1, 1)); d = max(0, t0 - fen)
        m, e = A[d:t0].mean(0), A[d:t0].std(0); B = np.clip((A[d:t1] - m) / e, -5, 5); T = B[:t0 - d]; best = None
        for q in (.1, .3, .5):
            st = (T[:, 0] > np.quantile(T[:, 0], 1 - q)).astype(int)
            for _ in range(15):
                if st.min() == st.max(): break
                C = np.stack([T[st == k].mean(0) for k in (0, 1)]); E = .5 * ((T[:, None] - C) ** 2).sum(2); _, n = dp(E, lam)
                if (n == st).all(): break
                st = n
            if st.min() == st.max(): continue
            J = E[np.arange(len(T)), st].sum() + lam * (np.diff(st) != 0).sum()
            if best is None or J < best[0]: best = (J, C, st)
        if best is None: s.iloc[t0:t1] = 0.; continue
        _, C, st = best; r = rx[d:t0]; mauvais = int(r[st == 1].mean() < r[st == 0].mean())
        el, _ = dp(.5 * ((B[:, None] - C) ** 2).sum(2), lam); s.iloc[t0:t1] = (el[t0 - d:] == mauvais).astype(float)
    return s.reindex(CAL).shift(decal)
def refuge(s):
    s = s.reindex(I).fillna(0)
    return lambda f: panier([poche(-XI.SPY, s, f, pret=.003), poche(XI.IEF, s, f)])
# ---------- 18, 19 volatilité ----------
VA = ["SPY", "QQQ", "EFA", "TLT", "IEF", "GLD"]
B6 = brut(VA, "1993-01-01"); XV = pd.DataFrame({a: B6["Close"][a].reindex(CAL).pct_change(fill_method=None) - CASHL for a in VA})
def har(a, decal=0, lam=.01, h=5):
    hl = (np.log(B6["High"][a] / B6["Low"][a]) ** 2 / (4 * np.log(2))).reindex(CAL); r = XV[a]
    f = {f"p{n}": .5 * np.log(hl.rolling(n, min_periods=max(1, int(.7 * n))).mean() + 1e-7) for n in (1, 5, 21, 63)}
    f["c63"] = np.log(r.rolling(63, min_periods=45).std() + 1e-5); f["r5"] = r.rolling(5).sum() / r.rolling(63, min_periods=45).std(); f["lvix"] = np.log(VIXL)
    F = pd.DataFrame(f).shift(decal); q = (r ** 2)[::-1].rolling(h).mean()[::-1].shift(-1); y = .5 * np.log(q + 1e-8)
    A, Y = F.to_numpy(), y.to_numpy(); ok = np.isfinite(A[:, 1:]).all(1) & np.isfinite(Y); s = pd.Series(np.nan, CAL)
    for an in range(1998, 2027):
        t0, t1 = CAL.searchsorted(pd.Timestamp(an, 1, 1)), CAL.searchsorted(pd.Timestamp(an + 1, 1, 1)); tr = np.flatnonzero(ok[:t0 - h - 5])
        if len(tr) < 500: continue
        z = Std().fit(A[tr]); m = Ridge(lam).fit(z(A[tr]), Y[tr]); p0 = np.exp(m.predict(z(A[tr]))); c = (np.nanmean(q.to_numpy()[tr]) / (p0 ** 2).mean()) ** .5
        s.iloc[t0:t1] = np.exp(m.predict(z(A[t0:t1]))) * c
    return s.where(r.notna()) * RAC
def garch(a, decal=0, h=5):
    r = XV[a].dropna() * 100; x = r.to_numpy(); ix = r.index; s = pd.Series(np.nan, ix); th = np.array([.02, .03, .08, .9])
    def var(th, x):
        w, al, ga, be = th; e = w + (al + ga * (x < 0)) * x ** 2; v0 = x[:250].var()
        return lfilter([1], [1, -be], e, zi=[be * v0])[0]                     # variance prévue pour t+1
    def nll(th, x):
        if (th <= 0).any() or th[1] + th[2] / 2 + th[3] >= .9999: return 1e10
        v = var(th, x)[:-1]; return .5 * (np.log(v) + x[1:] ** 2 / v).mean()
    for an in range(1998, 2027):
        t0, t1 = ix.searchsorted(pd.Timestamp(an, 1, 1)), ix.searchsorted(pd.Timestamp(an + 1, 1, 1))
        if t0 < 500 or t1 <= t0: continue
        th = minimize(nll, th, args=(x[:t0],), method="Nelder-Mead", options=dict(maxiter=400, xatol=1e-4, fatol=1e-6)).x
        v = var(th, x[:t1])[t0:t1]; ph = th[1] + th[2] / 2 + th[3]; lt = th[0] / (1 - ph); k = np.mean(ph ** np.arange(h)); s.iloc[t0:t1] = (lt + k * (v - lt)) ** .5 / 100
    return s.reindex(CAL).shift(decal) * RAC
def hyst(u):
    u = u.fillna(0).to_numpy(); h, p = np.zeros(len(u)), 0.
    for t in range(len(u)):
        if np.sign(u[t]) != np.sign(p) or (p and abs(u[t] / p - 1) > .25): p = u[t]
        h[t] = p
    return h
def diff_vol(prev):
    L = []
    for a in VA:
        v0 = XV[a].rolling(63, min_periods=40).std() * RAC; v1 = prev(a); ok = v1.notna() & v0.notna()
        u0 = (.10 / v0).clip(upper=3).where(ok); u1 = (.10 / v1).clip(upper=3).where(ok)
        u1 = u1 * (u0.expanding(120).mean() / u1.expanding(120).mean()).shift(1).fillna(1)
        L.append((pd.Series(hyst(u0), CAL), pd.Series(hyst(u1), CAL), XV[a].fillna(0)))
    def idee(f):
        g = 0
        for w0, w1, x in L: g = g + ((w1 - w0).shift(1) * x - (w1.diff().abs() - w0.diff().abs()) * 1e-4 * f) * 2 / len(L)
        return g.reindex(I).fillna(0)
    return idee
# ---------- 20 à 23 : tailles du robot ----------
RS = ROBOT[NOMS_S].reindex(CAL)
def actif(s): return s.where(s.ne(0).cumsum() > 0)
RS = RS.apply(actif)
TOT = RS.sum(axis=1, min_count=1); TOT = TOT.where(TOT.index >= "2000-01-05")
def logvol(r, fen=(5, 21, 63, 252)):
    f = {f"v{n}": .5 * np.log((r ** 2).rolling(n, min_periods=int(.7 * n)).mean() + 1e-8) for n in fen}; f["lvix"] = np.log(VIXL); return pd.DataFrame(f)
def prev_vol(r, decal=0, h=21, lam=.01, mini=750):
    F = logvol(r).shift(decal); A = F.to_numpy(); q = (r ** 2)[::-1].rolling(h).mean()[::-1].shift(-1); Y = (.5 * np.log(q + 1e-8)).to_numpy(); s = pd.Series(np.nan, CAL); ok = np.isfinite(A[:, 1]) & np.isfinite(Y)
    for an in range(2001, 2027):
        t0, t1 = CAL.searchsorted(pd.Timestamp(an, 1, 1)), CAL.searchsorted(pd.Timestamp(an + 1, 1, 1)); tr = np.flatnonzero(ok[:t0 - h - 5])
        if len(tr) < mini: continue
        z = Std().fit(A[tr]); m = Ridge(lam).fit(z(A[tr]), Y[tr]); s.iloc[t0:t1] = np.exp(m.predict(z(A[t0:t1])))
    return s
def taille(v):
    """m = vol moyenne passée / vol prévue, bornée [.5, 1.5], ramenée à 1 en moyenne sur le passé"""
    m = (v.expanding(252).mean() / v).clip(.5, 1.5); return (m / m.expanding(252).mean().shift(1)).clip(.5, 1.5)
def ajuste(M, r, cout):
    """gain = (m − 1) × stratégie − coût × |changement de m|"""
    M = M.reindex(CAL).fillna(1.); return lambda f: ((M.shift(1) - 1) * r.fillna(0) - M.diff().abs() * cout * f).pipe(lambda g: g.sum(axis=1) if g.ndim > 1 else g).reindex(I).fillna(0)
def car_strat(n):
    r = RS[n]; v = r.rolling(252, min_periods=150).std()
    f = pd.DataFrame({f"g{k}": r.rolling(k, min_periods=int(.8 * k)).sum() / (v * k ** .5) for k in (21, 63, 252)}); f["lv"] = np.log(r.rolling(63, min_periods=45).std() / v); return pd.concat([f, COM], axis=1)
def cib_strat(n, h=21): r = RS[n]; return cible(r, h, r.rolling(252, min_periods=150).std())
def meta_ridge(decal=0, lam=1, h=21, perm=None):
    M = {}
    for n in NOMS_S:
        F = car_strat(n)
        if perm is not None: F = pd.DataFrame(F.to_numpy()[np.random.default_rng(perm).permutation(len(F))], F.index, F.columns)
        M[n] = 1 + .5 * lisse(marche(F, cib_strat(n, h), h, lambda: Ridge(lam), 2001, decal=decal, mini=750), h).clip(-1, 1)
    return pd.DataFrame(M)
def meta_arbres(decal=0, conf=CONF, h=21):
    e = empile({n: car_strat(n) for n in NOMS_S}, {n: cib_strat(n, h) for n in NOMS_S}, h, conf, 2001, 2026, mini=750, decal=decal)
    return pd.DataFrame({n: 1 + .5 * lisse(e[n], h).clip(-1, 1) for n in NOMS_S})
def meta_vol(decal=0): return pd.DataFrame({n: taille(prev_vol(RS[n], decal)) for n in NOMS_S})
def idees(decal=0):
    return {"ML Markov caché 2 états : S&P vendu, 10 ans acheté": refuge(markov(decal)), "ML modèle à sauts : S&P vendu, 10 ans acheté": refuge(sauts(decal)),
            "ML taille par volatilité HAR, 6 actifs (écart)": diff_vol(lambda a: har(a, decal)), "ML taille par volatilité GARCH, 6 actifs (écart)": diff_vol(lambda a: garch(a, decal)),
            "ML taille du robot entier par volatilité prévue": ajuste(taille(prev_vol(TOT, decal)), TOT, 5e-4),
            "ML méta ridge : taille des 7 stratégies": ajuste(meta_ridge(decal), RS, 2e-4), "ML méta arbres : taille des 7 stratégies": ajuste(meta_arbres(decal), RS, 2e-4),
            "ML méta volatilité : taille des 7 stratégies": ajuste(meta_vol(decal), RS, 2e-4)}
if __name__ == "__main__":
    J = idees()
    for n, i in J.items(): juger(n, i)
    pickle.dump({n: i(1) for n, i in J.items()}, open(D + "C_gains.pkl", "wb"))
    for n, M in (("robot", taille(prev_vol(TOT)).to_frame()), ("ridge", meta_ridge()), ("arbres", meta_arbres()), ("vol", meta_vol())): print("taille moyenne 2011-26", n, M["2011":].mean().round(2).to_dict())
