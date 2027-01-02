from outils import *
import io, zipfile
P = prix("SPY IEF UUP DBC TLT LQD IWM IWD IWF QUAL MTUM DX-Y.NYB ^GSPC HG=F".split()); X = P.pct_change(fill_method=None)
ecart = lambda t: X[t] - CASH
def fr(s): return pd.to_numeric(pd.read_csv(f"data/{s}.csv", index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()
jour = lambda s: s.reindex(s.index.union(I)).ffill().reindex(I)

# ---------- A8 tendance économique (États-Unis)
xl = pd.ExcelFile("data/meanLevel.xlsx")
rg, cp = xl.parse("RGDP").apply(pd.to_numeric, errors="coerce"), xl.parse("CPI").apply(pd.to_numeric, errors="coerce")
dq = lambda d: pd.to_datetime(dict(year=d.YEAR.astype(int), month=d.QUARTER.astype(int) * 3 - 1, day=1)) + pd.offsets.MonthEnd(0)   # fin du 2e mois du trimestre
cro = pd.Series((rg.RGDP6 / rg.RGDP2 - 1).to_numpy(), dq(rg)); inf = pd.Series(cp[["CPI3", "CPI4", "CPI5", "CPI6"]].mean(axis=1).to_numpy(), dq(cp))
th = pd.DataFrame({"croissance": jour(cro.diff(4).dropna()), "inflation": jour(inf.diff(4).dropna()),
                   "dollar": P["DX-Y.NYB"] / P["DX-Y.NYB"].shift(252) - 1, "taux": jour(fr("DGS2")).shift(1).diff(252),
                   "humeur": ecart("SPY").rolling(252).sum()})
SIG = {"SPY": (1, -1, -1, -1, 1), "IEF": (-1, -1, 1, -1, -1), "UUP": (1, 1, -1, 1, 1), "DBC": (1, 1, -1, -1, 1)}
def g8(f=1, themes=range(5)):
    s = np.sign(th)
    return panier([poche(ecart(a), mensuel(sum(s.iloc[:, k] * v[k] for k in themes) / len(list(themes))), f, cout=2e-4) for a, v in SIG.items()])
(comparer if "tout" in sys.argv else lambda *a: None)("A8 tendance économique, 4 actifs", g8(), "2022-12-31", "positif dans toutes les classes selon le résumé AQR (PDF inaccessible, aucun chiffre vérifié)")
for k, n in enumerate(th): print("   thème", n, ":", stats(g8(1, [k]), "2011"))
(juger if "tout" in sys.argv else lambda *a: None)("A8 tendance économique : croissance, inflation, dollar, taux, humeur", g8)

# ---------- A9 régimes
def ken(z, skip):
    t = zipfile.ZipFile(z).read(zipfile.ZipFile(z).namelist()[0]).decode("latin1").splitlines()
    i = next(k for k, l in enumerate(t) if l.startswith(",")); L = [t[i]]
    for l in t[i + 1:]:
        if not l.strip() or not l.split(",")[0].strip().isdigit(): break
        L.append(l)
    return pd.read_csv(io.StringIO("\n".join(L)), index_col=0).apply(pd.to_numeric) / 100
f5m, mom_m = ken("data/F-F_Research_Data_5_Factors_2x3_CSV.zip", 0), ken("data/F-F_Momentum_Factor_CSV.zip", 0)
FM = f5m[["Mkt-RF", "SMB", "HML", "RMW", "CMA"]].join(mom_m.iloc[:, 0].rename("MOM")); FM.index = pd.PeriodIndex(FM.index.astype(str), freq="M")
f5d, mom_d = ken("data/F-F_Research_Data_5_Factors_2x3_daily_CSV.zip", 0), ken("data/F-F_Momentum_Factor_daily_CSV.zip", 0)
FJ = f5d[["Mkt-RF", "SMB", "HML", "RMW", "CMA"]].join(mom_d.iloc[:, 0].rename("MOM")); FJ.index = pd.to_datetime(FJ.index.astype(str)); RFj = f5d.RF; RFj.index = FJ.index
mth = lambda s: s.groupby(s.index.to_period("M")).last()
sp = (1 + FJ["Mkt-RF"] + RFj).cumprod()                                              # marché total, dividendes compris, à la place du S&P 500 (1963+)
cu = pd.read_excel("data/cmo.xlsx", sheet_name="Monthly Prices", header=None).iloc[6:, [0, 64]].dropna(); cu = pd.Series(pd.to_numeric(cu[64], errors="coerce").to_numpy(), pd.PeriodIndex([str(v).replace("M", "-") for v in cu[0]], freq="M"))
hg = P["HG=F"].groupby(I.to_period("M")).mean(); cu = pd.concat([cu, hg[hg.index > cu.index[-1]] * (cu.iloc[-1] / hg[cu.index[-1]])])
oil = mth(fr("WTISPLC")); oil = pd.concat([oil, pd.Series(dtype=float)])
t3, t10 = mth(fr("TB3MS")), mth(fr("GS10"))
vol = FJ["Mkt-RF"].rolling(21).std() * 252 ** .5 * 100; vx = fr("VIXCLS"); vx = pd.concat([vol[vol.index < vx.index[0]], vx]); vx = mth(vx)
dy = -fr("DGS10").diff(); cb = pd.concat([FJ["Mkt-RF"], dy], axis=1, join="inner").dropna(); cb = mth(cb.iloc[:, 0].rolling(756).corr(cb.iloc[:, 1]))
V = pd.concat({"sp": np.log(mth(sp)), "pente": t10 - t3, "oil": np.log(oil), "cu": np.log(cu.astype(float)), "t3": t3, "vix": vx, "cb": cb}, axis=1).sort_index()
V = V.loc["1963":].ffill(limit=2)
D = V.diff(12); ZV = (D / D.rolling(120, min_periods=60).std()).clip(-3, 3)
def signes(FM, q=.2, excl=36):
    z = ZV.dropna(); S = {}
    suiv = FM.shift(-1)
    for m in z.index[z.index >= "1985-01"]:
        h = z.loc[:m - excl]
        if len(h) < 60: continue
        d = ((h - z.loc[m]) ** 2).sum(axis=1) ** .5
        pr = d.nsmallest(int(round(q * len(d)))).index
        S[m] = np.sign(suiv.reindex(pr).mean())
    return pd.DataFrame(S).T
S9 = signes(FM)
r9 = (S9.shift(1) * FM).mean(axis=1).dropna(); lg = FM.reindex(r9.index).mean(axis=1)
sm = lambda r: r.mean() / r.std() * 12 ** .5
t = f"  [A9a régimes, six facteurs Ken French, mensuel] annoncé : bien mieux que les facteurs tenus en permanence (1985-2024)\n     1985-2024 : Sharpe {sm(r9[:'2024']):+.2f} (facteurs tenus : {sm(lg[:'2024']):+.2f}) | 1985-2010 {sm(r9[:'2010']):+.2f} ({sm(lg[:'2010']):+.2f}) | 2011-2024 {sm(r9['2011':'2024']):+.2f} ({sm(lg['2011':'2024']):+.2f}) | APRÈS 2025-oct. 2026 {sm(r9['2025':]):+.2f} ({sm(lg['2025':]):+.2f})"
print(t)
per = I.to_period("M")
def quot(S):
    d = S.copy(); d.index = [I[per == m][-1] if (per == m).any() else pd.NaT for m in S.index]
    d = d[d.index.notna()]
    return d.reindex(I).ffill().fillna(0)
Fj = FJ.reindex(I)
(juger if "tout" in sys.argv else lambda *a: None)("A9a régimes semblables : six facteurs Ken French (indicatif)", lambda f: panier([(gain_poids(quot(S9) / 6, Fj, f, 1e-3, .0, cash=False))]))
FE = pd.DataFrame({"Mkt-RF": ecart("SPY"), "SMB": X.IWM - X.SPY, "HML": X.IWD - X.IWF, "RMW": X.QUAL - X.SPY, "MOM": X.MTUM - X.SPY})
def g9b(f=1, S=None):
    s = quot(S9 if S is None else S)[FE.columns].where(FE.notna(), 0); n = FE.notna().sum(axis=1).clip(lower=1)
    return gain_poids(s.div(n, axis=0), FE, f, 2e-4, .005, cash=False)
(comparer if "tout" in sys.argv else lambda *a: None)("A9b régimes, facteurs en ETF", g9b(), "2024-12-31", "-")
(juger if "tout" in sys.argv else lambda *a: None)("A9b régimes semblables : facteurs en ETF", lambda f: panier([g9b(f)]))

# ---------- A11 SACEVS
sh = pd.read_excel("/tmp/nuit/shiller.xls", sheet_name="Data", header=7)[["Date", "E"]].dropna(); sh = sh[pd.to_numeric(sh.E, errors="coerce").notna()]
be = pd.Series(pd.to_numeric(sh.E).to_numpy(), pd.PeriodIndex([f"{int(v)}-{int(round((v % 1) * 100)):02d}" for v in sh.Date.astype(float)], freq="M"))
pr = fr("CP"); pr = pr.groupby((pr.index + pd.DateOffset(months=2)).to_period("M")).last().resample("M").ffill()      # bénéfices nationaux après impôts : prolongent après la fin du fichier
fin_e = be.index[-1]; suite = pr[pr.index > fin_e]; be = pd.concat([be, suite * (be.iloc[-1] / pr[fin_e])])
be = be.reindex(pd.period_range(be.index[0], "2026-12", freq="M")).ffill().shift(3)
spm = P["^GSPC"].groupby(per).last(); 
gs = pd.read_excel("/tmp/nuit/shiller.xls", sheet_name="Data", header=7)[["Date", "P"]].dropna(); gs = gs[pd.to_numeric(gs.P, errors="coerce").notna()]
pp = pd.Series(pd.to_numeric(gs.P).to_numpy(), pd.PeriodIndex([f"{int(v)}-{int(round((v % 1) * 100)):02d}" for v in gs.Date.astype(float)], freq="M")); pp = spm.combine_first(pp)
b10, b3, ba = mth(fr("DGS10")), mth(fr("DTB3")), mth(fr("BAA"))
PR = pd.concat({"TLT": b10 - b3, "LQD": ba - b10, "SPY": 100 * be / pp - b10}, axis=1).loc["1989-03":].ffill(limit=2).dropna()
zz = ((PR - PR.expanding(24).mean()) / PR.expanding(24).std()).dropna()
best = zz.idxmax(axis=1).where(zz.max(axis=1) > 0, "CASH")
W = quot(pd.DataFrame({k: best.eq(k).astype(float) for k in ("TLT", "LQD", "SPY")}))
print("  A11 part du temps depuis 2011 :", W["2011":].mean().round(2).to_dict())
g11 = lambda f=1: gain_poids(W, X[["TLT", "LQD", "SPY"]], f, 2e-4)
comparer("A11 SACEVS meilleure valeur", g11(), "2015-03-31", "13,7 %/an (sept. 2002 - mars 2015, sans frais)")
juger("A11 SACEVS : SPY, LQD ou TLT selon la prime la plus sous-évaluée", lambda f: panier([g11(f)]))

# ---------- A13 ETF spécialisés récents
T = prix(THEMES); XT = T.pct_change(fill_method=None)
age = T.notna().cumsum()                                                             # séances depuis la première cotation
vieux = T.loc[:"1999-02"].notna().any()
elig = (age >= 21) & (age <= 1260) & ~vieux & XT.notna()
def g13(f=1, agemax=1260, pret=.03, hedge=("SPY", "IWM", "QQQ"), dit=False):
    el = (age >= 21) & (age <= agemax) & ~vieux & XT.notna(); n = el.sum(axis=1)
    w = mens(el.astype(float).div(n.where(n >= 5), axis=0).fillna(0))
    w = w.where(XT.notna(), 0)
    b = (w.shift(1) * XT.fillna(0)).sum(axis=1) - w.shift(1).sum(axis=1) * CASH
    act = w.shift(1).sum(axis=1) > .5; b = b.where(act)
    H = prix(list(hedge)).pct_change(fill_method=None).sub(CASH, axis=0)
    be = pd.DataFrame(np.nan, index=I, columns=H.columns)
    d = pd.concat([b.rename("y"), H], axis=1)
    for t in np.flatnonzero(FIN.to_numpy()):
        z = d.iloc[max(0, t - 251):t + 1].dropna()
        if len(z) >= 120: be.iloc[t] = np.linalg.lstsq(np.c_[np.ones(len(z)), z[H.columns]], z.y, rcond=None)[0][1:]
    be = be.ffill()
    h = be.shift(1)
    g = -b + (h * H).sum(axis=1, min_count=1) - w.diff().abs().sum(axis=1) * 3e-4 * f - be.diff().abs().sum(axis=1) * 1e-4 * f - pret / 252 * f
    if dit:
        print("  A13 nombre d'ETF vendus en fin d'année :", {y: int(n[str(y)].iloc[-1]) for y in range(2005, 2027)})
        print("  A13 pentes moyennes :", be["2011":].mean().round(2).to_dict())
    return g.where(h.notna().all(axis=1) & act).fillna(0)
comparer("A13 ETF spécialisés de moins de 5 ans vendus", g13(dit=True), "2019-12-31", "environ -6 %/an d'écart corrigé du risque pour ces ETF (-30 % sur 5 ans)")
comparer("A13 sans frais d'emprunt", g13(pret=0.), "2019-12-31", "-")
g = g13(); print("   par an :", (100 * g.groupby(I.year).sum()).round(1).to_dict())
juger("A13 ETF spécialisés récents vendus, risque couvert", lambda f: panier([g13(f)]))
