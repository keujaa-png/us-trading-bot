"""Que faire contre une chute brutale ? Protections ajoutées au robot de base, 2006-2026 (2008, 2011, 2018, 2020, 2022, 2025 compris). Aucun ordre.

Règles fixées avant de voir les résultats. Le signal est lu en fin de séance et appliqué à partir de cette clôture (comme le robot, à 15h50).
« Alerte VIX » : le VIX (peur à 1 mois) dépasse le VIX3M (peur à 3 mois) ; en temps normal c'est l'inverse.
Frais 0,05 % par variation de position. Vente à découvert : le produit de la vente n'est pas rémunéré.
Critères : perte maximale réduite d'au moins 5 points, moins de 1 point/an perdu sur CHACUNE des deux moitiés, frais doublés compris.
"""
import os



import numpy as np
import pandas as pd
import yfinance as yf

os.environ.setdefault("ALPACA_API_KEY", "x"); os.environ.setdefault("ALPACA_SECRET_KEY", "x")
import backtest_combine as bc
import base_strategy as bs

T = sorted(set(bs.SIGNAL_TICKERS + bs.HOLDABLE + ["TLT", "VIXY", "VXX", "DBC", "UUP", "^VIX", "^VIX3M", "^IRX", "^PPUT", "^GSPC"]))
d = yf.download(T, start="2004-11-19", auto_adjust=True, progress=False); C, O = d["Close"].copy(), d["Open"].copy(); ok = C.SPY.notna() & C.QQQ.notna(); C, O = C[ok], O[ok]
tx = C["^IRX"].ffill().fillna(3) / 100 / 252; b = C.BIL.pct_change(); b = b.where(b.notna(), tx); C["BIL"] = (1 + b.fillna(0)).cumprod() * 90; O["BIL"] = C.BIL.shift(1).fillna(C.BIL)
for x, y in (("SPY", "SSO"), ("QQQ", "QLD")):            # avant juin 2006 : ETF 2x simulé
    r = C[y].pct_change(); r = r.where(r.notna(), 2 * C[x].pct_change() - tx - .009 / 252); p = (1 + r.fillna(0)).cumprod(); k = C[y].last_valid_index(); C[y] = p / p[k] * C.at[k, y]; O[y] = O[y].where(O[y].notna(), C[y].shift(1) * O[x] / C[x].shift(1))
u = bs.SIGNAL_TICKERS + bs.HOLDABLE; u = sorted(set(u)); c, o = C[u].ffill().dropna(), O[u].ffill().dropna(); c, o = c.loc[c.index.intersection(o.index)], o.loc[c.index.intersection(o.index)]
base = bc.robot(c, o); dw, tw = bs.dm_weights, bs.trend_weights
bs.trend_weights = lambda cl, a: {k: v for k, v in dw(cl, a).items()}; DM = bc.robot(c, o); bs.trend_weights = tw                              # 100 % Dual Momentum
bs.dm_weights = lambda cl, a, l=1.0: tw(cl, a); TR = bc.robot(c, o); bs.dm_weights = dw                                                    # 100 % tendance
i = base.index[base.index >= "2006-08-01"]; base, DM, TR = base[i], DM.reindex(i).fillna(0), TR.reindex(i).fillna(0); bil = c.BIL.pct_change().reindex(i)
S, Q, V, V3 = C.SPY, C.QQQ, C["^VIX"].ffill(), C["^VIX3M"].ffill(); alerte = (V > V3); r = lambda x: C[x].pct_change().reindex(i)
def sur(sig, val=1.0): return (sig.astype(float) * val).reindex(i).fillna(0)                # exposition décidée à la clôture
def coupe(e, serie, part, f):                                                               # e = part gardée de la poche
    e = e.reindex(i).fillna(1); q = e.shift(1).fillna(1); return part * ((q - 1) * (serie - bil) - e.diff().abs().fillna(0) * f)
def ajout(w, serie, f, cout=0.0):                                                           # position ajoutée (w négatif = vente à découvert)
    w = w.reindex(i).fillna(0); q = w.shift(1).fillna(0); return q * serie.fillna(0) - q.clip(lower=0) * (bil + .025 / 252) - w.diff().abs().fillna(0) * f - q.abs() * cout / 252
def m(x, a=252): e = (1 + x).cumprod(); return e.iloc[-1] ** (a / len(x)) - 1, x.mean() / x.std() * a ** .5, (e / e.cummax().clip(lower=1) - 1).min()
s50, s200 = S.rolling(50).mean(), S.rolling(200).mean(); bas20 = S <= S.rolling(20).min()
def etat(entree, sortie):
    p, out = 0, []
    for a, z in zip(entree.fillna(False), sortie.fillna(False)): p = 1 if a else 0 if z else p; out.append(p)
    return pd.Series(out, entree.index)
