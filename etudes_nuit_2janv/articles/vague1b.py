from outils import *
L = list(dict.fromkeys(PAYS + BONDS + TSY + CMD + FX + ["IWM", "GOVT"]))
P = prix(L); X = P.pct_change(fill_method=None); E = X.sub(CASH, axis=0)

# ---------- A7 Breaking Bad Trends
ACT7 = "SPY IWM EWJ EWG EWU EWQ EWA EWC EWH EWS EWP".split()
per = I.to_period("M")
RM = (1 + E).groupby(per).prod(min_count=10) - 1                                     # gains mensuels en plus du cash
def positions7(r, lent=12, rapide=2, statique=False):
    s, q = r.rolling(lent).mean(), r.rolling(rapide).mean()
    et = pd.Series(np.select([(s >= 0) & (q >= 0), (s >= 0) & (q < 0), (s < 0) & (q < 0), (s < 0) & (q >= 0)], ["Bu", "Co", "Be", "Re"], ""), r.index).where(s.notna())
    if statique: return np.sign(s).replace(0, 1)
    suiv = r.shift(-1)                                                              # gain du mois qui suit l'état
    pos, a = pd.Series(np.nan, r.index), {"Co": 0., "Re": 0.}
    idx = et.dropna().index
    for k, m in enumerate(idx):
        if k % 30 == 0:                                                             # réestimé tous les 30 mois sur les mois dont la suite est connue
            pa = pd.DataFrame({"e": et, "r": suiv}).loc[:m].iloc[:-1].dropna()
            a = {"Co": 0., "Re": 0.}
            if (pa.e.value_counts().reindex(["Bu", "Co", "Be", "Re"]).fillna(0) >= 12).all():
                t = pa[pa.e.isin(["Bu", "Be"])]; num = (t.r * np.where(t.e == "Bu", 1, -1)).mean()
                C = (t.r ** 2).mean() / num if num > 0 else 0.
                for e in a: z = pa[pa.e == e].r; a[e] = float(np.clip(C * z.mean() / (z ** 2).mean(), -1, 1))
        pos[m] = {"Bu": 1., "Be": -1.}.get(et[m], a.get(et[m], 0.))
    return pos
def quotid(pm):
    """position de fin de mois -> poids quotidiens"""
    d = pm.copy(); d.index = [I[per == m][-1] for m in pm.index]
    return d.reindex(I).ffill()
def g7(f=1, statique=False, lent=12, rapide=2):
    G = []
    for cl in (ACT7, BONDS, CMD):
        pos = pd.concat({t: quotid(positions7(RM[t].dropna(), lent, rapide, statique)) for t in cl}, axis=1)
        pos = pos.where(X[cl].notna()); pos = pos.div(pos.notna().sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
        G.append(gain_poids(pos, X[cl], f, 3e-4, .01))
    return pd.concat(G, axis=1).mean(axis=1)
comparer("A7 tendance dynamique 12/2", g7(), "2022-12-31", "Sharpe 0,80 (1990-2022), 0,22 (2009-2022), 43 contrats")
comparer("A7 tendance fixe 12 mois (repère)", g7(1, True), "2022-12-31", "0,64 ; 0,06")
juger("A7 tendance 12 et 2 mois dosée aux retournements, 35 ETF", lambda f: panier([g7(f)]))

# ---------- A14 asymétrie
def poids_rang(s, sens):
    """poids proportionnels au rang, 100 % acheté contre 100 % vendu"""
    a = s.rank(axis=1); z = a.sub(a.mean(axis=1), axis=0) * sens
    return z.div(z.clip(lower=0).sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
def g14(cl, f=1, n=252, mini=6):
    sk = X[cl].rolling(n, min_periods=int(.95 * n)).skew()
    sk = sk.where(sk.notna().sum(axis=1) >= mini)
    return gain_poids(mens(poids_rang(sk, -1)), X[cl], f, 3e-4, .01)
CL = {"pays": PAYS, "devises": FX, "matières premières": CMD}
def g14t(f=1, n=252): return panier([panier([g14(c, f, n)]) for c in CL.values()])
for k, c in CL.items(): comparer("A14 asymétrie, " + k, g14(c), "2017-12-31", "voir total")
comparer("A14 asymétrie, trois classes", g14t(), "2017-12-31", "Sharpe 0,72 (1990-2017, 4 classes, 61 contrats)")
juger("A14 asymétrie : acheter la négative, vendre la positive", g14t)

# ---------- A15, A16 bêta
def g_bab(cl, f, cout, pret, rapproche=True, nc=1260, nv=252, mini=5):
    x = E[cl]; m = x.mean(axis=1)
    l3 = lambda z: np.log1p(z).rolling(3).sum()
    c = pd.concat({t: l3(x[t]).rolling(nc, min_periods=750).corr(l3(m)) for t in cl}, axis=1)
    v = x.rolling(nv, min_periods=120).std().div(m.rolling(nv, min_periods=120).std(), axis=0)
    b = c * v
    if rapproche: b = .6 * b + .4
    b = b.where(b.notna().sum(axis=1) >= mini)
    z = poids_rang(b, -1)                                                          # + = faible bêta
    l, s = z.clip(lower=0), (-z).clip(lower=0)
    bl, bs = (l * b).sum(axis=1), (s * b).sum(axis=1)
    w = l.div(bl.replace(0, np.nan), axis=0).fillna(0) - s.div(bs.replace(0, np.nan), axis=0).fillna(0)
    return gain_poids(mens(w), X[cl], f, cout, pret)
g15 = lambda f=1, **k: g_bab(PAYS, f, 2e-4, .01, **k)
T5 = "SHY IEI IEF TLH TLT".split()
g16 = lambda f=1, **k: g_bab(T5, f, 1e-4, .005, rapproche=False, **k)
comparer("A15 pays à faible bêta contre fort bêta", g15(), "2012-03-31", "Sharpe 0,51 (de mémoire, non revérifié)")
juger("A15 pays : faible bêta avec levier contre fort bêta", lambda f: panier([g15(f)]))
comparer("A16 Trésor court avec levier contre long", g16(), "2012-03-31", "Sharpe 0,81 (de mémoire, non revérifié)")
juger("A16 Trésor : échéances courtes avec levier contre longues", lambda f: panier([g16(f)]))
