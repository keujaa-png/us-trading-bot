"""Classement croisé : caractéristiques en rangs, entraînement sur les secteurs French."""
from lib import *
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
def french():
    p = D + "ff49.pkl"
    if os.path.exists(p): return pd.read_pickle(p)
    L = open(D + "ff/49_Industry_Portfolios_Daily.csv").read().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith(",Agric")); j = next(k for k in range(i + 1, len(L)) if not L[k][:8].strip().isdigit())
    d = pd.read_csv(io.StringIO("\n".join(L[i:j])), index_col=0); d.index = pd.to_datetime(d.index.astype(str)); d.columns = [c.strip() for c in d.columns]
    d = d.astype(float); d = d.where(d > -99) / 100; d.to_pickle(p); return d
SECT = "XLB XLE XLF XLI XLK XLP XLU XLV XLY IYR IYZ IBB SMH IGV ITB XRT XME XOP OIH KBE KRE KIE IAI IHI IHF IHE ITA IYT GDX SLX PBJ FDN".split()
PAYS = "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW EWY EWT EWZ EZA FXI TUR EPOL THD ECH EIDO INDA EPHE EIS ENZL EIRL".split()
def etf(L):
    return brut(L, "1993-01-01")["Close"].reindex(CAL).ffill(limit=3).pct_change(fill_method=None)[L].clip(-.35, .35)
RG = lambda d: d.rank(axis=1, pct=True).sub(.5)

def fin_mois(ix): m = pd.Series(ix.to_period("M"), ix); return m.ne(m.shift(-1))

def caract(r, dates=None, hebdo=False, decal=0):
    """dict nom -> DataFrame de rangs [-.5, .5] aux dates choisies (fins de mois par défaut)"""
    lr = np.log1p(r); c = lr.fillna(0).cumsum().where(r.notna()); m = r.mean(axis=1)
    F = {"m12": c.shift(21) - c.shift(252), "m6": c.shift(21) - c.shift(126), "r21": c - c.shift(21), "r5": c - c.shift(5), "lt": c.shift(252) - c.shift(756),
         "v63": r.rolling(63, min_periods=45).std(), "v252": r.rolling(252, min_periods=200).std(), "max21": r.rolling(21, min_periods=15).max(),
         "haut": c - c.rolling(252, min_periods=200).max(), "asym": r.rolling(252, min_periods=200).skew(), "ma200": c - c.rolling(200, min_periods=160).mean()}
    mv = m.rolling(252).var(); F["beta"] = (r.mul(m, axis=0).rolling(252, min_periods=200).mean() - r.rolling(252, min_periods=200).mean().mul(m.rolling(252).mean(), axis=0)).div(mv, axis=0)
    # même mois des 5 années passées : pour une décision en fin de mois M, moyenne des mois M+1 des 5 dernières années
    per = r.index.to_period("M"); mm = lr.groupby(per).sum(min_count=15); sm = sum(mm.shift(k).fillna(0) for k in (11, 23, 35, 47, 59)) / sum(mm.shift(k).notna().astype(float) for k in (11, 23, 35, 47, 59)).replace(0, np.nan)
    sm = sm.reindex(per); sm.index = r.index; F["saison"] = sm
    if hebdo: F["r1"] = r
    if dates is None: dates = fin_mois(r.index)
    return {k: RG((f.shift(decal) if decal else f)[dates]) for k, f in F.items()}

def futur(r, dates):
    """gain entre deux dates de décision successives (à partir du lendemain)"""
    n = pd.Series(dates.to_numpy().cumsum(), r.index).shift(1).fillna(0)          # le jour de décision appartient à la période qui finit
    g = r.fillna(0).groupby(n.to_numpy()).sum().where(r.notna().groupby(n.to_numpy()).sum() > 3)
    d = r.index[dates.to_numpy()]
    g = g.iloc[1:len(d) + 1]; 
    if len(g) < len(d): g = pd.concat([g, pd.DataFrame(np.nan, index=range(len(d) - len(g)), columns=r.columns)])
    g.index = d; return g

def empiler(F, y, ids):
    """(dates, actifs, caract.) -> tableaux"""
    A = np.stack([F[k].to_numpy() for k in F], 2); return A
def entrainer(F, r, dates, modele, debut, fin, retard=45, glissant=None, mini=2000, perm=None):
    """rend une liste {année: modèle} entraînée sur les dates dont le gain est connu `retard` jours avant le 1er janvier"""
    y = RG(futur(r, dates)); A = np.stack([F[k].to_numpy() for k in F], 2); Y = y.to_numpy(); d = y.index
    if perm is not None: A = A[np.random.default_rng(perm).permutation(len(A))]
    M = {}
    for an in range(debut, fin + 1):
        lim = pd.Timestamp(an, 1, 1) - pd.Timedelta(days=retard + 31)              # le gain court 1 mois après la date
        k = (d < lim) if glissant is None else (d < lim) & (d >= lim - pd.DateOffset(years=glissant))
        a, b = A[k].reshape(-1, A.shape[2]), Y[k].ravel(); ok = np.isfinite(b) & (np.isfinite(a).mean(1) > .5)
        if ok.sum() < mini: continue
        M[an] = modele().fit(np.nan_to_num(a[ok]), b[ok])
    return M
def noter(F, M):
    A = np.stack([F[k].to_numpy() for k in F], 2); f0 = next(iter(F.values())); out = np.full(A.shape[:2], np.nan); an = f0.index.year
    for a in M:
        for t in np.flatnonzero(an == a):
            ok = np.isfinite(A[t]).mean(1) > .5
            if ok.any(): out[t, ok] = M[a].predict(np.nan_to_num(A[t, ok]))
    return pd.DataFrame(out, f0.index, f0.columns)
def ls(score, r, dates, k):
    """gain brut mensuel fort contre faible (validation)"""
    y = futur(r, dates); s = score.where(y.notna()); n = s.notna().sum(axis=1); a = s.rank(axis=1, method="first")
    return (y.where(a.gt(n - k, axis=0)).mean(axis=1) - y.where(a <= k).mean(axis=1))[n >= 2 * k + 2]
