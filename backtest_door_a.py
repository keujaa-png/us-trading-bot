"""Porte A : (1) Return Stacking synthétique combiné au Dual Momentum, (2) prime de contango du VIX.

Les règles et les critères ont été fixés par avance (voir README). Résultats nets de frais.
"""
import numpy as np
import pandas as pd
import yfinance as yf

import backtest_final_choice as fc

OOS = pd.Timestamp("2019-01-01")
FIN_SPREAD = 0.003   # financement des futures : T-bill + 0,30 %
TER = 0.0020         # frais annuels des ETF à levier intégré
FEE = 0.0005


def m(r):
    eq = (1 + r).cumprod()
    years = max((r.index[-1] - r.index[0]).days / 365.25, 0.01)
    return (eq.iloc[-1] ** (1 / years) - 1) * 100, r.mean() / r.std() * np.sqrt(252), (eq / eq.cummax() - 1).min() * 100


def line(label, r, split=OOS):
    parts = ["%5.2f%% / %.2f / %6.1f%%" % m(x) for x in (r, r[r.index < split], r[r.index >= split]) if len(x) > 50]
    print(f"{label:<54} " + " | ".join(parts) + f" | vol {r.std() * np.sqrt(252) * 100:.0f}%")


def combine(sleeves: dict, weights: dict, rebalance="M", fee=FEE):
    """Poches dérivantes, poids rétablis en fin de mois (frais sur les flux)."""
    df = pd.DataFrame(sleeves).dropna()
    w0 = pd.Series(weights)
    idx = df.index
    me = set(pd.Series(idx, index=idx).groupby(idx.to_period(rebalance)).tail(1).index)
    w, out = w0.copy(), []
    for d in idx:
        r = float((w * df.loc[d]).sum())
        w = w * (1 + df.loc[d]) / (1 + r)
        if d in me:
            r -= float((w0 - w).abs().sum()) * fee
            w = w0.copy()
        out.append(r)
    return pd.Series(out, index=idx)


def load():
    cl, op, scores, r6, sma = fc.load()
    dm, _ = fc.simulate(cl, op, scores, r6, sma, {"dm": 1.0}, "M", "open_next")
    mix2a, _ = fc.simulate(cl, op, scores, r6, sma, {"dm": 0.5, "sso": 0.25, "qld": 0.25}, "W", "open_next")
    ext = yf.download(["SPY", "GLD", "IEF", "TLT", "SHY", "GDE", "NTSX", "SVXY", "^VIX", "^VIX3M", "^IRX"],
                      start="2004-06-01", auto_adjust=True, progress=False)
    return dm, mix2a, ext["Close"], ext["Open"]


def stacked(cl, legs: dict, borrowed: float):
    """ETF à levier intégré synthétique : somme des jambes moins le financement de la part empruntée."""
    rf = (cl["^IRX"] / 100).ffill().fillna(0.02)
    r = sum(w * cl[t].pct_change() for t, w in legs.items()) - borrowed * (rf + FIN_SPREAD) / 252 - TER / 252
    return r.dropna()


def trend_filtered(r, cl, base="SPY", sma=200):
    """Détient la brique seulement si SPY > SMA200 à la dernière fin de semaine ; sinon IEF ou SHY (6 mois)."""
    idx = cl.index
    iso = idx.isocalendar()
    wk = pd.Series(idx, index=idx).groupby([iso.year.values, iso.week.values]).tail(1).index
    up = (cl[base] > cl[base].rolling(sma).mean()).reindex(wk).reindex(idx).ffill().shift(1)
    ief_better = (cl["IEF"].pct_change(126) > cl["SHY"].pct_change(126)).reindex(wk).reindex(idx).ffill().shift(1)
    defensive = cl["IEF"].pct_change().where(ief_better.fillna(False).astype(bool), cl["SHY"].pct_change())
    on = up.fillna(False).astype(bool)
    out = r.where(on.reindex(r.index), defensive.reindex(r.index))
    switch = on.astype(int).diff().abs().fillna(0).reindex(r.index)
    return (out - switch * 2 * FEE).dropna()


def vix_sleeve(cl, enter=0.90, exit_=0.90, lag=1, instrument="SVXY"):
    ratio = (cl["^VIX"] / cl["^VIX3M"]).dropna()
    state, on = False, []
    for v in ratio:
        state = (v < enter) if not state else (v < exit_)
        on.append(state)
    on = pd.Series(on, index=ratio.index).shift(lag).fillna(False).astype(bool)
    inst = cl[instrument].pct_change().dropna()
    on = on.reindex(inst.index).fillna(False)
    cash = cl["SHY"].pct_change().reindex(inst.index).fillna(0)
    r = inst.where(on, cash) - on.astype(int).diff().abs().fillna(0) * 0.0010
    return r, on


