"""Backtest du portefeuille multi-ETF RSI(2) + parking du cash dans BIL."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

from config import EQUITY_TICKERS, CASH_TICKER, BACKTEST_START, SPLIT_OOS_DATE, FEE_RATE, SMA_TREND_PERIOD
from strategy import compute_indicators, next_state


def compute_metrics(returns: pd.Series) -> dict:
    equity = (1 + returns).cumprod()
    total_ret = equity.iloc[-1] - 1
    years = max((returns.index[-1] - returns.index[0]).days / 365.25, 0.01)
    cagr = (1 + total_ret) ** (1 / years) - 1
    vol = returns.std() * np.sqrt(252)
    sharpe = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() > 0 else 0.0
    downside = returns[returns < 0].std() * np.sqrt(252)
    sortino = (returns.mean() * 252 / downside) if downside > 0 else 0.0
    max_dd = (equity / equity.cummax() - 1).min()
    calmar = (cagr / abs(max_dd)) if max_dd < 0 else 0.0
    return {
        "Total": total_ret * 100, "CAGR": cagr * 100, "Vol": vol * 100,
        "Sharpe": sharpe, "Sortino": sortino, "MaxDD": max_dd * 100, "Calmar": calmar,
    }


def print_report(title, strat_ret, spy_ret, exposure):
    m_s, m_b = compute_metrics(strat_ret), compute_metrics(spy_ret)
    print(f"\n=== {title} ({strat_ret.index[0].date()} -> {strat_ret.index[-1].date()}) ===")
    print(f"Exposition moyenne aux actions US : {exposure.mean() * 100:.1f}%")
    print(f"{'Métrique':<16} | {'Robot Portfolio':>16} | {'SPY Buy & Hold':>16}")
    print("-" * 55)
    for k, suffix in [("Total", "%"), ("CAGR", "%"), ("Vol", "%"), ("Sharpe", ""),
                      ("Sortino", ""), ("MaxDD", "%"), ("Calmar", "")]:
        print(f"{k:<16} | {m_s[k]:>15.2f}{suffix} | {m_b[k]:>15.2f}{suffix}")
    return m_s, m_b


def build_weights(prices: pd.DataFrame) -> pd.DataFrame:
    """Poids cibles décidés à chaque clôture (0 ou 25% par ETF, le reste dans BIL)."""
    slot_weight = 1.0 / len(EQUITY_TICKERS)
    weights = pd.DataFrame(0.0, index=prices.index, columns=list(prices.columns))
    for ticker in EQUITY_TICKERS:
        ind = compute_indicators(prices[ticker])
        pos = np.zeros(len(ind))
        holding = False
        for i, (c, t, e, r) in enumerate(zip(ind["Close"], ind["SMA_TREND"], ind["SMA_EXIT"], ind["RSI"])):
            if np.isnan(t):
                continue
            holding = next_state(holding, c, t, e, r)
            pos[i] = 1.0 if holding else 0.0
        weights[ticker] = pos * slot_weight
    weights[CASH_TICKER] = 1.0 - weights[EQUITY_TICKERS].sum(axis=1)
    return weights


def run_backtest():
    all_tickers = EQUITY_TICKERS + [CASH_TICKER]
    print(f"Téléchargement des données ajustées ({', '.join(all_tickers)})...")
    raw = yf.download(all_tickers, start=BACKTEST_START, auto_adjust=True, progress=False)
    prices = raw["Close"][all_tickers].dropna()

    weights = build_weights(prices)

    # On coupe la période d'échauffement de la SMA200
    valid_start = prices.index[SMA_TREND_PERIOD]
    prices, weights = prices.loc[valid_start:], weights.loc[valid_start:]
    equity_exposure = weights[EQUITY_TICKERS].sum(axis=1)

    # Rendements SANS look-ahead : poids décidés à la clôture t, appliqués au rendement t+1
    asset_returns = prices.pct_change().fillna(0.0)
    turnover = weights.diff().abs().sum(axis=1).fillna(0.0)
    strat_returns = (weights.shift(1).fillna(0.0) * asset_returns).sum(axis=1) - turnover * FEE_RATE
    spy_returns = asset_returns["SPY"]

    oos = pd.Timestamp(SPLIT_OOS_DATE)
    is_mask, oos_mask = strat_returns.index < oos, strat_returns.index >= oos
    print_report("PÉRIODE COMPLÈTE", strat_returns, spy_returns, equity_exposure)
    print_report("IN-SAMPLE", strat_returns[is_mask], spy_returns[is_mask], equity_exposure[is_mask])
    print_report("OUT-OF-SAMPLE (Validation)", strat_returns[oos_mask], spy_returns[oos_mask], equity_exposure[oos_mask])

    # Statistiques de trades
    n_trades = 0
    for t in EQUITY_TICKERS:
        n_trades += int((weights[t].diff() > 0).sum())
    print(f"\nNombre d'entrées en position (tous ETF) : {n_trades}")
    yearly = pd.DataFrame({
        "Robot %": ((1 + strat_returns).groupby(strat_returns.index.year).prod() - 1) * 100,
        "SPY %": ((1 + spy_returns).groupby(spy_returns.index.year).prod() - 1) * 100,
    }).round(1)
    print("\nRendements par année :")
    print(yearly.to_string())

    # Graphique capital + drawdown
    eq_strat = 100 * (1 + strat_returns).cumprod()
    eq_spy = 100 * (1 + spy_returns).cumprod()
    dd_strat = (eq_strat / eq_strat.cummax() - 1) * 100
    dd_spy = (eq_spy / eq_spy.cummax() - 1) * 100

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    ax1.plot(eq_strat.index, eq_strat, label="Robot Multi-ETF RSI(2) + BIL", linewidth=1.8)
    ax1.plot(eq_spy.index, eq_spy, label="SPY Buy & Hold", alpha=0.7)
    ax1.axvline(oos, color="red", linestyle="--", alpha=0.6, label="Début Out-of-Sample")
    ax1.set_yscale("log")
    ax1.set_title("Backtest (base 100, échelle log, frais inclus)")
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax2.fill_between(dd_strat.index, dd_strat, 0, alpha=0.5, label="Drawdown Robot (%)")
    ax2.plot(dd_spy.index, dd_spy, color="orange", alpha=0.7, linewidth=1, label="Drawdown SPY (%)")
    ax2.set_ylabel("Drawdown (%)")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("backtest_results.png", dpi=150)
    print("\nGraphique sauvegardé dans : backtest_results.png")


if __name__ == "__main__":
    run_backtest()
