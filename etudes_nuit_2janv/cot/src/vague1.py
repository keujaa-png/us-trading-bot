from commun import *
import sys as _s
R = {}                                               # nom -> fonction du multiplicateur de frais
FM = FIN                                             # fin de mois
HEBDO = nouveaux(NC)

# --- Matières premières
part = lambda l, s: l / (l + s).replace(0, np.nan)
def m1():
    a = etf(M52(part(NCl, NCs)), MP).rank(axis=1); b = etf(M52(part(CMl, CMs)), MP).rank(axis=1)
    return jour(a - b)
R["M1 Pression de couverture (Basu-Miffre)"] = (lambda s: lambda f: classe(s, MP, 3, f, FM))(m1())
Q = (NCl - NCs).diff() / OI.shift(1)
R["M2 Prime de liquidité hebdo (Kang-Rouwenhorst-Tang)"] = (lambda s: lambda f: classe(s, MP, 3, f, HEBDO))(jour(-etf(Q, MP)))
zN = (NC - NC.rolling(156, min_periods=104).mean()) / NC.rolling(156, min_periods=104).std()
R["M3 Encombrement des spéculateurs, fort contre faible"] = (lambda s: lambda f: classe(s, MP, 3, f, FM))(jour(-etf(zN, MP)))
lo = np.log(OI.replace(0, np.nan)).rolling(4, min_periods=3).mean(); CRO = lo - lo.shift(52)
hy = jour(etf(CRO, MP).mean(axis=1).to_frame("x")).x
R["M4 Intérêt ouvert et matières premières (Hong-Yogo)"] = lambda f: poche(X.DBC, np.sign(hy).fillna(0), f, cout=3e-4, pret=.01)
R["M5 Intérêt ouvert matières premières contre obligations (Hong-Yogo)"] = lambda f: poche(X.IEF, -np.sign(hy).fillna(0), f)
R["M6 Extrêmes des fonds managed money à contre-pied"] = (lambda s: lambda f: chacun(s, MP, f))(jour(-seuils(rang(etf(MM, MP)), 90, 10)))
R["M7 Concentration des 4 plus gros vendeurs"] = (lambda s: lambda f: classe(s, MP, 3, f, FM))(jour(etf(M52(CONC), MP)))
def evt(x):                                          # garde l'événement 2 relevés
    return x.where(x.ne(0)).ffill(limit=1).fillna(0)
dO = OI.diff() / OI.shift(1)
bas = lambda x, q: (x <= x.rolling(52, min_periods=40).quantile(q)) & x.notna()
haut = lambda x, q: (x >= x.rolling(52, min_periods=40).quantile(q)) & x.notna()
Pr = P.reindex(P.index.union(OI.index)).ffill(limit=3).reindex(OI.index); dP = Pr.pct_change(fill_method=None)
m8 = evt(-np.sign(dP[MP]).fillna(0) * bas(etf(dO, MP), .10))
R["M8 Débouclage forcé (chute de l'intérêt ouvert)"] = (lambda s: lambda f: chacun(s, MP, f))(jour(m8, 9))

# --- Actions
a1 = jour(seuils(rang(NC[["VX"]]), 80, 20)).VX
R["A1 Spéculateurs sur le VIX, à contre-pied, sur SPY"] = lambda f: poche(X.SPY, a1.fillna(0), f)
R["A2 Suivre les dealers sur indices"] = (lambda s: lambda f: chacun(s, ACT, f))(jour(seuils(rang(etf(DL, ACT)), 80, 20)))
Of = fin["open_interest_all"]; AMn = fin["asset_mgr_positions_long"] - fin["asset_mgr_positions_short"]
R["A3 Achat après réduction brutale des gérants"] = (lambda s: lambda f: chacun(s, ACT, f))(jour(evt(bas(etf(AMn.diff() / Of.shift(1), ACT), .10).astype(float)), 9))
R["A4 Désaccord gérants - fonds à levier, indices"] = (lambda s: lambda f: chacun(s, ACT, f))(jour(-seuils(rang(etf(AM - LF, ACT)), 80, 20)))
SPEC = M52((NCl - NCs) / (NCl + NCs).replace(0, np.nan))
I4 = ACT + ["DIA"]
R["A5 Pression spéculative entre indices, 1 contre 1"] = (lambda s: lambda f: classe(s, I4, 1, f, FM))(jour(etf(SPEC, I4)))

