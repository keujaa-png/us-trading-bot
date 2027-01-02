"""Vague 1 : 25 règles de REGLES.md, telles qu'écrites. Un essai chacune."""
from base import *
RO, PR = .0008, .003
OB = lambda s, t="IEF": (lambda f: poche(ex(t), s, f, roulement=RO))
AC = lambda s: (lambda f: poche(ex("SPY"), s, f, roulement=RO))
EC = lambda y, s: (lambda f: poche(y, s, f, cout=2e-4, pret=PR))
S = lambda a: pd.Series(a, I)
IDEES = {}

def zech(d, col, n=12):
    """écart à l'histoire des n adjudications précédentes de même échéance"""
    g = d.groupby("ech")[col]
    m = g.transform(lambda x: x.shift(1).rolling(n, min_periods=6).mean()); s = g.transform(lambda x: x.shift(1).rolling(n, min_periods=6).std())
    return ((d[col] - m) / s).clip(-2, 2)
def parjour(dates, v, fen):
    """moyenne des scores tombés dans les `fen` dernières séances"""
    k = jour(dates); ok = (k < len(I)) & np.isfinite(np.asarray(v, float))
    s, n = np.zeros(len(I)), np.zeros(len(I))
    np.add.at(s, k[ok], np.asarray(v, float)[ok]); np.add.at(n, k[ok], 1)
    s, n = S(s).rolling(fen, min_periods=1).sum(), S(n).rolling(fen, min_periods=1).sum()
    return (s / n.replace(0, np.nan)).fillna(0)
A = adj()
L = A[A.ech.isin([5, 7, 10, 20, 30])].copy()
for c in ("bid_to_cover_ratio", "high_yield", "avg_med_yield", "primary_dealer_accepted", "comp_accepted"):
    L[c] = pd.to_numeric(L[c], errors="coerce")
L = L[L.bid_to_cover_ratio.notna()].copy()
L["disp"] = L.high_yield - L.avg_med_yield; L["part"] = L.primary_dealer_accepted / L.comp_accepted
L["score"] = pd.concat([zech(L, "bid_to_cover_ratio"), -zech(L, "disp")], axis=1).mean(axis=1)
IDEES["T01 demande à l'adjudication"] = OB(b1(parjour(L.auction_date, L.score, 5)))
M = L[L.part.notna()].copy()
IDEES["T02 part des primary dealers"] = OB(b1(parjour(M.auction_date, zech(M, "part"), 10)))

w = lit("WMTSECL1"); w = w[w > 0]
IDEES["T03 banques centrales étrangères"] = OB(np.sign(sur(z(w.diff(13), 156, 104), 2)).fillna(0))
Q = dealers(); charge = 4 * Q.a3_6 + 7.5 * Q.a6_11 + 16 * Q.a11
IDEES["T04 stock des dealers"] = OB(b1(sur(z(charge, 156, 104), 7)).fillna(0))
ZT = pd.DataFrame({"IEI": z(Q.a3_6, 156, 104), "IEF": z(Q.a6_11, 156, 104), "TLT": z(Q.a11, 156, 104)}).dropna()
haut, bas = sur(ZT.idxmax(axis=1), 7), sur(ZT.idxmin(axis=1), 7)
def choix(haut, bas, titres):
    """long `haut`, vendeur `bas`, à agitation égale ; rend y (par 5 % d'agitation par patte), déjà décalé : y[t] utilise le choix de t-1"""
    W = pd.DataFrame({t: .05 / vol(ex(t)) * ((haut == t).astype(float) - (bas == t).astype(float)) for t in titres})
    return W
def jambes(W, f, **k):
    """portefeuille de poids W (décidés en t), frais 1 pb sur chaque échange au-delà de 10 % de la taille, puis ramené à 5 % d'agitation"""
    W = W.fillna(0); H = W.copy(); a = H.to_numpy().copy()
    for t in range(1, len(a)):
        if np.array_equal(np.sign(a[t]), np.sign(a[t - 1])) and np.abs(a[t] - a[t - 1]).sum() < .25 * np.abs(a[t - 1]).sum():
            a[t] = a[t - 1]
    H = pd.DataFrame(a, I, W.columns)
    G = pd.concat({t: ex(t) for t in W}, axis=1).fillna(0)
    g = (H.shift(1) * G).sum(axis=1) - H.diff().abs().sum(axis=1) * 1e-4 * f - H.shift(1).abs().sum(axis=1) / 2 * PR / 252 * f
    return panier([g.where(g.ne(0).cumsum() > 0)])
W5 = choix(haut, bas, ["IEI", "IEF", "TLT"])
IDEES["T05 stock des dealers par échéance"] = lambda f: jambes(W5, f)

