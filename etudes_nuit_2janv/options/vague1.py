import sys; sys.path.insert(0, "/tmp/nuit/kit"); sys.path.insert(0, "/tmp/nuit/agents/options")
from juge import *
from vxoutils import *
import pickle, glob
ETF = ["SPY","QQQ","IWM","DIA","EEM","EWZ","GLD","SLV","USO","GDX","TLT","IEF","SPLV","SPHB"]
SECT = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
P = prix(ETF + SECT); R = P.pct_change(fill_method=None); X = R.sub(CASH, axis=0)
rang = lambda s, n=252: s.rolling(n, min_periods=int(.8 * n)).rank(pct=True)
med = lambda s, n=252: s.rolling(n, min_periods=int(.8 * n)).median()
vr = lambda r, n=21: (r ** 2).rolling(n, min_periods=int(.9 * n)).mean() * 252 * 1e4            # en points de VIX au carré
def medmois(s, n=60, mini=36):
    """s > médiane de ses n dernières fins de mois, décidé en fin de mois"""
    m = s[FIN.to_numpy()].dropna(); b = (m > m.rolling(n, min_periods=mini).median()).where(m.rolling(n, min_periods=mini).count() >= mini)
    return b.astype(float).reindex(I).where(FIN.to_numpy()).ffill().fillna(0)
IDEES = {}
def essai(nom, actif=None):
    def d(fn): IDEES[nom] = (fn, actif); return fn
    return d
for a in ("SPY", "TLT", "GLD"):
    IDEES[f"TEMOIN toujours long {a}"] = ((lambda a: lambda f: poche(X[a], pd.Series(1., I), f))(a), a)
G, DX = S.GEX.shift(1), S.DIX.shift(1)                                                             # publiés le soir : +1 séance
s1 = (G < 0).astype(float)
IDEES["01 GEX negatif : SPY long"] = (lambda f: poche(X.SPY, s1, f), "SPY")
s2 = (rang(DX.rolling(5).mean()) > .8).astype(float)
IDEES["02 DIX eleve : SPY long"] = (lambda f: poche(X.SPY, s2, f), "SPY")
s3 = np.sign(R.SPY) * np.where(G < 0, 1., np.where(G > med(G), -1., 0.))
IDEES["03 gamma : suivre ou contrer SPY 1 jour"] = (lambda f: poche(X.SPY, s3.fillna(0), f), None)
bas = (S.GEX < med(S.GEX)).astype(float).where(med(S.GEX).notna())
mult = (bas - .5).shift(2).fillna(0)                                                               # GEX de l'avant-veille
IDEES["04 zone de bruit selon GEX"] = (lambda f: mult * (ROBOT.zone - (f - 1) * 2e-4 * (ROBOT.zone != 0)), None)
IDEES["05 achat du soir selon GEX"] = (lambda f: mult * (ROBOT.soir - (f - 1) * 2e-4 * (ROBOT.soir != 0)), None)
s6 = medmois(S.VIX ** 2 - vr(R.SPY)); IDEES["06 prime de variance S&P"] = (lambda f: poche(X.SPY, s6, f), "SPY")
s7 = medmois(S.VXTLT ** 2 - vr(R.TLT)); IDEES["07 prime de variance Tresor"] = (lambda f: poche(X.TLT, s7, f), "TLT")
s8 = medmois(S.GVZ ** 2 - vr(R.GLD), 60, 24); IDEES["08 prime de variance or"] = (lambda f: poche(X.GLD, s8, f), "GLD")
ch = lambda iv, a: np.log(S[iv] / vr(R[a]) ** .5)
def i9(f):
    L = []
    for iv, a in (("RVX", "IWM"), ("VXN", "QQQ"), ("VXEEM", "EEM")):
        d = ch(iv, a) - ch("VIX", "SPY"); s = np.sign(d - med(d))
        L.append(poche(R[a] - R.SPY, mensuel(s), f, cout=2e-4, pret=.005))
    return panier(L)
IDEES["09 prime de variance relative entre indices"] = (i9, None)
COUPLES = dict(SPY="VIX", QQQ="VXN", IWM="RVX", DIA="VXD", EEM="VXEEM", EWZ="VXEWZ", GLD="GVZ", SLV="VXSLV", USO="OVX", GDX="VXGDX", TLT="VXTLT")
def i10(f):
    c = list(COUPLES); v = X[c].rolling(63, min_periods=40).std() * 252 ** .5
    return croise(X[c] * (.10 / v).shift(1), pd.DataFrame({a: ch(COUPLES[a], a) for a in c}), 3, f, cout=2e-4)
