from outils import *
import io, zipfile
ALT = "EWZ EWW EWY EWT EZA TUR ECH EPOL THD EIDO EPHE INDA EWM EMB EMLC HYG PFF MBB MUB PALL PPLT CPER CORN WEAT SOYB CANE URA SLX LIT REMX WOOD KRBN".split()
EC = [s.split("-") for s in "SPY-EFA EEM-EFA IWM-SPY IWD-IWF XLY-XLP XLK-XLU XLE-XLI XLF-XLV TIP-IEF LQD-IEF HYG-LQD EMB-LQD GDX-GLD GLD-SLV USO-UNG DBA-DBB FXA-FXY FXE-FXB FXC-FXF".split()]
P = prix(list(dict.fromkeys(ALT + sum(EC, []) + SECT + PAYS + FX + "IEF TLT BWX DX-Y.NYB".split()))); X = P.pct_change(fill_method=None); E = X.sub(CASH, axis=0)
def fr(s):
    t = subprocess.run(["curl", "-s", "-m", "60", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}"], capture_output=True, text=True).stdout
    return pd.to_numeric(pd.read_csv(io.StringIO(t), index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()
douze = lambda y, n=252: np.log1p(y).rolling(n, min_periods=int(.95 * n)).sum()

# B1
PR = dict(EWA="FXA", EWC="FXC", EWU="FXB", EWG="FXE", EWQ="FXE", EWI="FXE", EWP="FXE", EWN="FXE", EWL="FXF", EWJ="FXY")
ZO = dict(EWA="AU", EWC="CA", EWU="GB", EWG="EZ", EWQ="EZ", EWI="EZ", EWP="EZ", EWN="EZ", EWL="CH", EWJ="JP", SPY="US")
Y = pd.DataFrame({**{e: X[e] - X[d] for e, d in PR.items()}, "SPY": E.SPY})
dev = pd.DataFrame({**{e: P[d] / P[d].shift(252) - 1 for e, d in PR.items()}, "SPY": P["DX-Y.NYB"] / P["DX-Y.NYB"].shift(252) - 1})
tx = {}
for z in sorted(set(ZO.values())):
    s = fr(f"IR3TIB01{z}M156N"); print("  taux", z, s.index[-1].date()); s.index = s.index + pd.DateOffset(months=3)      # mois de référence + 2 mois pleins
    tx[z] = s.diff(12).reindex(s.index.union(I)).ffill(limit=120).reindex(I)
taux = pd.DataFrame({e: tx[z] for e, z in ZO.items()})
ok1 = Y.rolling(252).count() >= 240
def w1(th=(0, 1, 2), n=252):
    T = [(-dev), (-taux), douze(Y, n)]
    s = sum(T[k].where(ok1).rank(axis=1, pct=True) for k in th)
    s = s.where(s.notna().sum(axis=1) >= 8); a = s.rank(axis=1); z = a.sub(a.mean(axis=1), axis=0)
    return mens(z.div(z.clip(lower=0).sum(axis=1).replace(0, np.nan), axis=0).fillna(0))
g1 = lambda f=1, **k: gain_poids(w1(**k), Y, f, 4e-4, .01, cash=False)
comparer("B1 élan macro entre pays", g1(), "2022-12-31", "positif dans toutes les classes (résumé AQR)")
juger("B1 élan macro entre pays : devise, taux courts, actions", lambda f: panier([g1(f)]))

# B2
s2 = mensuel((X.SPY.rolling(252).corr(X.IEF) < 0).astype(float).where(X.IEF.rolling(252).count() >= 250, 0))
print("  B2 part du temps investi :", s2["2011":"2018"].mean().round(2), s2["2019":].mean().round(2))
comparer("B2 IEF quand il protège", (s2.shift(1) * E.IEF).fillna(0), "2022-12-31", "pas de règle chiffrée dans l'article")
juger("B2 Trésor 7-10 ans seulement si corrélation négative avec SPY", lambda f: poche(E.IEF, s2, f))

# B3
z = "data/ind49.zip"
if not os.path.exists(z): subprocess.run(["curl", "-sL", "-m", "60", "-o", z, "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_CSV.zip"])
t = zipfile.ZipFile(z).read(zipfile.ZipFile(z).namelist()[0]).decode("latin1").splitlines()
i = next(k for k, l in enumerate(t) if l.startswith(",")); L = [t[i]]
for l in t[i + 1:]:
    if not l.split(",")[0].strip().isdigit(): break
    L.append(l)
N = pd.read_csv(io.StringIO("\n".join(L)), index_col=0).apply(pd.to_numeric, errors="coerce"); N = N.where(N > -99) / 100
N.index = pd.PeriodIndex(N.index.astype(str), freq="M"); rd = N["1963":].std(axis=1).rolling(3).mean()
haut = (rd > rd.expanding(120).median()).astype(float); per = I.to_period("M")
haut.index = [I[per == m][-1] if (per == m).any() else pd.NaT for m in haut.index]; haut = haut[haut.index.notna()].reindex(I).ffill()
print("  B3 dernier mois de dispersion :", rd.index[-1], "| part du temps en forte dispersion depuis 2011 :", haut["2011":].mean().round(2))
m11 = P[SECT].shift(21) / P[SECT].shift(252) - 1; a = m11.rank(axis=1)
ws = mens(((a >= 7).astype(float) - (a <= 3).astype(float)).where(m11.notna().all(axis=1), 0) / 3)
mo = (ws.shift(1) * X[SECT].fillna(0)).sum(axis=1)
def g3(f=1):
    frais = ws.diff().abs().sum(axis=1) * 2e-4 * f * (1 - haut).shift(1).fillna(0)
    return poche(X.IWD - X.IWF, haut, f, cout=4e-4, pret=.005) + poche(mo.where(mo.ne(0)), 1 - haut, f, cout=6e-4, pret=.005) - frais
comparer("B3 valeur ou élan selon la dispersion", g3(), "2005-12-31", "prime de valeur plus forte, prime d'élan plus faible après forte dispersion")
juger("B3 dispersion forte : valeur ; faible : élan des secteurs", g3)

# B4, B5
def tsmom(Ys, f, n=252, cout=3e-4, pret=.01):
    return panier([poche(Ys[c], mensuel(np.sign(douze(Ys[c], n)).fillna(0)), f, cout=cout, pret=pret) for c in Ys])
def moy(Ys, **k): return pd.concat([poche(Ys[c], mensuel(np.sign(douze(Ys[c], 252)).fillna(0)), 1, **k) for c in Ys], axis=1).mean(axis=1)
comparer("B4 tendance, marchés négligés", moy(E[ALT], cout=4e-4, pret=.015), "2017-12-31", "Sharpe du même ordre ou meilleur que la tendance classique")
juger("B4 tendance 12 mois sur 32 marchés négligés", lambda f: tsmom(E[ALT], f, cout=4e-4, pret=.015))
YS = pd.DataFrame({f"{a}-{b}": X[a] - X[b] for a, b in EC})
comparer("B5 tendance, écarts", moy(YS), "2017-12-31", "positif sur les facteurs long-court")
juger("B5 tendance 12 mois sur 19 écarts entre actifs", lambda f: tsmom(YS, f))

# B6
CR = {"actions": "SPY EFA EEM".split(), "taux": "IEF TLT BWX".split(), "devises": "FXE FXY FXB FXA FXC FXF".split(), "mat": "GLD SLV USO UNG DBA DBB".split()}
def g6(f=1, n=63, brutes=False):
    G = []
    for k, c in CR.items():
        s = np.sign(douze(E[c], n)); s = s.clip(upper=0) if k == "actions" else s
        G.append(pd.concat([poche(E[t], mensuel(s[t].fillna(0)), f, cout=2e-4, pret=.005) for t in c], axis=1).mean(axis=1))
    return pd.concat(G, axis=1).mean(axis=1) if brutes else panier(G)
comparer("B6 tendance de crise 3 mois", g6(brutes=True), "2018-12-31", "gagne dans les 8 grandes baisses 1985-2018")
juger("B6 tendance 3 mois, jamais acheteuse d'actions", g6)

# B7
s7 = mensuel(-np.sign(P["DX-Y.NYB"] / P["DX-Y.NYB"].shift(252) - 1).fillna(0))
comparer("B7 émergents contre US selon le dollar", (s7.shift(1) * (X.EEM - X.SPY)).fillna(0), "2022-12-31", "lien contemporain documenté, pas de gain annoncé")
juger("B7 EEM contre SPY selon le dollar sur 12 mois", lambda f: poche(X.EEM - X.SPY, s7, f, cout=4e-4, pret=.005))
