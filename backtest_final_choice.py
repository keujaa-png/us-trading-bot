"""Test de décision : mix sans marge (50 % Dual Momentum 1x + 25 % SSO + 25 % QLD) contre Dual Momentum seul.

- Les poches dérivent librement ; le 50/25/25 n'est rétabli qu'en fin de mois.
- Mix 2A : la tendance (SPY/QQQ > SMA200) est vérifiée chaque fin de semaine ; Mix 2B : tout est mensuel.
- Exécution à l'ouverture du lendemain (la nuit est encaissée sur les anciennes positions).
- Frais 0,05 % par jambe sur les flux nets par actif.
"""
import numpy as np
import pandas as pd
import yfinance as yf

OFF = ["XLK", "XLF", "XLV", "XLE", "XLI", "XLP", "XLU", "XLY", "XLB", "GLD"]
BOND, CASH = "IEF", "SHY"
TRADABLE = OFF + [BOND, CASH, "SSO", "QLD"]
POCKETS = {"sso": ("SPY", "SSO"), "qld": ("QQQ", "QLD")}
FEE, OOS = 0.0005, pd.Timestamp("2019-01-01")


def metrics(r):
    eq = (1 + r).cumprod()
    years = max((r.index[-1] - r.index[0]).days / 365.25, 0.01)
    cagr = eq.iloc[-1] ** (1 / years) - 1
    return {"CAGR": cagr * 100, "Sharpe": r.mean() / r.std() * np.sqrt(252), "MaxDD": (eq / eq.cummax() - 1).min() * 100,
            "Vol": r.std() * np.sqrt(252) * 100}


def fmt(m):
    return f"{m['CAGR']:5.2f}% / {m['Sharpe']:.2f} / {m['MaxDD']:6.1f}%"


def load():
    tick = list(dict.fromkeys(TRADABLE + ["SPY", "QQQ"]))
    raw = yf.download(tick, start="2005-01-01", auto_adjust=True, progress=False)
    cl, op = raw["Close"][tick], raw["Open"][tick]
    scores = sum(cl.pct_change(lb) for lb in (63, 126, 252)) / 3
    r6 = cl.pct_change(126)
    sma = cl[["SPY", "QQQ"]].rolling(200).mean()
    valid = cl.dropna().index.intersection(op.dropna().index)
    valid = valid[valid >= pd.Timestamp("2006-06-20")]
    return cl.loc[valid], op.loc[valid], scores.loc[valid], r6.loc[valid], sma.loc[valid]


def dm_target(d, scores):
    sc = scores.loc[d]
    w = pd.Series(0.0, index=TRADABLE)
    for a in sc[OFF].nlargest(3).index:
        w[a if sc[a] > sc[CASH] else (BOND if sc[BOND] > sc[CASH] else CASH)] += 1 / 3
    return w


def trend_asset(d, pocket, cl, r6, sma):
    base, lev = POCKETS[pocket]
    if cl.at[d, base] > sma.at[d, base]:
        return lev
    return BOND if r6.at[d, BOND] > r6.at[d, CASH] else CASH


def simulate(cl, op, scores, r6, sma, alloc, trend_freq="W", exec_mode="open_next"):
    idx = cl.index
    s = pd.Series(idx, index=idx)
    month_ends = set(s.groupby(idx.to_period("M")).tail(1).index) - {idx[-1]}
    iso = idx.isocalendar()
    week_ends = set(s.groupby([iso.year.values, iso.week.values]).tail(1).index) - {idx[-1]}
    first = sorted(month_ends)[0]
    C, O = cl[TRADABLE], op[TRADABLE]

    def pocket_weights(d, name):
        if name == "dm":
            return dm_target(d, scores)
        w = pd.Series(0.0, index=TRADABLE)
        w[trend_asset(d, name, cl, r6, sma)] = 1.0
        return w

    vals = {k: pocket_weights(first, k) * a for k, a in alloc.items() if a > 0}
    state = {k: trend_asset(first, k, cl, r6, sma) for k in vals if k != "dm"}
    nav, pending, out, turnover = 1.0, None, [], []
    start = idx.get_loc(first)

    def apply(action, vals, d_signal):
        total_before = sum(vals.values())
        kind, payload = action
        if kind == "global":
            n = float(total_before.sum())
            new = {k: payload[k] * alloc[k] * n for k in vals}
        else:  # bascule d'une ou plusieurs poches de tendance à leur valeur dérivée
            new = dict(vals)
            for k, asset in payload.items():
                w = pd.Series(0.0, index=TRADABLE)
                w[asset] = float(vals[k].sum())
                new[k] = w
        flows = float((sum(new.values()) - total_before).abs().sum())
        cost = flows * FEE
        scale = 1 - cost / float(total_before.sum())
        return {k: v * scale for k, v in new.items()}, flows / float(total_before.sum())

    for i in range(start + 1, len(idx)):
        d, p = idx[i], idx[i - 1]
        to = 0.0
        if pending is not None and exec_mode == "open_next":
            g_on = O.loc[d] / C.loc[p]
            vals = {k: v * g_on for k, v in vals.items()}
            vals, to = apply(pending, vals, p)
            g_day = C.loc[d] / O.loc[d]
            vals = {k: v * g_day for k, v in vals.items()}
            pending = None
        else:
            g = C.loc[d] / C.loc[p]
            vals = {k: v * g for k, v in vals.items()}
        action = None
        if d in month_ends:
            for k in state:
                state[k] = trend_asset(d, k, cl, r6, sma)
            action = ("global", {k: pocket_weights(d, k) for k in vals})
        elif trend_freq == "W" and d in week_ends:
            changed = {}
            for k in state:
                a = trend_asset(d, k, cl, r6, sma)
                if a != state[k]:
                    state[k], changed[k] = a, a
            if changed:
                action = ("switch", changed)
        if action is not None:
            if exec_mode == "close":
                vals, to = apply(action, vals, d)
            else:
                pending = action
        new_nav = float(sum(v.sum() for v in vals.values()))
        out.append(new_nav / nav - 1)
        turnover.append(to)
        nav = new_nav
    r = pd.Series(out, index=idx[start + 1:])
    return r, pd.Series(turnover, index=r.index)