def main():
    dm, mix2a, cl, op = load()
    print("CAGR / Sharpe / MaxDD : complet | avant 2019 | 2019-2026\n")
    print("=== 1) RETURN STACKING ===")
    gde = stacked(cl, {"SPY": 0.9, "GLD": 0.9}, 0.8)
    ntsx = stacked(cl, {"SPY": 0.9, "IEF": 0.6}, 0.5)
    for name, synth in (("GDE", gde), ("NTSX", ntsx)):
        real = cl[name].pct_change().dropna()
        common = real.index.intersection(synth.index)
        print(f"validation {name} : réel {m(real.reindex(common))[0]:.1f}%/an | synthétique {m(synth.reindex(common))[0]:.1f}%/an "
              f"| corrélation {real.reindex(common).corr(synth.reindex(common)):.3f} (depuis {common[0].date()})")
    idx = dm.index
    S = {"dm": dm, "gde": gde.reindex(idx), "ntsx": ntsx.reindex(idx), "gde_t": trend_filtered(gde, cl).reindex(idx),
         "ntsx_t": trend_filtered(ntsx, cl).reindex(idx), "spy": cl["SPY"].pct_change().reindex(idx)}
    line("SPY Buy & Hold", S["spy"].fillna(0))
    line("DM 1.0x seul", dm)
    line("Mix 2A sans marge (référence)", mix2a)
    line("GDE synthétique seul", S["gde"].dropna())
    line("NTSX synthétique seul", S["ntsx"].dropna())
    line("GDE synthétique avec filtre SPY > SMA200", S["gde_t"].dropna())
    line("50 % DM + 50 % GDE", combine({k: S[k] for k in ("dm", "gde")}, {"dm": .5, "gde": .5}))
    line("50 % DM + 50 % GDE filtré", combine({k: S[k] for k in ("dm", "gde_t")}, {"dm": .5, "gde_t": .5}))
    line("50 % DM + 25 % GDE + 25 % NTSX", combine({k: S[k] for k in ("dm", "gde", "ntsx")}, {"dm": .5, "gde": .25, "ntsx": .25}))
    line("50 % DM + 25 % GDE filtré + 25 % NTSX filtré", combine({k: S[k] for k in ("dm", "gde_t", "ntsx_t")}, {"dm": .5, "gde_t": .25, "ntsx_t": .25}))
    line("50 % DM + 50 % NTSX", combine({k: S[k] for k in ("dm", "ntsx")}, {"dm": .5, "ntsx": .5}))
    line("1/3 DM + 1/3 GDE + 1/3 Mix 2A", combine({"dm": dm, "gde": S["gde"], "mix": mix2a}, {"dm": 1 / 3, "gde": 1 / 3, "mix": 1 / 3}))
    best = combine({k: S[k] for k in ("dm", "gde")}, {"dm": .5, "gde": .5})
    yr = pd.DataFrame({k: ((1 + v).groupby(v.index.year).prod() - 1) * 100 for k, v in
                       {"DM": dm, "50DM+50GDE": best, "Mix 2A": mix2a, "SPY": S["spy"].fillna(0)}.items()}).round(1)
    print("\nAnnées clés :\n" + yr.loc[[2008, 2011, 2013, 2015, 2018, 2020, 2021, 2022, 2023, 2025, 2026]].to_string())

    print("\n=== 2) PRIME DE CONTANGO DU VIX (SVXY, depuis oct. 2011 ; split 2019) ===")
    for enter, exit_, lag, lbl in ((0.90, 0.90, 1, "VIX/VIX3M < 0,90, clôture du jour"), (0.90, 0.90, 2, "VIX/VIX3M < 0,90, clôture du lendemain"),
                                   (0.90, 1.00, 2, "entrée < 0,90, sortie > 1,00, lendemain"), (0.85, 0.85, 2, "seuil 0,85, lendemain"),
                                   (0.95, 0.95, 2, "seuil 0,95, lendemain"), (9, 9, 1, "SVXY Buy & Hold")):
        r, on = vix_sleeve(cl, enter, exit_, lag)
        line(f"{lbl} (investi {on.mean() * 100:.0f}%)", r)
    r, on = vix_sleeve(cl, 0.90, 0.90, 2)
    for name, a, b in (("Août 2015", "2015-08-17", "2015-08-26"), ("Volmageddon (2-6 fév. 2018)", "2018-02-01", "2018-02-06"),
                       ("T4 2018", "2018-10-01", "2018-12-24"), ("Covid (19 fév.-23 mars 2020)", "2020-02-19", "2020-03-23"),
                       ("2022", "2022-01-03", "2022-10-12"), ("Avril 2025", "2025-02-19", "2025-04-08"), ("Nov. 2026", "2026-10-28", "2026-11-30")):
        print(f"  {name:<30} poche VIX {((1 + r[a:b]).prod() - 1) * 100:6.1f}% | SVXY {((1 + cl['SVXY'].pct_change()[a:b]).prod() - 1) * 100:6.1f}% | pire jour {r[a:b].min() * 100:5.1f}%")
    print(f"  Pire jour de la poche sur tout l'historique : {r.min() * 100:.1f}% le {r.idxmin().date()}")
    idx2 = r.index.intersection(dm.index)
    print("\nPortefeuille avec poche VIX (depuis oct. 2011) :")
    line("DM 1.0x seul", dm.reindex(idx2))
    line("Mix 2A", mix2a.reindex(idx2))
    line("SPY", cl["SPY"].pct_change().reindex(idx2).fillna(0))
    for w in (0.10, 0.20):
        line(f"{1 - w:.0%} DM + {w:.0%} poche VIX", combine({"dm": dm.reindex(idx2), "vix": r.reindex(idx2)}, {"dm": 1 - w, "vix": w}))
        line(f"{1 - w:.0%} Mix 2A + {w:.0%} poche VIX", combine({"mix": mix2a.reindex(idx2), "vix": r.reindex(idx2)}, {"mix": 1 - w, "vix": w}))
    print(f"Corrélation poche VIX / DM : {r.reindex(idx2).corr(dm.reindex(idx2)):.2f} ; / SPY : {r.reindex(idx2).corr(cl['SPY'].pct_change().reindex(idx2)):.2f}")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# Spécification exacte fixée par avance (critères décidés avant de voir les chiffres)