IDEES["10 assurance chere contre pas chere, 11 ETF"] = (i10, None)
def correl(r, n=21):
    z = r[SECT]; v = z.rolling(n).var(); k = len(SECT); tot = z.sum(axis=1, min_count=k).rolling(n).var()
    sd = v ** .5; return (tot - v.sum(axis=1, min_count=k)) / (sd.sum(axis=1, min_count=k) ** 2 - v.sum(axis=1, min_count=k))
s11 = medmois(S.COR1M / 100 - correl(R)); IDEES["11 prime de correlation"] = (lambda f: poche(X.SPY, s11, f), "SPY")
pic = S.VVIX > S.VVIX.rolling(252, min_periods=200).mean() + 2 * S.VVIX.rolling(252, min_periods=200).std()
s12 = pic.astype(float).rolling(5).max().fillna(0); IDEES["12 pic de VVIX : SPY long"] = (lambda f: poche(X.SPY, s12, f), "SPY")
s13 = (S.VIX9D / S.VIX > 1).astype(float); IDEES["13 VIX9D > VIX : SPY long"] = (lambda f: poche(X.SPY, s13, f), "SPY")
s14 = (rang(S.SKEW.shift(1)) > .8).astype(float); IDEES["14 SKEW eleve : SPY long"] = (lambda f: poche(X.SPY, s14, f), "SPY")
# --- contrats VIX
j = contrat(10); F, n, dF, chg = serie(j); k = couverture(dF, n); rs = X.SPY
yc = (dF - k.shift(1) * rs) / F.shift(1)                                                            # contrat VIX acheté, couvert, par unité de notionnel
roul = (F - S.VIX) / n
def machine(entre, sort):
    e, o = 0, np.zeros(len(I)); r, c = roul.to_numpy(), chg.to_numpy()
    for t in range(len(I)):
        if np.isnan(r[t]): e = 0
        else:
            if c[t]: e = 0
            if e == -1 and r[t] < sort or e == 1 and r[t] > -sort: e = 0
            if e == 0: e = -1 if r[t] > entre else 1 if r[t] < -entre else 0
        o[t] = e
    return pd.Series(o, I)
s15 = machine(.10, .05); cpt = .0275 + k.abs() * .3e-4
IDEES["15 portage contrat VIX couvert (Simon-Campasano)"] = (lambda f: poche_vx(yc, s15, chg, F, f, cout_pt=cpt), None)
jl = contrat(10, 3); Fl, nl, dFl, chl = serie(jl); j2 = contrat(10, 1); F2 = serie(j2)[0]
h = (dF.rolling(126, min_periods=90).cov(dFl) / dFl.rolling(126, min_periods=90).var())
y16 = (dF - h.shift(1) * dFl) / F.shift(1); s16 = -(F2 > F).astype(float)
IDEES["16 ecart de calendrier VIX 1 contre 4"] = (lambda f: poche_vx(y16, s16, chg, F, f, cout_pt=.0275 + h.abs() * .035), None)
def arma():
    """ARMA(2,2) du VIX quotidien, estimé 1990-2003, prévision à n séances avec les données jusqu'à t"""
    fic = D + "arma.pkl"
    v = pd.read_csv(D + "VIX.csv", index_col=0, parse_dates=True).CLOSE
    from statsmodels.tsa.arima.model import ARIMA
    m = ARIMA(v[:"2003"].to_numpy(), order=(2, 0, 2)).fit(); c, a1, a2, b1, b2 = m.params[:5]; print("ARMA", m.params.round(3))
    x = v.to_numpy() - c; e = np.zeros(len(x))
    for t in range(2, len(x)): e[t] = x[t] - a1 * x[t-1] - a2 * x[t-2] - b1 * e[t-1] - b2 * e[t-2]
    f1 = np.r_[0, 0, [a1 * x[t] + a2 * x[t-1] + b1 * e[t] + b2 * e[t-1] for t in range(2, len(x))]]; f2 = a1 * f1 + a2 * x + b2 * e
    H = np.zeros((len(x), 61)); H[:, 0] = x; H[:, 1] = f1; H[:, 2] = f2
    for q in range(3, 61): H[:, q] = a1 * H[:, q-1] + a2 * H[:, q-2]
    return pd.DataFrame(H + c, v.index).reindex(I).ffill(limit=3)