def main():
    cl, op, scores, r6, sma = load()
    MIX = {"dm": 0.5, "sso": 0.25, "qld": 0.25}
    configs = [
        ("DM 1.0x seul (Open J+1)", {"dm": 1.0}, "M", "open_next"),
        ("Mix 2A Hebdo (Open J+1)", MIX, "W", "open_next"),
        ("Mix 2A Hebdo (Clôture)", MIX, "W", "close"),
        ("Mix 2B Mensuel (Open J+1)", MIX, "M", "open_next"),
        ("Contrôle 50DM+50SSO (Open J+1)", {"dm": 0.5, "sso": 0.5}, "W", "open_next"),
    ]
    print(f"{'Configuration':<32} | {'Complet (CAGR/Sharpe/MaxDD)':<28} | {'IS 2006-18':<24} | {'OOS 2019-26':<24} | {'TO/an':>6} | {'Vol':>5}")
    res, M = {}, {}
    for name, alloc, freq, mode in configs:
        r, to = simulate(cl, op, scores, r6, sma, alloc, freq, mode)
        res[name] = r
        years = (r.index[-1] - r.index[0]).days / 365.25
        M[name] = (metrics(r), metrics(r[r.index < OOS]), metrics(r[r.index >= OOS]))
        print(f"{name:<32} | {fmt(M[name][0]):<28} | {fmt(M[name][1]):<24} | {fmt(M[name][2]):<24} | {to.sum() / years * 100:5.0f}% | {M[name][0]['Vol']:4.1f}%")
    spy = cl["SPY"].pct_change().reindex(r.index).fillna(0)
    M["SPY"] = (metrics(spy), metrics(spy[spy.index < OOS]), metrics(spy[spy.index >= OOS]))
    print(f"{'SPY Buy & Hold':<32} | {fmt(M['SPY'][0]):<28} | {fmt(M['SPY'][1]):<24} | {fmt(M['SPY'][2]):<24} | {'0%':>6} | {M['SPY'][0]['Vol']:4.1f}%")

    print("\n--- ANNÉES CLÉS (%) ---")
    cols = {"DM 1.0x": "DM 1.0x seul (Open J+1)", "Mix 2A": "Mix 2A Hebdo (Open J+1)", "Mix 2B": "Mix 2B Mensuel (Open J+1)", "50DM+50SSO": "Contrôle 50DM+50SSO (Open J+1)"}
    yr = pd.DataFrame({k: ((1 + res[v]).groupby(res[v].index.year).prod() - 1) * 100 for k, v in cols.items()})
    yr["SPY"] = ((1 + spy).groupby(spy.index.year).prod() - 1) * 100
    print(yr.loc[[2008, 2011, 2015, 2018, 2019, 2020, 2021, 2022, 2023, 2026]].round(1).to_string())

    print("\n--- CRITÈRES FIXÉS À L'AVANCE (exécution Open J+1) ---")
    dm, ctl, spy_m = M["DM 1.0x seul (Open J+1)"], M["Contrôle 50DM+50SSO (Open J+1)"], M["SPY"]
    for mix in ("Mix 2A Hebdo (Open J+1)", "Mix 2B Mensuel (Open J+1)"):
        m = M[mix]
        g_is, g_oos = m[1]["CAGR"] - dm[1]["CAGR"], m[2]["CAGR"] - dm[2]["CAGR"]
        c1, c2 = g_is >= 3 and g_oos >= 3, m[0]["MaxDD"] > -35
        print(f"{mix} : 1) gain vs DM : IS {g_is:+.2f} / OOS {g_oos:+.2f} pts (seuil +3,0) -> {'OK' if c1 else 'ÉCHEC'} | "
              f"2) MaxDD {m[0]['MaxDD']:.1f}% (seuil -35 %) -> {'OK' if c2 else 'ÉCHEC'}")
    c3 = ctl[0]["CAGR"] > dm[0]["CAGR"] and ctl[0]["Sharpe"] >= spy_m[0]["Sharpe"]
    print(f"3) Contrôle 50DM+50SSO : CAGR {ctl[0]['CAGR']:.2f}% vs DM {dm[0]['CAGR']:.2f}% ; Sharpe {ctl[0]['Sharpe']:.2f} vs SPY {spy_m[0]['Sharpe']:.2f} -> {'OK' if c3 else 'ÉCHEC'}")


if __name__ == "__main__":
    main()