# --- Taux
t1 = np.sign(jour(NC[["FF"]].rolling(4, min_periods=3).mean()).FF).fillna(0)
R["T1 Spéculateurs fed funds suivis sur le 2 ans (Piazzesi-Swanson)"] = lambda f: poche(X.SHY, t1, f, maxi=4.)
R["T2 Suivre les dealers sur le Trésor"] = (lambda s: lambda f: chacun(s, OBL, f))(jour(seuils(rang(etf(DL, OBL)), 80, 20)))
R["T3 Gérants trop investis en durée, à contre-pied"] = (lambda s: lambda f: chacun(s, OBL, f))(jour(-seuils(rang(etf(AM, OBL)), 80, 20)))

# --- Devises
R["D1 Pression spéculative entre devises, 2 contre 2"] = (lambda s: lambda f: classe(s, DEV, 2, f, FM))(jour(etf(SPEC, DEV)))
R["D2 Devises encombrées à contre-pied"] = (lambda s: lambda f: chacun(s, DEV, f))(jour(-seuils(rang(etf(NC, DEV)), 90, 10)))

# --- Tous marchés
qt = etf(Q, TOUT)
R["X1 Prime de liquidité hebdo, chacun pour soi, 25 marchés"] = (lambda s: lambda f: chacun(s, TOUT, f))(jour(bas(qt, .2).astype(float) - haut(qt, .2).astype(float), 9))
cash12 = CASH.rolling(252).sum()
TR = np.sign(P[TOUT].pct_change(252, fill_method=None).sub(cash12, axis=0)).fillna(0)
p3 = jour(rang(etf(NC, TOUT)))
R["X2 Tendance 12 mois coupée si spéculateurs entassés"] = (lambda s: lambda f: chacun(s, TOUT, f))(TR.where(~((TR > 0) & (p3 > 80) | (TR < 0) & (p3 < 20)), 0).where(p3.notna(), 0))
def briese(p):
    o = {}
    for c in p:
        h, v, e = np.zeros(len(p)), p[c].to_numpy(), 0
        for i, q in enumerate(v):
            if q != q: e = 0
            elif q >= 90: e = 1
            elif q <= 10: e = -1
            elif e > 0 and q <= 50 or e < 0 and q >= 50: e = 0
            h[i] = e
        o[c] = pd.Series(h, p.index)
    return pd.DataFrame(o)
R["X3 Indice COT des commerciaux (Briese)"] = (lambda s: lambda f: chacun(s, TOUT, f))(jour(briese(rang(etf(CM, TOUT)))))
R["X4 Contre les petits porteurs"] = (lambda s: lambda f: chacun(s, TOUT, f))(jour(-seuils(rang(etf(NR, TOUT)), 90, 10)))
R["X5 Délaissés contre encombrés, toutes classes, 5 contre 5"] = (lambda s: lambda f: classe(s, TOUT, 5, f, FM))(-p3)
cr = jour(etf(CRO, TOUT))
R["X6 Tendance 12 mois confirmée par l'intérêt ouvert"] = (lambda s: lambda f: chacun(s, TOUT, f))(TR.where(cr > 0, 0))
pn = rang(NC)
ra = pd.concat([pn[["AUD", "CAD", "HG", "CL", "SP", "NQ"]], 100 - pn[["JPY", "CHF", "GC", "VX", "T10"]]], axis=1).mean(axis=1, skipna=False)
x7 = jour(-seuils(rang(ra.to_frame("x")), 80, 20)).x
R["X7 Appétit pour le risque des spéculateurs, sur SPY"] = lambda f: poche(X.SPY, x7.fillna(0), f)

if __name__ == "__main__":
    import os; os.chdir(A)
    assert len(R) == 25, len(R)
    for n, g in R.items():
        juger("COT " + n, g)
