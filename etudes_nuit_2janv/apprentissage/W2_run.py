"""Deuxième vague : idées 25 à 32."""
import A_run as A, B_run as B, C_run as C
from lib import *
from scipy.optimize import nnls
from sklearn.linear_model import LinearRegression

def norm1(m): return (m / m.expanding(252).mean().shift(1)).clip(.5, 1.5)
def markow(decal=0, h=21):
    M = {}
    for n in C.NOMS_S:
        r = C.RS[n]; v = C.prev_vol(r, decal); q = r[::-1].rolling(h).mean()[::-1].shift(-1); m = pd.Series(np.nan, CAL)
        ok = (v.notna() & q.notna()).to_numpy(); V, Q = v.to_numpy(), q.to_numpy()
        for an in range(2003, 2027):
            t0, t1 = CAL.searchsorted(pd.Timestamp(an, 1, 1)), CAL.searchsorted(pd.Timestamp(an + 1, 1, 1)); tr = np.flatnonzero(ok[:t0 - h - 5])
            if len(tr) < 500: continue
            b, a = np.polyfit(V[tr], Q[tr], 1); e = lambda x: np.maximum(a + b * x, 0) / x ** 2
            m.iloc[t0:t1] = e(V[t0:t1]) / max(np.mean(e(V[tr])), 1e-9)
        M[n] = norm1(m.clip(.5, 1.5))
    return pd.DataFrame(M)
def prop(v): return norm1((v / v.expanding(252).mean()).clip(.5, 1.5))
def flux(noms, actif, h, decal=0):
    m = prop(C.har(actif, decal, h=h)); return pd.DataFrame({n: m for n in noms})
def six(decal=0):
    J = B.idees(decal); return lambda f: panier([i(f) for i in J.values()])
def residu(r):
    m = r.mean(axis=1); mv = m.rolling(252, min_periods=200).var()
    b = (r.mul(m, axis=0).rolling(252, min_periods=200).mean() - r.rolling(252, min_periods=200).mean().mul(m.rolling(252, min_periods=200).mean(), axis=0)).div(mv, axis=0).shift(1)
    return r - b.mul(m, axis=0), b
def sansbeta(decal=0, k=6, lam=.01, perm=None):
    e, _ = residu(B.FR); F = B.caract(e, decal=decal); M = B.entrainer(F, e, B.DF, lambda: Ridge(lam), 1999, 2026, perm=perm)
    r = B.etf(B.SECT); u, b = residu(r); s = B.noter(B.caract(u, B.DC, decal=decal), M).reindex(CAL).ffill(limit=25)
    lev = (.15 / (u.rolling(63, min_periods=45).std() * RAC)).clip(upper=3)
    bs = (r.mul(R.SPY, axis=0).rolling(252, min_periods=200).mean()).div((R.SPY ** 2).rolling(252).mean(), axis=0)
    y = (r.sub(bs.shift(1).mul(R.SPY, axis=0)))                                   # chaque ETF couvert par son bêta en SPY
    return lambda f: B.croise_d(y, s, k, B.DC, f, 2.5e-4, .01, lev)               # 2,5 pb : ETF + jambe SPY
def hedge(decal=0):
    r = C.RS; v = r.rolling(252, min_periods=150).std(); z = (r / v.shift(1)).clip(-10, 10).shift(decal); eta = (8 * np.log(7) / 2520) ** .5 / 2      # gains bornés ±~1 écart-type
    c = z.fillna(0).ewm(halflife=2520 * np.log(2)).mean() * 2520; w = np.exp(eta * c.sub(c.max(axis=1), axis=0)).where(v.notna()); w = w.div(w.sum(axis=1), axis=0)
    return (w.mul(v.notna().sum(axis=1), axis=0)).clip(.5, 1.5)
SIG = dict(base={"r21": 1, "r63": 1, "r126": 1, "r252": 1, "ma200": 1},
           SPY={"pente": 1, "ep": 1, "credit": 1, "lvix": 1, "vrp": 1, "infl": -1, "d21": -1, "d63": -1, "d252": -1, "chom": 1},
           IEF={"pente": 1, "vrp": -1, "infl": -1, "d252": 1}, UUP={"d63": 1}, GLD={"d252": -1, "infl": 1}); SIG["QQQ"] = SIG["SPY"]