# ---------------------------------------------------------------------------
def exact_spec():
    dm, mix2a, cl, op = load()
    rf = (cl["^IRX"] / 100).ffill().fillna(0.02)
    idx = dm.index
    me = pd.Series(cl.index, index=cl.index).groupby(cl.index.to_period("M")).tail(1).index

    def synth(legs, borrowed):
        return (sum(w * cl[t].pct_change() for t, w in legs.items()) - borrowed * rf / 252 - TER / 252).dropna()

    gde, ntsx = synth({"SPY": 0.9, "GLD": 0.9}, 0.8), synth({"SPY": 0.9, "IEF": 0.6}, 0.5)
    # filtre mensuel SPY > SMA200, appliqué avec un jour de délai supplémentaire (équivalent prudent de Open J+1)
    up = (cl["SPY"] > cl["SPY"].rolling(200).mean()).reindex(me).reindex(cl.index).ffill().shift(2).fillna(False).astype(bool)
    ief_b = (cl["IEF"].pct_change(126) > cl["SHY"].pct_change(126)).reindex(me).reindex(cl.index).ffill().shift(2).fillna(False).astype(bool)
    defensive = cl["IEF"].pct_change().where(ief_b, cl["SHY"].pct_change())
    sw = up.astype(int).diff().abs().fillna(0) * (0.0015 + 0.0005)

    def filt(r):
        return (r.where(up.reindex(r.index), defensive.reindex(r.index)) - sw.reindex(r.index)).dropna()

    def combo(sleeves, weights, fees):
        df = pd.DataFrame(sleeves).dropna()
        w0, f = pd.Series(weights), pd.Series(fees)
        mset, w, out = set(me), w0.copy(), []
        for d in df.index:
            r = float((w * df.loc[d]).sum())
            w = w * (1 + df.loc[d]) / (1 + r)
            if d in mset:
                r -= float(((w0 - w).abs() * f).sum())
                w = w0.copy()
            out.append(r)
        return pd.Series(out, index=df.index)

    print("\n=== SPÉCIFICATION EXACTE — RETURN STACKING (2006-07 -> 2026-11) ===")
    W, F = {"dm": .5, "gde": .25, "ntsx": .25}, {"dm": 0.0005, "gde": 0.0015, "ntsx": 0.0015}
    rs_a = combo({"dm": dm, "gde": gde.reindex(idx), "ntsx": ntsx.reindex(idx)}, W, F)
    rs_b = combo({"dm": dm, "gde": filt(gde).reindex(idx), "ntsx": filt(ntsx).reindex(idx)}, W, F)
    for name, r in (("RS-A (sans filtre)", rs_a), ("RS-B (filtre mensuel SPY > SMA200)", rs_b)):
        full, is_, oos = m(r), m(r[r.index < OOS]), m(r[r.index >= OOS])
        line(name, r)
        c1 = full[1] > 0.85 and oos[1] >= 0.95
        c2 = full[0] >= 13.5 and is_[0] >= 10.5
        c3 = full[2] >= -28.0
        print(f"   Sharpe {full[1]:.2f} (>0,85) et OOS {oos[1]:.2f} (>=0,95) : {'OK' if c1 else 'ÉCHEC'} | CAGR {full[0]:.2f}% (>=13,5) et IS {is_[0]:.2f}% (>=10,5) : "
              f"{'OK' if c2 else 'ÉCHEC'} | MaxDD {full[2]:.1f}% (<= -28 interdit) : {'OK' if c3 else 'ÉCHEC'}")

    print("\n=== SPÉCIFICATION EXACTE — PRIME DE CONTANGO VIX (2011-10 -> 2026-11) ===")
    raw = cl["SVXY"].pct_change()
    adj = raw.copy()
    pre = adj.index < pd.Timestamp("2018-02-28")
    adj[pre] = (0.5 * raw[pre] + 0.5 * rf.reindex(adj.index)[pre] / 252).clip(lower=-1)
    adj = adj.dropna()
    ratio, vix = (cl["^VIX"] / cl["^VIX3M"]).dropna(), cl["^VIX"]
    state, on = False, []
    for d, v in ratio.items():
        if not state:
            state = v < 0.90 and vix[d] < 25
        else:
            state = not (v >= 0.95 or vix[d] >= 25)
        on.append(state)
    on = pd.Series(on, index=ratio.index).shift(2).fillna(False).astype(bool).reindex(adj.index).fillna(False)
    pocket = adj.where(on, cl["SHY"].pct_change().reindex(adj.index).fillna(0)) - on.astype(int).diff().abs().fillna(0) * 0.0010
    split = pd.Timestamp("2019-01-01")
    line(f"Poche VIX seule (investie {on.mean() * 100:.0f}%)", pocket, split)
    idx2 = pocket.index.intersection(dm.index)
    d2 = dm.reindex(idx2)
    mixv = combo({"dm": d2, "vix": pocket.reindex(idx2)}, {"dm": .85, "vix": .15}, {"dm": 0.0005, "vix": 0.0010})
    line("DM 1.0x seul (mêmes dates)", d2, split)
    line("85 % DM + 15 % poche VIX", mixv, split)
    p_is, p_oos, p_all = m(pocket[pocket.index < split]), m(pocket[pocket.index >= split]), m(pocket)
    c1 = p_is[0] > 0 and p_oos[0] > 0 and p_all[2] >= -45
    c2 = m(mixv)[0] - m(d2)[0] >= 1.0 and m(mixv)[1] > m(d2)[1]
    c3 = m(mixv)[2] >= m(d2)[2] - 2
    print(f"   1) poche : CAGR 2011-18 {p_is[0]:.1f}%, 2019-26 {p_oos[0]:.1f}%, MaxDD {p_all[2]:.1f}% : {'OK' if c1 else 'ÉCHEC'} | "
          f"2) gain {m(mixv)[0] - m(d2)[0]:+.2f} pt, Sharpe {m(mixv)[1]:.2f} vs {m(d2)[1]:.2f} : {'OK' if c2 else 'ÉCHEC'} | "
          f"3) MaxDD {m(mixv)[2]:.1f}% vs {m(d2)[2]:.1f}% : {'OK' if c3 else 'ÉCHEC'}")
    for name, a, b in (("Volmageddon (2-6 fév. 2018)", "2018-02-01", "2018-02-06"), ("Covid", "2020-02-19", "2020-03-23"), ("Août 2024", "2024-07-31", "2024-08-07")):
        print(f"   {name:<28} poche {((1 + pocket[a:b]).prod() - 1) * 100:6.1f}% | SVXY ajusté {((1 + adj[a:b]).prod() - 1) * 100:6.1f}%")


if __name__ == "__main__":
    exact_spec()
