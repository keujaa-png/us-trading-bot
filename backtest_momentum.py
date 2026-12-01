"""Backtest Dual Momentum sectoriel + cross-asset (rebalancement mensuel).

Règles :
- Univers offensif : 9 secteurs SPDR + GLD. Défensif : IEF. Cash : SHY.
- Score = moyenne des rendements sur 3, 6 et 12 mois.
- Fin de mois : Top N offensifs ; chaque slot reste sur l'actif si son score bat celui du cash,
  sinon IEF (si IEF bat le cash), sinon cash.
- Les poids dérivent librement entre deux fins de mois.
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

OFFENSIVE = ["XLK", "XLF", "XLV", "XLE", "XLI", "XLP", "XLU", "XLY", "XLB", "GLD"]
DEFENSIVE_BOND = "IEF"
CASH_PROXY = "SHY"
BENCHMARK = "SPY"
TOP_N = 3
LOOKBACKS = [63, 126, 252]
FEE_RATE = 0.0005
START_DOWNLOAD = "2004-11-20"
OOS_SPLIT = "2019-01-01"
TRADABLE = OFFENSIVE + [DEFENSIVE_BOND, CASH_PROXY]


def compute_metrics(ret: pd.Series) -> dict:
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    years = max((ret.index[-1] - ret.index[0]).days / 365.25, 0.01)
    cagr = (1 + total) ** (1 / years) - 1
    sharpe = (ret.mean() / ret.std()) * np.sqrt(252) if ret.std() > 0 else 0.0
    downside = ret[ret < 0].std() * np.sqrt(252)
    max_dd = (eq / eq.cummax() - 1).min()
    return {
        "Total": total * 100, "CAGR": cagr * 100, "Vol": ret.std() * np.sqrt(252) * 100,
        "Sharpe": sharpe, "Sortino": (ret.mean() * 252 / downside) if downside > 0 else 0.0,
        "MaxDD": max_dd * 100, "Calmar": cagr / abs(max_dd) if max_dd < 0 else 0.0,
    }


def load_prices() -> pd.DataFrame:
    tickers = list(dict.fromkeys(TRADABLE + [BENCHMARK]))
    raw = yf.download(tickers, start=START_DOWNLOAD, auto_adjust=True, progress=False)
    return raw["Close"][tickers].dropna()


def target_weights(sc: pd.Series, top_n: int, held=(), keep_rank=None) -> pd.Series:
    """keep_rank : un actif déjà détenu est conservé tant qu'il reste dans le Top keep_rank (réduit le turnover)."""
    w = pd.Series(0.0, index=TRADABLE)
    cash_sc = sc[CASH_PROXY]
    ranked = list(sc[OFFENSIVE].sort_values(ascending=False).index)
    picks = [a for a in ranked[: (keep_rank or 0)] if a in held][:top_n]
    picks += [a for a in ranked if a not in picks][: top_n - len(picks)]
    for asset in picks:
        if sc[asset] > cash_sc:
            w[asset] += 1.0 / top_n
        else:
            w[DEFENSIVE_BOND if sc[DEFENSIVE_BOND] > cash_sc else CASH_PROXY] += 1.0 / top_n
    return w


def simulate(prices: pd.DataFrame, top_n=TOP_N, lookbacks=LOOKBACKS, fee=FEE_RATE, start_idx=None, keep_rank=None) -> dict:
    rets = prices.pct_change().fillna(0.0)
    scores = sum(prices.pct_change(lb) for lb in lookbacks) / len(lookbacks)
    month_ends = set(prices.groupby(prices.index.to_period("M")).tail(1).index)
    month_ends.discard(prices.index[-1])  # le dernier jour chargé n'est pas forcément une fin de mois
    start_idx = start_idx or max(lookbacks)
    dates = prices.index[start_idx:]

    cur_w = target_weights(scores.iloc[start_idx - 1], top_n)
    net, gross, exposure, turnover = [], [], [], []
    for dt in dates:
        day_ret = rets.loc[dt, TRADABLE]
        g = float((cur_w * day_ret).sum())
        exposure.append(float(cur_w[OFFENSIVE].sum()))
        drifted = cur_w * (1.0 + day_ret)
        drifted /= drifted.sum()
        if dt in month_ends:
            held = [a for a in OFFENSIVE if cur_w[a] > 0]
            tgt = target_weights(scores.loc[dt], top_n, held, keep_rank)
            to = float((tgt - drifted).abs().sum())
            cur_w = tgt
        else:
            to, cur_w = 0.0, drifted
        gross.append(g)
        net.append(g - to * fee)
        turnover.append(to)

    idx = dates
    return {
        "net": pd.Series(net, index=idx), "gross": pd.Series(gross, index=idx),
        "exp": pd.Series(exposure, index=idx), "to": pd.Series(turnover, index=idx),
        "spy": rets.loc[idx, BENCHMARK], "cash": rets.loc[idx, CASH_PROXY], "last_w": cur_w,
    }