class Signe:
    def fit(s, A, y): s.b0 = y.mean(); s.a0 = A.mean(0); s.b = nnls(A - s.a0, y - s.b0)[0]; return s
    def predict(s, A): return (A - s.a0) @ s.b + s.b0
def signes(decal=0):
    S = {}
    for a in ACT:
        q = {**SIG["base"], **SIG[a]}; F = FA[a][list(q)] * pd.Series(q); S[a] = lisse(marche(F, cible(X[a], 21), 21, Signe, 1985, decal=decal), 21)
    return pd.DataFrame(S)
def vix(t): d = pd.read_csv(D + f"cboe_{t}.csv"); d.index = pd.to_datetime(d.DATE); return d.iloc[:, -1].astype(float).reindex(CAL).ffill(limit=3)
def prime(decal=0, h=21):
    v, v3 = vix("VIX"), vix("VIX3M"); rv = R.SPY
    F = pd.DataFrame({**{f"v{n}": np.log(v.rolling(n).mean()) for n in (1, 5, 21, 63)}, "r5": np.log(rv.rolling(5).std() + 1e-4), "r21": np.log(rv.rolling(21).std() + 1e-4)}); y = np.log(v.shift(-h))
    A_, Y = F.to_numpy(), y.to_numpy(); ok = np.isfinite(A_).all(1) & np.isfinite(Y); p = pd.Series(np.nan, CAL)
    for an in range(2009, 2027):
        t0, t1 = CAL.searchsorted(pd.Timestamp(an, 1, 1)), CAL.searchsorted(pd.Timestamp(an + 1, 1, 1)); tr = np.flatnonzero(ok[:t0 - h - 5])
        z = Std().fit(A_[tr]); m = Ridge(.01).fit(z(A_[tr]), Y[tr]); p.iloc[t0:t1] = np.exp(m.predict(z(A_[t0:t1])))
    # contrat à 1 mois : le VIX vise 30 j à partir d'aujourd'hui, le VIX3M 93 j ; variance à terme entre 1 et 2 mois
    va = lambda t: (v ** 2 * 30 * (93 - t) / 63 + v3 ** 2 * 93 * (t - 30) / 63); term = ((va(51.) - v ** 2 * 21) / 30).clip(lower=25) ** .5
    q = term - p; return -(q / q.expanding(252).std().shift(1)).clip(-2, 2).shift(decal)
def idees(decal=0):
    vx = prix(["VIXY"]).VIXY.pct_change(fill_method=None) - CASH; s = prime(decal).reindex(I)
    return {"ML2 méta Markowitz conditionnel": C.ajuste(markow(decal), C.RS, 2e-4),
            "ML2 zone plus grosse quand le Nasdaq va bouger (HAR 1 j)": C.ajuste(flux(["zone"], "QQQ", 1, decal), C.RS[["zone"]], 2e-4),
            "ML2 zone, soir, pensions selon la volatilité prévue": C.ajuste(flux(["zone", "soir", "pensions"], "SPY", 5, decal), C.RS[["zone", "soir", "pensions"]], 2e-4),
            "ML2 moyenne des 6 classements croisés": six(decal), "ML2 secteurs ridge sans bêta, French 1926+": sansbeta(decal),
            "ML2 experts pondérés (Hedge) sur les 7 stratégies": C.ajuste(hedge(decal), C.RS, 2e-4),
            "ML2 régression à signes imposés, 5 actifs": A.gain_A(signes(decal)),
            "ML2 prime du VIX prévue, VIXY": lambda f: poche(vx, s.where(vx.notna()).fillna(0), f, cout=3e-4, pret=.04)}
if __name__ == "__main__":
    J = idees()
    for n, i in J.items(): juger(n, i)
    pickle.dump({n: i(1) for n, i in J.items()}, open(D + "W2_gains.pkl", "wb"))
    print(hedge()["2011":].mean().round(2).to_dict()); print(markow()["2011":].mean().round(2).to_dict())
