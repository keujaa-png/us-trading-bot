from outils import *
P = prix(list(dict.fromkeys(SECT + MOM13 + TSY + "VWO VEA VNQ BIL".split())))
X = P.pct_change(fill_method=None)
ecart = lambda t: X[t] - CASH

def corr_moy(x, n):
    """moyenne des corrélations deux à deux sur n séances"""
    z = []
    c = list(x.columns)
    for i in range(len(c)):
        for j in range(i): z.append(x[c[i]].rolling(n, min_periods=n).corr(x[c[j]]))
    return pd.concat(z, axis=1).mean(axis=1)

# A1
c20, c60 = corr_moy(X[SECT], 20), corr_moy(X[SECT], 60)
def s1(k=1.17): return -(c20 > k * c60).astype(float)
comparer("A1 corrélation qui accélère, vente seule", (s1().shift(1) * ecart("SPY")).fillna(0), "2026-10-31", "SPY + couverture : Sharpe 0,60 contre 0,52")
comparer("A1 SPY + couverture", ((1 + s1().shift(1)) * ecart("SPY")).fillna(0), "2026-10-31", "1022 % cumulés, Sharpe 0,60, perte -41 % ; SPY 823 %, 0,52")
print("  jours vendus :", int((s1() < 0).sum()), "par période :", [(a, int((s1()[a:b] < 0).sum())) for a, b in (("1999", "2010"), ("2011", "2018"), ("2019", "2026"))])
juger("A1 corrélation des secteurs qui accélère : SPY vendu", lambda f: poche(ecart("SPY"), s1(), f))

# A2
Xm = X[MOM13]
def w2(haut=4, court=.30, ns=(20, 250)):
    r = sum((P[MOM13] / P[MOM13].shift(21 * m) - 1).rank(axis=1) for m in (3, 6, 9, 12))
    r = r.where(P[MOM13].shift(252).notna()); n = r.notna().sum(axis=1)
    a = r.rank(axis=1, method="first")
    filt = (corr_moy(Xm, ns[0]) > corr_moy(Xm, ns[1])).astype(float)
    w = a.gt(n - haut, axis=0).astype(float) / haut - a.eq(1).astype(float).mul(filt, axis=0) * court
    return mens(w.where(n >= 8, 0))
W2 = w2(); g2 = lambda f=1: gain_poids(W2, Xm, f, 2e-4, .01)
comparer("A2 momentum 13 ETF filtré", g2(), "2023-02-28", "bat l'achat seul et l'équipondéré (chiffres en image)")
juger("A2 momentum 13 ETF, court filtré par corrélation", lambda f: panier([g2(f)]))