def print_table(title, r, sl=slice(None)):
    net, gross, spy, cash, e = r["net"].loc[sl], r["gross"].loc[sl], r["spy"].loc[sl], r["cash"].loc[sl], r["exp"].loc[sl].mean()
    passive = e * spy + (1 - e) * cash
    cols = [("DM Net", net), ("DM Brut", gross), ("SPY B&H", spy), (f"Passif {e * 100:.0f}%", passive)]
    ms = [compute_metrics(s) for _, s in cols]
    print(f"\n=== {title} ({net.index[0].date()} -> {net.index[-1].date()}) ===")
    print(f"Exposition moyenne aux actifs offensifs : {e * 100:.1f}%")
    print(f"{'Métrique':<10} | " + " | ".join(f"{n:>11}" for n, _ in cols))
    print("-" * 68)
    for k, suf in [("Total", "%"), ("CAGR", "%"), ("Vol", "%"), ("Sharpe", ""), ("Sortino", ""), ("MaxDD", "%"), ("Calmar", "")]:
        print(f"{k:<10} | " + " | ".join(f"{m[k]:>10.2f}{suf or ' '}" for m in ms))


def main():
    prices = load_prices()
    r = simulate(prices)
    oos = pd.Timestamp(OOS_SPLIT)
    is_sl = slice(None, oos - pd.Timedelta(days=1))
    oos_sl = slice(oos, None)
    print_table("PÉRIODE COMPLÈTE", r)
    print_table("IN-SAMPLE", r, is_sl)
    print_table("OUT-OF-SAMPLE", r, oos_sl)

    years = (r["net"].index[-1] - r["net"].index[0]).days / 365.25
    print("\n--- EXÉCUTION ---")
    print(f"Turnover annualisé : {r['to'].sum() / years * 100:.0f}% | coût des frais : "
          f"{compute_metrics(r['gross'])['CAGR'] - compute_metrics(r['net'])['CAGR']:.2f}%/an")
    print("Portefeuille cible actuel :", {k: round(v, 2) for k, v in r["last_w"].items() if v > 0})

    yearly = pd.DataFrame({
        "DM %": ((1 + r["net"]).groupby(r["net"].index.year).prod() - 1) * 100,
        "SPY %": ((1 + r["spy"]).groupby(r["spy"].index.year).prod() - 1) * 100,
    }).round(1)
    print("\nRendements par année :\n" + yearly.to_string())

    if "--sensitivity" in sys.argv:
        print("\n--- SENSIBILITÉ (net de frais) : CAGR / Sharpe / MaxDD, complet | IS | OOS ---")
        common_start = 252
        for top_n in (2, 3, 4, 5):
            for lbs in ([63, 126, 252], [21, 63, 126, 252], [126, 252], [252], [126]):
                rr = simulate(prices, top_n=top_n, lookbacks=lbs, start_idx=common_start)
                parts = []
                for sl in (slice(None), is_sl, oos_sl):
                    m = compute_metrics(rr["net"].loc[sl])
                    parts.append(f"{m['CAGR']:5.1f}% / {m['Sharpe']:.2f} / {m['MaxDD']:6.1f}%")
                print(f"TOP_N={top_n} LB={str(lbs):<20} " + " | ".join(parts))
        for label, sl in (("complet", slice(None)), ("IS", is_sl), ("OOS", oos_sl)):
            m = compute_metrics(r["spy"].loc[sl])
            print(f"SPY {label:<8}: {m['CAGR']:5.1f}% / {m['Sharpe']:.2f} / {m['MaxDD']:6.1f}%")

    eq_net, eq_spy = 100 * (1 + r["net"]).cumprod(), 100 * (1 + r["spy"]).cumprod()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    ax1.plot(eq_net.index, eq_net, label="Dual Momentum sectoriel + or (net)", linewidth=1.8)
    ax1.plot(eq_spy.index, eq_spy, label="SPY Buy & Hold", alpha=0.75)
    ax1.axvline(oos, color="red", linestyle="--", alpha=0.6, label="Début Out-of-Sample")
    ax1.set_yscale("log")
    ax1.set_title("Dual Momentum mensuel vs SPY (base 100, échelle log, frais inclus)")
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax2.fill_between(eq_net.index, (eq_net / eq_net.cummax() - 1) * 100, 0, alpha=0.45, label="Drawdown Dual Momentum (%)")
    ax2.plot(eq_spy.index, (eq_spy / eq_spy.cummax() - 1) * 100, color="orange", alpha=0.75, linewidth=1.1, label="Drawdown SPY (%)")
    ax2.set_ylabel("Drawdown (%)")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("backtest_momentum.png", dpi=150)
    print("\nGraphique sauvegardé dans : backtest_momentum.png")


if __name__ == "__main__":
    main()
