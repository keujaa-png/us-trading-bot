from donnees import *
import warnings; warnings.filterwarnings("ignore")
RAC = 252 ** .5
G = clot("^GSPC", "1950-01-01")
CAL = G.index.union(I)[:]; CAL = CAL[CAL <= I[-1]]

def sur(s, retard=0):
    """met une série sur le calendrier (dernière valeur connue), décalée de `retard` séances"""
    return s.reindex(s.index.union(CAL)).ffill().reindex(CAL).shift(retard)

def mens(s, jours):
    """série mensuelle datée du 1er du mois : connue `jours` jours plus tard"""
    s = s.copy(); s.index = s.index + pd.Timedelta(days=jours); return sur(s)

def oblig(y, ans):
    """rendement quotidien d'une obligation au pair de durée `ans` à partir du taux (en %)"""
    y = y.reindex(y.index.union(CAL)).ffill(limit=5).reindex(CAL) / 100
    a = y.shift(1)
    dur = (1 - (1 + a / 2) ** (-2 * ans)) / a
    conv = dur ** 2 * 1.15
    dy = y - a
    return a / 252 - dur * dy + .5 * conv * dy ** 2

TB3 = pd.concat([mens(fred_brut("TB3MS")[:"1953"], 31)[:"1954-01-05"], sur(fred_brut("DTB3"), 1)["1954-01-06":]])
CASHL = (TB3 / 100 / 252).ffill().fillna(0)
CASHL = pd.concat([CASHL[CASHL.index < I[0]], CASH])

def chaine(vieux, etf, debut="1993-01-01"):
    """rendements quotidiens : vieux (série de rendements ou de prix déjà en rendements) puis ETF"""
    v = vieux.reindex(CAL) if vieux is not None else pd.Series(np.nan, CAL)
    if etf:
        e = clot(etf, debut).reindex(CAL).pct_change(fill_method=None)
        d = e.first_valid_index()
        v = pd.concat([v[v.index < d], e[d:]])
    return v.clip(-.35, .35)

ren = lambda t, d="1950-01-01": clot(t, d).reindex(CAL).ffill(limit=3).pct_change(fill_method=None)
DIV = pd.read_excel("/tmp/nuit/shiller.xls", sheet_name="Data", header=None).iloc[8:]
DIV = DIV[pd.to_numeric(DIV[0], errors="coerce").notna()]
_d = pd.to_datetime([f"{int(float(x))}-{round((float(x) % 1) * 100):02d}-01" for x in DIV[0]])
SH = pd.DataFrame({c: pd.to_numeric(DIV[i], errors="coerce").to_numpy() for c, i in (("P", 1), ("D", 2), ("E", 3), ("CPI", 4), ("CAPE", 12))}, index=_d).dropna(subset=["P"])
dy = mens((SH.D / SH.P).dropna(), 95)
ACTIFS = {
    "SPY": chaine(ren("^GSPC") + dy.fillna(.03) / 252, "SPY"),
    "QQQ": chaine(ren("^IXIC") + .008 / 252, "QQQ"),
    "IEF": chaine(oblig(fred_brut("DGS10"), 9), "IEF"),
    "GLD": chaine(ren("GC=F"), "GLD"),
    "UUP": chaine(ren("DX-Y.NYB"), "UUP"),
}
R = pd.DataFrame(ACTIFS)
X = R.sub(CASHL, axis=0)                       # au-dessus du cash
X.loc[X.index < "2007-03-02", "UUP"] = R.UUP[R.index < "2007-03-02"]      # indice dollar : pas d'intérêts comptés, donc pas de cash à retirer
VIXL = sur(clot("^VIX", "1950-01-01"))
VIXL[VIXL.index < "1990-01-02"] = np.nan

def propres(r):
    """caractéristiques propres à un actif (rendements quotidiens r)"""
    v = r.rolling(63, min_periods=40).std()
    p = (1 + r.fillna(0)).cumprod().where(r.notna())
    f = {f"r{n}": r.rolling(n, min_periods=int(.8 * n)).sum() / (v * n ** .5) for n in (5, 21, 63, 126, 252)}
    f["ma200"] = (p / p.rolling(200, min_periods=160).mean() - 1) / (v * 200 ** .5)
    f["lv21"] = np.log(r.rolling(21, min_periods=15).std() / r.rolling(252, min_periods=200).std())
    f["lv63"] = np.log(v * RAC)
    f["recul"] = (p / p.rolling(252, min_periods=200).max() - 1) / (v * RAC)
    return pd.DataFrame(f)