# A3
U3 = "SPY EEM IEF FXE GLD DBC".split()
def w3(ma=200, n=2, x=X[U3], p=P[U3]):
    b = (x < 0).rolling(n).sum().eq(n) & (p > p.rolling(ma).mean())
    return b.astype(float).div(b.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
W3 = w3(); g3 = lambda f=1: gain_poids(W3, X[U3], f, 1e-4)
comparer("A3 repli en tendance, 6 ETF", g3(), "2025-12-31", "Sharpe 0,95 (poids dynamiques, 1 jour)")
comparer("A3 brut de frais", gain_poids(W3, X[U3], 0), "2025-12-31", "idem")
juger("A3 repli de 2 jours au-dessus de la moyenne 200 j, 6 ETF", lambda f: panier([g3(f)]))

# A4
s4 = sum(((X.IEF > 0) & (X[t] < 0)).astype(float) for t in ("GLD", "USO", "SPY")) / 3
s4 = s4.where(X.USO.notna(), 0)
comparer("A4 retournement après stress", (s4.shift(1) * ecart("SPY") - s4.diff().abs() * 1e-4).fillna(0), "2025-09-30", "bon ratio gain/perte (chiffres en image)")
juger("A4 SPY le lendemain d'un stress avec Trésor en hausse", lambda f: poche(ecart("SPY"), s4, f))

# A5
s5 = mensuel(((P.GLD / P.GLD.shift(252) > 1) & (P.IEF / P.IEF.shift(252) > 1)).astype(float))
comparer("A5 or si or et Trésor montent", (s5.shift(1) * ecart("GLD") - s5.diff().abs() * 1e-4).fillna(0), "2025-09-30", "meilleur que l'or seul (chiffres en image)")
comparer("A5 or détenu en permanence (repère)", ecart("GLD").fillna(0), "2025-09-30", "-")
juger("A5 or quand or et Trésor 7-10 ans montent sur 12 mois", lambda f: poche(ecart("GLD"), s5, f))

# A6
SEM = FIN & I.month.isin([6, 12])
def w6(k=(3, 4)):
    r = (P[TSY] / P[TSY].shift(126) - 1).rank(axis=1, method="first").where(P[TSY].shift(126).notna().all(axis=1))
    w = r.isin(k).astype(float) / 2
    return w.where(SEM, np.nan).ffill().fillna(0)
W6 = w6()
g6 = lambda f=1: gain_poids(W6, X[TSY], f, 3.5e-4)
W6b = W6 - (W6.sum(axis=1) > 0).astype(float).to_numpy()[:, None] / 6
g6b = lambda f=1: gain_poids(W6b, X[TSY], f, 3.5e-4, .005)
comparer("A6a Trésor, échéances du milieu", g6(), "2025-12-31", "3,8 %/an, Sharpe 0,61 (taux sans risque = 0), perte -12 %")
comparer("A6b idem contre la moyenne des six", g6b(), "2025-12-31", "+1,2 %/an contre l'indice du Trésor")
juger("A6a ETF du Trésor classés au milieu, achat seul", lambda f: panier([g6(f)]))
juger("A6b ETF du Trésor classés au milieu contre les six", lambda f: panier([g6b(f)]))

# A10
OFF = "SPY IWM VWO VEA VNQ DBC IEF TLT".split()
Q = P.copy(); Q["BIL"] = (1 + X.BIL.fillna(CASH)).cumprod()
for a, b in (("VEA", "EFA"), ("VWO", "EEM")):
    r = X[a].fillna(X[b]); Q[a] = (1 + r.fillna(0)).cumprod().where(P[b].notna())
XQ = Q.pct_change(fill_method=None)
mom = sum(Q / Q.shift(21 * m) - 1 for m in (1, 3, 6, 12)) / 4
def w10(top=4):
    m = mom[OFF]; a = m.rank(axis=1, ascending=False)
    bon = (a <= top) & (m > 0); w = bon.astype(float) / top
    reste = 1 - w.sum(axis=1)
    risque = mom.TIP > 0
    w = w.mul(risque.astype(float), axis=0); reste = reste.where(risque, 1.)
    w = w.reindex(columns=OFF + ["BIL"]).fillna(0)
    ief = mom.IEF > mom.BIL
    w["IEF"] += reste * ief; w["BIL"] += reste * ~ief
    return mens(w.where(mom.TIP.notna() & m.notna().sum(axis=1).ge(6), 0))
W10 = w10(); g10 = lambda f=1: gain_poids(W10, XQ[W10.columns], f, 2e-4)
comparer("A10 HAA équilibré", g10(), "2022-12-31", "15,9 %/an depuis 1970, Sharpe 1,21, perte -10 % ; 8,5 %/an sur 2013-22")
juger("A10 HAA : TIP en alerte, 4 meilleurs ETF sur 8", lambda f: panier([g10(f)]))

# A12
x2 = X[["SPY", "IEF"]]
cs = x2.SPY.rolling(252).corr(x2.IEF); hs = P.SPY / P.SPY.shift(252) - 1
part = pd.Series(np.select([(cs > 0) & (hs > 0), (cs <= 0) & (hs > 0), (cs <= 0) & (hs <= 0), (cs > 0) & (hs <= 0)], [.6, .8, .4, 0.], np.nan), I).where(cs.notna() & hs.notna())
m12 = part[FIN].shift(1).reindex(I).ffill()                                         # un mois de retard, comme l'article
W12 = pd.DataFrame({"SPY": m12, "IEF": 1 - m12}).fillna(0)
W60 = pd.DataFrame({"SPY": .6, "IEF": .4}, index=I).where(m12.notna(), 0)
g12 = lambda f=1: gain_poids(W12, x2, f, 1e-4)
comparer("A12 régimes de corrélation", g12(), "2023-12-31", "10,1 %/an, Sharpe 0,76, perte -18 % (60/40 : 0,63, -28 %)")
comparer("A12 repère 60/40", gain_poids(W60, x2, 1, 1e-4), "2023-12-31", "9,0 %/an, 0,63")
juger("A12 60/40 piloté par la corrélation actions-obligations", lambda f: panier([g12(f)]))