H = arma(); hh = H.to_numpy(); nn = n.clip(0, 60).fillna(0).astype(int).to_numpy()
prev = pd.Series(hh[np.arange(len(I)), nn], I); s17 = np.sign(prev - F).fillna(0)
IDEES["17 prime de Cheng, contrat VIX couvert"] = (lambda f: poche_vx(yc, s17, chg, F, f, cout_pt=cpt), None)
pce = S.PCE.shift(1); s18 = (rang(pce.rolling(5).mean()) > .8).astype(float)
IDEES["18 put/call actions eleve : SPY long"] = (lambda f: poche(X.SPY, s18, f), "SPY")
def beta(a, n=126): return R[a].rolling(n, min_periods=90).cov(R.SPY) / R.SPY.rolling(n, min_periods=90).var()
y19 = X.SPLV / beta("SPLV").shift(1) - X.SPHB / beta("SPHB").shift(1); q19 = rang(pce.rolling(10).mean())
s19 = (q19 < .2).astype(float) - (q19 > .8).astype(float)
IDEES["19 calls des particuliers : SPLV contre SPHB"] = (lambda f: poche(y19, s19, f, cout=4e-4, pret=.01), None)
nw = S.NEWS.shift(8); s20 = (nw > nw.shift(63)).astype(float)
IDEES["20 ton des journaux suivi : SPY sinon IEF"] = (lambda f: poche(X.SPY, s20, f) + poche(X.IEF, 1 - s20, f), None)
s21 = (rang(nw, 1260) < .2).astype(float); IDEES["21 ton des journaux a contre-pied : SPY long"] = (lambda f: poche(X.SPY, s21, f), "SPY")
g7 = S.GPR.shift(7); cg = (g7 > g7.rolling(252, min_periods=200).mean() + 2 * g7.rolling(252, min_periods=200).std()).astype(float).rolling(21).max().fillna(0)
IDEES["22 choc geopolitique : or long"] = (lambda f: poche(X.GLD, cg, f), "GLD")
IDEES["23 choc geopolitique : SPY long"] = (lambda f: poche(X.SPY, cg, f), "SPY")
s24 = (rang(S.EPU.shift(2)) > .8).astype(float); IDEES["24 incertitude politique elevee : SPY long"] = (lambda f: poche(X.SPY, s24, f), "SPY")
# --- FINRA
fic = D + "finra.pkl"
if not os.path.exists(fic):
    L = []
    for p in sorted(glob.glob(D + "fin/*.txt")):
        L += [(l.split("|")[0], l.split("|")[1], float(l.split("|")[2]), float(l.split("|")[-2])) for l in open(p).read().split()]
    d = pd.DataFrame(L, columns=["j", "t", "s", "v"]); d.j = pd.to_datetime(d.j); d["p"] = d.s / d.v
    d.pivot_table(index="j", columns="t", values="p").to_pickle(fic)
FS = pd.read_pickle(fic).reindex(I).ffill(limit=3).shift(1)
ES_ = SECT + ["SMH","XBI","KRE","XOP","XRT","ITB","XHB"]; RS = prix(ES_).pct_change(fill_method=None)
m21 = FS.reindex(columns=ES_).rolling(21, min_periods=15).mean(); z25 = (m21 - m21.rolling(252, min_periods=200).mean()) / m21.rolling(252, min_periods=200).std()
IDEES["25 ventes a decouvert FINRA, 16 secteurs"] = (lambda f: croise(RS, z25, 3, f, cout=2e-4), None)
SIGNAUX = dict(s1=s1, s2=s2, s6=s6, s7=s7, s8=s8, s11=s11, s12=s12, s13=s13, s14=s14, s18=s18, s21=s21, cg=cg, s24=s24)
def alpha(g, actif):
    """alpha annuel (points) et t, face à la détention de l'actif (et au S&P)"""
    Y = g["2011":]; A = pd.DataFrame({"c": 1., "a": X[actif]["2011":]}).fillna(0); b, *_ = np.linalg.lstsq(A, Y, rcond=None); e = Y - A @ b
    se = (e.var() * np.linalg.inv(A.T @ A)[0, 0]) ** .5; return b[0] * 25200, b[0] / se, b[1]
if __name__ == "__main__":
    G1 = {}
    for nom, (fn, actif) in IDEES.items():
        juger(nom, fn); g = fn(1).reindex(I).fillna(0); G1[nom] = g
        a = alpha(g, actif or "SPY"); t = g["2011":].mean() / g["2011":].std() * len(g["2011":]) ** .5
        print(f"      moyenne {g['2011':].mean()*25200:+.2f} pt/an, t={t:+.2f} ; alpha face a {actif or 'SPY'} {a[0]:+.2f} (t={a[1]:+.2f}), beta {a[2]:+.2f} ; jours actifs {(g['2011':]!=0).mean():.0%}", flush=True)
    pickle.dump(G1, open(D + "gains1.pkl", "wb"))
