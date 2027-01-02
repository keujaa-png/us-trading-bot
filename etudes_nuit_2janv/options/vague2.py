import sys; sys.path.insert(0, "/tmp/nuit/agents/options")
from vague1 import *
IDEES.clear()
pm = lambda b, ref, dec=1: ((b.astype(float) - .5).where(ref.notna())).shift(dec).fillna(0)          # +0,5 / -0,5, connu la veille
r26 = S.VIX9D / S.VIX3M; m26 = pm(r26 > med(r26), med(r26)); m27 = pm(S.VIX > med(S.VIX), med(S.VIX))
zx = lambda m: lambda f: m * (ROBOT.zone - (f - 1) * 2e-4 * (ROBOT.zone != 0))
IDEES["26 zone de bruit selon VIX9D/VIX3M"] = (zx(m26), None)
IDEES["27 CONTROLE zone de bruit selon VIX seul"] = (zx(m27), None)
def gele(b, ref):                                                                                     # décidé 8 séances avant la fin du mois
    s = (b.astype(float) - .5).where(ref.notna()); return s.where((RESTE == 8).to_numpy()).ffill().shift(1).fillna(0)
m28, m29 = gele(S.VXTLT > med(S.VXTLT), med(S.VXTLT)), gele(S.VIX > med(S.VIX), med(S.VIX))
IDEES["28 fin de mois obligations selon VXTLT"] = (lambda f: m28 * ROBOT.fin_de_mois - m28.diff().abs() * 2e-4 * f - (f - 1) * m28.abs() * 1e-4 * (ROBOT.fin_de_mois != 0) * .1, None)
IDEES["29 reequilibrage 60/40 selon VIX"] = (lambda f: m29 * ROBOT.pensions - m29.diff().abs() * 2e-4 * f - (f - 1) * m29.abs() * 1e-4 * .1, None)
b30 = (S.COR3M < med(S.COR3M)).astype(float) - .5; m30 = b30.where(med(S.COR3M).notna()).where(FIN.to_numpy()).ffill().shift(1).fillna(0)
IDEES["30 Dual Momentum selon correlation implicite"] = (lambda f: m30 * ROBOT.dual_momentum - m30.diff().abs() * 2e-4 * f, None)
# put/call VIX
import json
v = pd.read_csv(D + "pc_vixpc.csv", skiprows=3, header=None, encoding="latin1"); v.index = pd.to_datetime(v[0], errors="coerce"); v = pd.to_numeric(v[v.index.notna()][1], errors="coerce").dropna()
J = {}
for p in glob.glob(D + "pcd/*.json"):
    try: J[pd.Timestamp(p[-15:-5])] = next(float(r["value"]) for r in json.load(open(p))["ratios"] if r["name"].startswith("CBOE VOLATILITY INDEX"))
    except Exception: pass
J = pd.Series(J).sort_index(); pv = pd.concat([v[v.index < "2019-10-05"], J["2019-10-05":]]).sort_index(); pv = pv[(pv > 0) & ~pv.index.duplicated()]
print("put/call VIX :", pv.index[0].date(), pv.index[-1].date(), pv.describe()[["min", "50%", "max"]].tolist())
q31 = rang(pv.reindex(I).ffill(limit=3).shift(1).rolling(5, min_periods=4).mean()); s31 = (q31 > .8).astype(float) - (q31 < .2).astype(float)
IDEES["31 contrat VIX couvert selon put/call VIX"] = (lambda f: poche_vx(yc, s31, chg, F, f, cout_pt=cpt), None)
ch32 = yc > 2 * yc.rolling(126, min_periods=90).std().shift(1); s32 = -ch32.astype(float).rolling(5).max().fillna(0)
IDEES["32 contrat VIX couvert, vendu apres un choc"] = (lambda f: poche_vx(yc, s32, chg, F, f, cout_pt=cpt), None)
s33 = np.sign(nw.shift(63) - nw).fillna(0); IDEES["33 ton des journaux : IEF long ou vendu"] = (lambda f: poche(X.IEF, s33, f, pret=.0015), "IEF")
H_ = prix(["HYG"]).HYG.pct_change(fill_method=None) - CASH; bh = H_.rolling(126, min_periods=90).cov(X.IEF) / X.IEF.rolling(126, min_periods=90).var()
IDEES["34 prime de variance : credit HYG couvert IEF"] = (lambda f: poche(H_ - bh.shift(1) * X.IEF, s6, f, cout=2e-4), None)
m35 = pm(prev - F > 0, prev - F); IDEES["35 assurance krach si contrat VIX bon marche"] = (lambda f: m35 * ROBOT.krach - (m35.diff().abs() * 5e-4 * f * (ROBOT.krach != 0)), None)
if __name__ == "__main__":
    G2 = {}
    for nom, (fn, actif) in IDEES.items():
        juger(nom, fn); g = fn(1).reindex(I).fillna(0); G2[nom] = g
        a = alpha(g, actif or "SPY"); t = g["2011":].mean() / g["2011":].std() * len(g["2011":]) ** .5
        print(f"      moyenne {g['2011':].mean()*25200:+.2f} pt/an, t={t:+.2f} ; alpha face a {actif or 'SPY'} {a[0]:+.2f} (t={a[1]:+.2f}), beta {a[2]:+.2f} ; jours actifs {(g['2011':]!=0).mean():.0%}", flush=True)
    pickle.dump(G2, open(D + "gains2.pkl", "wb"))
