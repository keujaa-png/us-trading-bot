"""Contrats VIX réels : contrat tenu, gains sur le même contrat, couverture S&P."""
import sys; sys.path.insert(0, "/tmp/nuit/kit")
from juge import *
D = "/tmp/nuit/agents/options/data/"
S = pd.read_pickle(D + "S.pkl")
Q = pd.read_pickle(D + "VX.pkl").reindex(I)
ech = pd.DatetimeIndex(Q.columns)
# séances restantes jusqu'à l'échéance (jours ouvrés US ; approximés par la grille I, prolongée en jours ouvrés simples)
_grille = I.append(pd.bdate_range(I[-1] + pd.Timedelta(days=1), "2027-12-31"))
_pos = pd.Series(range(len(_grille)), _grille)
RESTANT = pd.DataFrame({j: _grille.searchsorted(c) - np.arange(len(I)) for j, c in enumerate(ech)}, index=I)
QV = Q.to_numpy(); RV_ = RESTANT.to_numpy()
def contrat(mini=10, rang=0):
    """indice de colonne du contrat : le plus proche à `mini` séances au moins, puis `rang` échéances plus loin"""
    j = np.array([np.searchsorted(-(-RV_[t]), mini) for t in range(len(I))]) + rang     # RESTANT croît avec l'échéance
    return np.where(j < len(ech), j, -1)
def serie(j):
    """prix du contrat choisi, sa variation du lendemain sur le MEME contrat rangée au lendemain, changement de contrat"""
    t = np.arange(len(I)); p = np.where(j >= 0, QV[t, j], np.nan); n = np.where(j >= 0, RV_[t, j], np.nan)
    d = np.full(len(I), np.nan); d[1:] = np.where(j[:-1] >= 0, QV[t[1:], j[:-1]] - QV[t[:-1], j[:-1]], np.nan)
    ch = np.r_[False, j[1:] != j[:-1]]
    return pd.Series(p, I), pd.Series(n, I), pd.Series(d, I), pd.Series(ch, I)
SPYR = prix(["SPY"]).SPY.pct_change(fill_method=None)
def couverture(dF, n, r=SPYR, fen=756):
    """variation du contrat (points) par unité de gain du S&P : b1 + b2 * séances restantes, estimé sur le passé (jusqu'à t compris), pour t+1"""
    X = pd.DataFrame({"r": r, "rn": r * n.shift(1)}); Y = dF; ok = X.notna().all(axis=1) & Y.notna()
    X, Y = X.where(ok), Y.where(ok)
    m = lambda a, b: (a * b).rolling(fen, min_periods=250).mean() - a.rolling(fen, min_periods=250).mean() * b.rolling(fen, min_periods=250).mean()
    a, b, c, u, v = m(X.r, X.r), m(X.r, X.rn), m(X.rn, X.rn), m(X.r, Y), m(X.rn, Y)
    det = a * c - b * b
    b1, b2 = (c * u - b * v) / det, (a * v - b * u) / det
    return b1 + b2 * n                    # connu à t, à appliquer au gain du S&P de t+1
def poche_vx(y, signal, change, prixF, f=1, cible=.05, maxi=2., cout_pt=.0275, cout_pret=0.):
    """Comme poche(), coût en points de contrat, et un changement de contrat compte deux passages."""
    v = y.rolling(63, min_periods=40).std() * 252 ** .5
    u = (pd.Series(signal, I).astype(float) * (cible / v.replace(0, np.nan)).clip(upper=maxi)).where(y.notna()).fillna(0).to_numpy()
    h, p = np.zeros(len(u)), 0.
    for t in range(len(u)):
        if np.sign(u[t]) != np.sign(p) or (p and abs(u[t] / p - 1) > .25): p = u[t]
        h[t] = p
    w = pd.Series(h, I); ech_ = w.diff().abs().where(~change, w.abs() + w.shift(1).abs()).fillna(0)
    return (w.shift(1) * y.fillna(0) - ech_ * (cout_pt / prixF).fillna(0) * f).fillna(0)
