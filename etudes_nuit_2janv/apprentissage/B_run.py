"""Idées 10 à 15."""
from B_lib import *
from sklearn.linear_model import lars_path
CONF_B = (2, 100, .05); LAM_B = .01
FR = french(); DF = fin_mois(FR.index); DC = fin_mois(CAL)
arb = lambda: HGB(max_depth=CONF_B[0], max_iter=CONF_B[1], learning_rate=CONF_B[2], min_samples_leaf=200, early_stopping=False, random_state=0)
rid = lambda: Ridge(LAM_B)

def croise_d(X, score, k, dates, f=1, cout=1e-4, pret=.01, lev=None):
    """comme croise() du juge, avec dates de décision et levier par titre au choix"""
    X = X.reindex(I); s = score.reindex(I).where(X.notna()); dts = pd.Series(dates, CAL).reindex(I).fillna(False).astype(bool)
    a, n = s.rank(axis=1, method="first"), s.notna().sum(axis=1)
    w = ((a.gt(n - k, axis=0)).astype(float) - (a.le(k)).astype(float)).where(n >= 2 * k + 2, 0) / k
    if lev is not None: w = w * lev.reindex(I).fillna(0)
    w = w.where(dts, np.nan).ffill().fillna(0)
    g = (w.shift(1) * X.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * cout * f - w.shift(1).clip(upper=0).abs().sum(axis=1) * pret / 252 * f
    return panier([g.where(g.ne(0).cumsum() > 0)])

def sect(modele, decal=0, perm=None, debut=1999):
    M = entrainer(caract(FR, decal=decal), FR, DF, modele, debut, 2026, perm=perm)
    r = etf(SECT); s = noter(caract(r, DC, decal=decal), M).reindex(CAL).ffill(limit=25)
    return r, s
def pays(decal=0, perm=None):
    r = etf(PAYS); F = caract(r, DC, decal=decal); M = entrainer(F, r, DC, rid, 1999, 2026, retard=10, mini=300, perm=perm)
    return r, noter(F, M).reindex(CAL).ffill(limit=25)

def chaines():
    fx = lambda s, inv=False: (lambda p: (1 / p if inv else p).pct_change(fill_method=None))(fred_brut(s).reindex(CAL).ffill(limit=3))
    agr = pd.concat([ren(t, "1999-01-01") for t in ("ZC=F", "ZS=F", "ZW=F")], axis=1).mean(axis=1)
    V = dict(SPY=R.SPY, QQQ=R.QQQ, IWM=ren("^RUT"), EFA=None, EEM=None, VNQ=None, TLT=oblig(fred_brut("DGS30"), 25), IEF=R.IEF, SHY=oblig(fred_brut("DGS2"), 2), LQD=None, HYG=None, TIP=None, EMB=None,
             GLD=R.GLD, SLV=ren("SI=F"), USO=ren("CL=F"), DBA=agr, DBB=ren("HG=F"), UNG=ren("NG=F"), UUP=R.UUP, FXE=fx("DEXUSEU"), FXY=fx("DEXJPUS", True), FXB=fx("DEXUSUK"), FXA=fx("DEXUSAL"), FXC=fx("DEXCAUS", True))
    out = {}
    for t, v in V.items():
        c = chaine(v, None if t in ACT else t)
        sans = t in ("SLV", "USO", "DBA", "DBB", "UNG", "FXE", "FXY", "FXB", "FXA", "FXC")          # avant l'ETF : contrat ou change au comptant, pas de cash à retirer
        d0 = clot(t, "1993-01-01").index[0]
        out[t] = X[t] if t in ACT else (c - CASHL).where(~(sans & (CAL < d0)), c)
    return pd.DataFrame(out)
def classes(decal=0, perm=None):
    p = D + "chaines.pkl"
    if not os.path.exists(p): chaines().to_pickle(p)
    x = pd.read_pickle(p); lev = (.10 / (x.rolling(63, min_periods=45).std() * RAC)).clip(upper=4)
    xs = x * lev.shift(1); F = caract(xs, DC, decal=decal); F2 = caract(x, DC, decal=decal); F["v63"], F["v252"] = F2["v63"], F2["v252"]
    M = entrainer(F, xs, DC, rid, 1990, 2026, retard=10, mini=300, perm=perm)
    return x, noter(F, M).reindex(CAL).ffill(limit=25), lev

PAIRES = dict(Food="PBJ", Hlth="IHF", MedEq="IHI", Drugs="IHE", Chems="XLB", Steel="SLX", Mines="XME", Aero="ITA", Gold="GDX", Oil="XLE", Util="XLU", Telcm="IYZ", Softw="IGV", Hardw="XLK", Chips="SMH",
              Trans="IYT", Rtail="XRT", Banks="KBE", Insur="KIE", RlEst="IYR", Fin="IAI", Cnstr="ITB", Hshld="XLP", Mach="XLI")
def aicc(A, y):
    a0, y0 = A.mean(0), y.mean(); B, z = A - a0, y - y0; e = B.std(0); n = len(y)
    _, _, co = lars_path(B / e, z, method="lasso", max_iter=40); best, sel = np.inf, None
    for j in range(co.shape[1]):
        df = int((co[:, j] != 0).sum()); rss = ((z - (B / e) @ co[:, j]) ** 2).sum()
        if n - df - 2 <= 0: break
        c = np.log(rss / n) + 1 + 2 * (df + 1) / (n - df - 2)
        if c < best: best, sel = c, np.flatnonzero(co[:, j])
    b = np.zeros(A.shape[1])
    if sel is not None and len(sel): b[sel] = np.linalg.lstsq(B[:, sel], z, rcond=None)[0]
    return b, y0 - a0 @ b
def avance(decal=0):
    r = etf(SECT); fr = FR[list(PAIRES)]; mf = lambda d: (1 + d.fillna(0)).groupby(d.index.to_period("M")).prod().where(d.notna().groupby(d.index.to_period("M")).sum() > 12) - 1
    A = mf(fr)["1960":]; A = A.apply(lambda l: l.fillna(l.mean()), axis=1)
    e = mf(r[list(PAIRES.values())]); e.columns = list(PAIRES)
    if decal: e = mf(r[list(PAIRES.values())].shift(decal)); e.columns = list(PAIRES)
    P = e.reindex(e.index.union(A.index)); P = P.where(P.notna(), A.reindex(P.index)).loc["1998-12":]
    out = pd.DataFrame(np.nan, P.index, list(PAIRES.values()))
    for an in range(1999, 2027):
        T = A[A.index < pd.Period(f"{an - 1}-11", "M")]
        co = {i: aicc(T.iloc[:-1].to_numpy(), T[i].iloc[1:].to_numpy()) for i in PAIRES}
        for m in P.index[P.index.year == an]:
            out.loc[m] = [co[i][0] @ P.loc[m].fillna(P.loc[m].mean()).to_numpy() + co[i][1] for i in PAIRES]
    s = out.reindex(CAL.to_period("M")); s.index = CAL
    s.loc[~DC.to_numpy()] = np.nan; return r[list(PAIRES.values())], s.ffill(limit=25)
def fin_sem(ix): m = pd.Series(ix.to_period("W"), ix); return m.ne(m.shift(-1))
def hebdo(decal=0, perm=None):
    dfr = fin_sem(FR.index); M = entrainer(caract(FR, dfr, True, decal), FR, dfr, rid, 1999, 2026, glissant=20, perm=perm)
    r = etf(SECT); dc = fin_sem(CAL)
    return r, noter(caract(r, dc, True, decal), M).reindex(CAL).ffill(limit=6), dc
def idees(decal=0, perm=None, seules=None):
    J = {}
    if not seules or 10 in seules: r, s = sect(rid, decal, perm); J["ML secteurs ridge entraîné French 1926+"] = (lambda f, r=r, s=s: croise(r.reindex(I), s.reindex(I), 6, f, 2e-4))
    if not seules or 11 in seules: r1, s1 = sect(arb, decal, perm); J["ML secteurs arbres entraîné French 1926+"] = (lambda f: croise(r1.reindex(I), s1.reindex(I), 6, f, 2e-4))
    if not seules or 12 in seules: r2, s2 = pays(decal, perm); J["ML pays ridge"] = (lambda f: croise(r2.reindex(I), s2.reindex(I), 6, f, 3e-4))
    if not seules or 13 in seules: x3, s3, l3 = classes(decal, perm); J["ML classes d'actifs ridge, 25 ETF"] = (lambda f: croise_d(x3, s3, 6, DC, f, 2e-4, .01, l3))
    if not seules or 14 in seules: r4, s4 = avance(decal); J["ML avance-retard lasso entre secteurs"] = (lambda f: croise(r4.reindex(I), s4.reindex(I), 5, f, 2e-4))
    if not seules or 15 in seules: r5, s5, d5 = hebdo(decal, perm); J["ML secteurs ridge hebdo"] = (lambda f: croise_d(r5, s5, 6, d5, f, 2e-4))
    return J
if __name__ == "__main__":
    J = idees()
    for n, i in J.items(): juger(n, i)
    pickle.dump({n: i(1) for n, i in J.items()}, open(D + "B_gains.pkl", "wb"))