def communes():
    d10, tb = sur(fred_brut("DGS10"), 2), TB3.shift(1)
    tb = tb.reindex(CAL).ffill()
    baa = fred_brut("BAA")
    b = pd.concat([mens(baa[:"1985-12"], 50)[:"1986-01-06"], sur(fred_brut("DBAA"), 2)["1986-01-07":]])
    cr = b - d10
    cpi, un = np.log(fred_brut("CPIAUCNS")), fred_brut("UNRATE")
    inf = cpi.diff(12) * 100
    sp, bo = R.SPY, R.IEF
    cpi_n = mens(fred_brut("CPIAUCNS"), 50)
    cape = mens(SH.CAPE.dropna()[:"2023-08"], 95)
    fin = pd.Timestamp("2023-08-01")
    e10 = float(SH.P[fin] / SH.CAPE[fin] / SH.CPI[fin])                    # bénéfices 10 ans réels figés ensuite
    suite = sur(G) / (e10 * cpi_n)
    cape = pd.concat([cape[:"2023-11"], suite["2023-12":]])
    oil = np.log(sur(fred_brut("DCOILWTICO").clip(lower=5), 2))
    f = dict(pente=d10 - tb, d21=d10.diff(21), d63=d10.diff(63), d252=d10.diff(252), dtb=tb.diff(126), credit=cr, dcredit=cr.diff(63),
             infl=mens(inf.dropna(), 50), dinfl=mens(inf.diff(6).dropna(), 50), chom=mens(un.diff(12).dropna(), 50), ep=1 / cape,
             lvix=np.log(VIXL), vrp=VIXL / 100 - sp.rolling(21).std() * RAC,
             sp21=sp.rolling(21).sum(), sp252=sp.rolling(252).sum(), bo21=bo.rolling(21, min_periods=15).sum(),
             dol63=R.UUP.rolling(63, min_periods=45).sum(), petr63=oil.diff(63), corr=sp.rolling(126).corr(bo))
    return pd.DataFrame(f).reindex(CAL)
COM = communes()
FA = {a: pd.concat([propres(R[a]), COM], axis=1) for a in R}
VOL = X.rolling(63, min_periods=40).std()

def cible(x, h, v=None):
    v = x.rolling(63, min_periods=40).std() if v is None else v
    return (x[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1) / (v * h ** .5)).clip(-4, 4)

class Std:
    def fit(s, A):
        with np.errstate(all="ignore"):
            s.m, s.e = np.nanmean(A, 0), np.nanstd(A, 0)
        s.e = np.where((s.e > 1e-12) & np.isfinite(s.e), s.e, np.inf); s.m = np.nan_to_num(s.m); return s
    def __call__(s, A): return np.nan_to_num(np.clip((A - s.m) / s.e, -3, 3))

class Ridge:
    def __init__(s, lam): s.lam = lam
    def fit(s, A, y):
        s.b0 = y.mean(); n, k = A.shape; s.a0 = A.mean(0); B = A - s.a0
        s.b = np.linalg.solve(B.T @ B / n + s.lam * np.eye(k), B.T @ (y - s.b0) / n); return s
    def predict(s, A): return (A - s.a0) @ s.b + s.b0

def marche(F, y, h, modele, debut, fin=2026, pas=1, mini=1000, decal=0, glissant=None):
    """prévision pas à pas : réentraînée chaque année, purge h+5 jours. Rend le signal normalisé (moyenne et écart-type de l'entraînement)."""
    if decal: F = F.shift(decal)
    A, Y, ix = F.to_numpy(float), y.to_numpy(float), F.index
    s = pd.Series(np.nan, ix); ok = np.isfinite(Y) & (np.isfinite(A).mean(1) > .3)
    for an in range(debut, fin + 1):
        t0 = ix.searchsorted(pd.Timestamp(an, 1, 1)); t1 = ix.searchsorted(pd.Timestamp(an + 1, 1, 1))
        if t1 <= t0: continue
        lim = t0 - h - 5
        if lim < 1: continue
        tr = np.flatnonzero(ok[:lim])
        if glissant: tr = tr[tr >= lim - glissant]
        tr = tr[::pas]
        if len(tr) * pas < mini: continue
        z = Std().fit(A[tr]); m = modele().fit(z(A[tr]), Y[tr]); p0 = m.predict(z(A[tr]))
        s.iloc[t0:t1] = (m.predict(z(A[t0:t1])) - p0.mean()) / max(p0.std(), 1e-9)
    return s.clip(-2, 2)

def lisse(s, h): return s.rolling(h, min_periods=1).mean() if h > 1 else s

def poche_l(y, s, cible=.05, maxi=2., cout=1e-4):
    """poche du juge, mais sur un calendrier quelconque (pour la validation d'avant 2011)"""
    v = y.rolling(63, min_periods=40).std() * RAC
    u = (s * (cible / v.replace(0, np.nan)).clip(upper=maxi)).where(y.notna()).fillna(0).to_numpy()
    h, p = np.zeros(len(u)), 0.
    for t in range(len(u)):
        if np.sign(u[t]) != np.sign(p) or (p and abs(u[t] / p - 1) > .25): p = u[t]
        h[t] = p
    w = pd.Series(h, y.index)
    return (w.shift(1) * y.fillna(0) - w.diff().abs() * cout).fillna(0)

def sh(g): g = g[g.ne(0).cumsum() > 0]; return g.mean() / g.std() * RAC if len(g) > 250 and g.std() > 0 else np.nan

ACT = list(R)
XI = X.reindex(I)
def gain_A(S, actifs=ACT):
    """fonction idee(f) à partir des signaux S (DataFrame par actif)"""
    S = S.reindex(I)
    return lambda f: panier([poche(XI[a], S[a].fillna(0), f, pret=.002) for a in actifs])