vol = lambda x, n=20: x.rolling(n).std() * 252 ** .5
jourtr = pd.DataFrame({"SPY": S > s200, "QQQ": Q > Q.rolling(200).mean()}).mean(axis=1)
def regles(f):
    A = {}
    A["Alerte VIX : tout le robot au repos"] = coupe(1 - alerte.astype(float), base, 1, f)
    A["Alerte VIX : seulement les ETF a levier au repos"] = coupe(1 - alerte.astype(float), TR, .5, f)
    A["Mise reduite quand ca s'agite (vol 20 %)"] = coupe((.20 / vol(base)).clip(upper=1), base, 1, f)
    A["Levier reduit quand ca s'agite (vol 25 %)"] = coupe((.25 / vol(TR)).clip(upper=1), TR, .5, f)
    A["Moyenne 200 j verifiee chaque jour"] = coupe((jourtr.reindex(i) > .4).astype(float).where(TR.abs() > 0, 1), TR, .5, f)
    A["Sortie des ETF a levier sous la moyenne 50 j"] = coupe((S > s50).astype(float), TR, .5, f)
    A["Short S&P 50 % pendant l'alerte VIX"] = ajout(sur(alerte, -.5), r("SPY"), f)
    A["Short S&P 50 % : plus bas 20 j sous moy. 200 j"] = ajout(sur(etat(bas20 & (S < s200), S > S.rolling(20).max().shift(1) * .97), -.5), r("SPY"), f)
    A["Alerte VIX : levier au repos + short S&P 50 %"] = A["Alerte VIX : seulement les ETF a levier au repos"] + A["Short S&P 50 % pendant l'alerte VIX"]
    vx = r("VXX").where(r("VXX").notna(), r("VIXY")); vx = r("VIXY").where(r("VIXY").notna(), vx); A["VIXY 10 % pendant l'alerte VIX (2011->)"] = ajout(sur(alerte, .10), vx, f)
    A["VIXY 5 % en permanence (2011->)"] = ajout(sur(alerte | ~alerte, .05), vx, f)
    A["Obligations longues TLT 25 % en permanence"] = ajout(sur(alerte | ~alerte, .25), r("TLT"), f); A["Or GLD 25 % en permanence"] = ajout(sur(alerte | ~alerte, .25), r("GLD"), f)
    return A
if __name__ == "__main__":
    R, R2 = regles(5e-4), regles(1e-3); mi = i[len(i) // 2]; M = lambda x: (1 + x).groupby(x.index.to_period("M")).prod() - 1; sp = M(r("SPY")); krach = sp[sp <= -.05].index
    print(f"{i[0].date()} -> {i[-1].date()}, coupure {mi.date()} | alerte VIX {alerte.reindex(i).mean():.0%} des jours | {len(krach)} mois avec S&P <= -5 % | controle : 50/50 des deux poches {m((DM + TR) / 2)[0]:+.1%} contre {m(base)[0]:+.1%}")
    def l(n, x, x2, ref):
        a, z = m(x), m(ref); g = [m(y[k])[0] - m(ref[k])[0] for y in (x, x2) for k in (i < mi, i >= mi)]; ok = a[2] - z[2] >= .05 and min(g) > -.01
        cr = {n2: (1 + x[s:e]).prod() - 1 for n2, (s, e) in dict(k08=("2008-09-01", "2008-11-20"), k11=("2011-07-22", "2011-10-03"), k18=("2018-09-20", "2018-12-24"), k20=("2020-02-19", "2020-03-23"), k22=("2022-01-03", "2022-06-16"), k25=("2025-02-19", "2025-04-08")).items()}
        print(f"{n:48s} {a[0]:+6.1%} {a[1]:.2f} {a[2]:6.1%} | {M(x)[krach].mean():+.1%} | {100 * g[0]:+5.1f} {100 * g[1]:+5.1f} (x2 {100 * g[2]:+5.1f} {100 * g[3]:+5.1f}) | " + " ".join(f"{v:+6.1%}" for v in cr.values()) + ("  <<< PASSE" if ok else ""))
    print(f"{'':48s}    an Sharpe perte | mois de krach | ecart/an moities 1, 2 | 2008   2011   2018   2020   2022   2025"); l("S&P 500", r("SPY"), r("SPY"), base); l("ROBOT SEUL", base, base, base)
    for n in R: l("+ " + n, base + R[n], base + R2[n], base)
    if C["^PPUT"].notna().sum() > 1000: print("indice S&P + puts 5 % (PPUT)", [f"{v:.1%}" for v in m(r("^PPUT").dropna())], "depuis", r("^PPUT").dropna().index[0].date())
    pd.DataFrame({"base": base, "spy": r("SPY"), **R}).to_pickle("/tmp/krach.pkl")