A["dur"] = A.ech.map({2: 1.9, 3: 2.8, 5: 4.5, 7: 6.2, 10: 8.3, 20: 13.5, 30: 17.5}); A["re"] = A.reopening.eq("Yes")
moy = A.groupby(["ech", "re"]).offering_amt.transform(lambda x: x.shift(1).rolling(3, min_periods=3).mean())
A["surp"], A["base"] = A.dur * (A.offering_amt - moy), A.dur * moy
k = jour(A.announcemt_date); ok = (k < len(I)) & A.surp.notna()
su, ba = np.zeros(len(I)), np.zeros(len(I)); np.add.at(su, k[ok], A.surp[ok]); np.add.at(ba, k[ok], A.base[ok])
r = S(su).rolling(20).sum() / S(ba).rolling(20).sum().replace(0, np.nan)
IDEES["T06 surprise d'offre"] = OB((-np.sign(r.where(r.abs() > .01, 0))).fillna(0))

nl = (lit("WALCL") - lit("WTREGEN") - 1e3 * lit("RRPONTSYD").reindex(lit("WALCL").index, method="ffill")).dropna()
IDEES["T07 liquidité nette"] = AC(np.sign(sur(nl.diff(13), 2)).fillna(0))
fc, tout = tga()
res = lit("WRESBAL")
x8 = sur(fc).diff(10).shift(2) / sur(res, 2)
IDEES["T08 compte du Trésor rapide"] = AC(b1(-z(x8, 252)).fillna(0))
def cumul(s, n):                                                                   # somme des n dernières séances de données quotidiennes, alignée sur I
    c = s.cumsum(); return sur(c).diff(n)
deficit = (dette().reindex(tout.index).fillna(0) - tout.diff().fillna(0))
d65 = cumul(deficit, 65)
IDEES["T09 impulsion budgétaire"] = AC(np.sign((d65 - d65.shift(252)).shift(2)).fillna(0))
ior = pd.concat([lit("IOER"), lit("IORB")]); e10 = (sur(repo()) - sur(ior))
t10 = e10.rolling(5).median() - e10.rolling(60).median()
IDEES["T10 tension repo"] = AC(-(t10.shift(2) > .05).astype(float))
trim = pd.Series(I.to_period("Q"), I); u = pd.Series(1, I)
rg = u.groupby(trim.to_numpy()).cumsum(); rs = u[::-1].groupby(trim.to_numpy()[::-1]).cumsum()[::-1]
s11 = ((rg.shift(-1) <= 5).astype(float) - (rs.shift(-1) <= 5).astype(float))
yl, ym = couvert("LQD", "IEF"), couvert("MBB", "IEF")
IDEES["T11 fin de trimestre des dealers"] = lambda f: (poche(yl, s11, f, cout=2e-4, pret=PR) + poche(ym, s11, f, cout=2e-4, pret=PR)) / 2

bm = ex("MBB").rolling(63, min_periods=63).cov(ex("IEF")) / ex("IEF").rolling(63, min_periods=63).var()
IDEES["T12 duration des MBS"] = OB(b1(z(bm, 756)).fillna(0))
y10 = sur(lit("DGS10"), 1); d20 = y10.diff(20)
ev = pd.Series(np.where(d20 < -.30, 1., np.where(d20 > .30, -1., np.nan)), I)
IDEES["T13 flux de convexité"] = OB(ev.ffill(limit=9).fillna(0))
pm = lit("MORTGAGE30US"); ref = (sur(lit("DGS5"), 1) + sur(lit("DGS10"), 1)) / 2
sp = sur(pm, 1) - ref; sp = sp[FIN | True]
hebd = sp.reindex(sur(pd.Series(pm.index, pm.index), 1).drop_duplicates().index)   # une valeur par publication
s14 = (hebd > hebd.rolling(52, min_periods=40).mean()).astype(float).where(hebd.rolling(52, min_periods=40).mean().notna(), 0)
IDEES["T14 écart hypothécaire"] = EC(ym, s14.reindex(I).ffill().fillna(0))
mo = P["^MOVE"].shift(1)
s15 = ((mo > mo.rolling(252, min_periods=126).mean()) & (mo < mo.rolling(21, min_periods=15).mean())).astype(float)
IDEES["T15 MBS après un pic de MOVE"] = EC(ym, s15)

rv = y10.diff().rolling(21, min_periods=15).std() * 100 * 252 ** .5; ra = mo / rv
md = ra.rolling(252, min_periods=126).median()
IDEES["T16 prime de variance des taux"] = OB(pd.Series(np.where(ra > md, 1., -1.), I).where(md.notna(), 0))
dv = np.log(P["^MOVE"]).diff(20) - np.log(P["^VIX"]).diff(20); zd = z(dv, 252).shift(1)
ev = pd.Series(np.where(zd > 1, -1., np.where(zd < -1, 1., np.nan)), I)
IDEES["T17 MOVE en avance sur les actions"] = AC(ev.ffill(limit=9).fillna(0))

def cp():
    g = gsw()[["1971-08", "2100"][0]:][list(range(1, 11))].dropna()
    m = g.groupby(g.index.to_period("M")).last()                                    # fin de mois
    n = np.arange(1, 11)
    lp = -m * n                                                                     # log prix
    f = pd.DataFrame({"y1": m[1], "f3": lp[2] - lp[3], "f5": lp[4] - lp[5]})
    rx = lp[9].shift(-12) - lp[10] - m[1]                                           # gain excédentaire à 12 mois du 10 ans, daté du départ
    prev = {}
    for i in range(120, len(m)):
        a, b = f.iloc[:i - 11], rx.iloc[:i - 11]                                    # gains déjà réalisés au mois i
        q = np.linalg.lstsq(np.c_[np.ones(len(a)), a], b, rcond=None)[0]
        prev[m.index[i]] = q @ np.r_[1, f.iloc[i]]
    p = pd.Series(prev); s = b1(p / p.expanding(36).std())
    return s, p
sc, pc = cp()
s18 = pd.Series(sc.to_numpy(), sc.index.to_timestamp("M").normalize())
s18 = s18.reindex(s18.index.union(I)).ffill().reindex(I).shift(6)
IDEES["T18 Cochrane-Piazzesi glissant"] = OB(s18.fillna(0))

T = {n: sur(lit(f"DGS{n}"), 1) for n in (1, 2, 3, 5, 7, 10, 20, 30)}; c3 = sur(lit("DGS3MO"), 1)
points = {"SHY": (T[2], T[2] - T[1], 1.85), "IEI": (T[5] * .75 + T[3] * .25, (T[5] - T[3]) / 2, 4.2), "IEF": ((T[7] + T[10]) / 2, (T[10] - T[7]) / 3, 7.4), "TLT": ((T[20] + T[30]) / 2, (T[30] - T[20]) / 10, 16.5)}
cr = pd.DataFrame({t: (y - c3 + du * p) / (du * y.diff().rolling(252, min_periods=126).std() * 252 ** .5) for t, (y, p, du) in points.items()})
cr = cr.where(X[list(points)].notna().rolling(63).sum().ge(63))
plein = cr.notna().all(axis=1)
h19 = cr.where(plein, np.nan).fillna(-9).idxmax(axis=1).where(plein & FIN).ffill(); b19 = cr.fillna(9).idxmin(axis=1).where(plein & FIN).ffill()
W19 = choix(h19, b19, list(points))
IDEES["T19 portage et descente neutre"] = lambda f: jambes(W19, f)

F = T[20] - (T[10] + T[30]) / 2
def deuxbetas(a, b, c, n=126):
    A_, B, C = ex(a), ex(b), ex(c); r = lambda u, v: u.rolling(n, min_periods=80).cov(v)
    bb, cc, bc, ab, ac = r(B, B), r(C, C), r(B, C), r(A_, B), r(A_, C); de = bb * cc - bc ** 2
    return ((ab * cc - ac * bc) / de).shift(1), ((ac * bb - ab * bc) / de).shift(1)
u1, u2 = deuxbetas("TLH", "IEF", "TLT"); yf20 = ex("TLH") - u1 * ex("IEF") - u2 * ex("TLT")
IDEES["T20 vingt ans orphelin"] = EC(yf20, b1(z(F, 252)).fillna(0))
ef = sur(lit("EFFR"), 2); de = ef - ef.shift(126); s21 = pd.Series(np.where(de < -.10, 1., np.where(de > .10, -1., 0.)), I)
yc, brut_c = duel("SHY", "IEF")
IDEES["T21 courbe selon la Fed"] = lambda f: poche(yc, s21, f, cout=4e-4, pret=.0, roulement=.004)
bk = sur(lit("T10YIE"), 1); yt = couvert("TIP", "IEF")
IDEES["T22 point mort, retour"] = EC(yt, b1(-z(bk, 252)).fillna(0))

wh = cumul(retenues(), 60); gr = wh / wh.shift(252) - 1
IDEES["T23 retenues à la source"] = OB((-np.sign((gr - gr.shift(60)).shift(2))).fillna(0))
mm = pd.Series(I.month, I)
s24 = -((mm.shift(-1).isin([1, 5, 9])) & (RANG.shift(-1) <= 10)).astype(float) + ((mm.shift(-1).isin([8, 12])) & (RESTE.shift(-1) <= 10)).astype(float)
IDEES["T24 émissions d'entreprises"] = EC(yl, s24)
ms = mm.shift(-1); IDEES["T25 automne obligataire"] = OB(ms.isin([8, 9, 10, 11]).astype(float) - ms.isin([2, 3, 4, 5]).astype(float))

if __name__ == "__main__":
    # contrôle de forme seulement (aucun résultat) : part du temps investi, début
    for n, g in IDEES.items():
        r = g(1); d = r[r.ne(0)].index
        print(f"{n:42s} début {d[0].date()}  jours actifs depuis 2011 {(r['2011':] != 0).mean():.0%}  agitation {r['2011':].std() * 252 ** .5:.1%}")
