"""Suivi de tendance Donchian 40/20 sur BTC (règles et critères fixés par Gemini avant le test).

Règles :
  - entrée 100 % BTC si hors position et Close[t] > max(Close[t-40..t-1])
  - sortie vers BIL si en position et Close[t] < min(Close[t-20..t-1])
  - frais 0,20 % par jambe ; exécution testée à Close[t] et à Close[t+1] (le verdict porte sur t+1)
  - contrôle : 50 % BTC / 50 % ETH depuis 2018, chaque moitié suivant sa propre règle
  - poche satellite : 85 % Dual Momentum 1,0x + 15 % BTC tendance, rééquilibré chaque mois
Critères (sur l'exécution décalée) :
  1. MaxDD >= -40 % sur 2015-2026 ET Sharpe > BTC conservé et > portefeuille passif de même exposition, en IS (2015-2020) et OOS (2021-2026)
  2. OOS : CAGR net >= 20 %/an ET Sharpe >= 0,80
  3. Satellite : CAGR +2,0 pts/an minimum, Sharpe supérieur au DM seul, MaxDD dégradé de 3 pts au plus
"""
import numpy as np
import pandas as pd
import yfinance as yf

import backtest_momentum as dm

START, END = "2015-01-01", "2026-11-30"
SPLIT = "2021-01-01"
FEE = 0.0020
ENTRY, EXIT = 40, 20


def metrics(ret: pd.Series, periods: int) -> dict:
    eq = (1 + ret).cumprod()
    years = (ret.index[-1] - ret.index[0]).days / 365.25
    cagr = eq.iloc[-1] ** (1 / years) - 1
    sharpe = ret.mean() / ret.std() * np.sqrt(periods) if ret.std() > 0 else 0.0
    return {"CAGR": cagr * 100, "Vol": ret.std() * np.sqrt(periods) * 100, "Sharpe": sharpe,
            "MaxDD": (eq / eq.cummax() - 1).min() * 100}


def fmt(m: dict) -> str:
    return f"CAGR {m['CAGR']:7.2f}% | vol {m['Vol']:5.1f}% | Sharpe {m['Sharpe']:5.2f} | MaxDD {m['MaxDD']:6.1f}%"


def donchian_position(close: pd.Series, entry=ENTRY, exit_=EXIT) -> pd.Series:
    """Position (0/1) décidée à la clôture t, à partir des clôtures jusqu'à t."""
    high = close.shift(1).rolling(entry).max()
    low = close.shift(1).rolling(exit_).min()
    pos, held = [], 0
    for c, h, l in zip(close.values, high.values, low.values):
        if held == 0 and not np.isnan(h) and c > h:
            held = 1
        elif held == 1 and not np.isnan(l) and c < l:
            held = 0
        pos.append(held)
    return pd.Series(pos, index=close.index)


def strategy_returns(close: pd.Series, cash: pd.Series, delay: int, entry=ENTRY, exit_=EXIT, fee=FEE):
    """delay=0 : exécution à Close[t] ; delay=1 : exécution à Close[t+1]."""
    signal = donchian_position(close, entry, exit_)
    held = signal.shift(1 + delay).fillna(0)  # position détenue pendant le rendement du jour
    asset = close.pct_change().fillna(0.0)
    trades = held.diff().abs().fillna(0.0)
    ret = held * asset + (1 - held) * cash - trades * fee
    return ret, held


def main():
    raw = yf.download(["BTC-USD", "ETH-USD", "BIL"], start="2014-09-01", end="2026-12-01", auto_adjust=True, progress=False)["Close"]
    btc = raw["BTC-USD"].dropna()
    eth = raw["ETH-USD"].dropna()
    bil = raw["BIL"].dropna()
    cash = bil.pct_change().reindex(btc.index).fillna(0.0)  # 0 le week-end
    print(f"Données : BTC {btc.index[0].date()} -> {btc.index[-1].date()} ({len(btc)} jours), ETH depuis {eth.index[0].date()}")

    out = {}
    for delay, label in ((0, "Close[t]"), (1, "Close[t+1]")):
        ret, held = strategy_returns(btc, cash, delay)
        out[delay] = (ret.loc[START:END], held.loc[START:END])
    bh = btc.pct_change().loc[START:END]
    ret1, held1 = out[1]
    exposure = held1.mean()
    passive = exposure * bh + (1 - exposure) * cash.loc[START:END]
    n_trades = int(held1.diff().abs().sum())

    print(f"\n=== Donchian {ENTRY}/{EXIT} sur BTC, {START} -> {END}, frais {FEE * 100:.2f} % par jambe ===")
    print(f"Temps investi : {exposure * 100:.0f} % | {n_trades} ordres ({n_trades / 11.9:.1f} par an)")
    periods = {"2015-2026": slice(START, END), "IS 2015-2020": slice(START, "2020-12-31"), "OOS 2021-2026": slice(SPLIT, END)}
    res = {}
    for name, sl in periods.items():
        print(f"\n-- {name}")
        for label, series in (("Tendance Close[t]", out[0][0]), ("Tendance Close[t+1]", ret1), ("BTC conservé", bh),
                              (f"Passif {exposure * 100:.0f}% BTC", passive)):
            m = metrics(series.loc[sl], 365)
            res[(name, label)] = m
            print(f"{label:22s} {fmt(m)}")

    print("\n-- Par année (tendance t+1 / BTC conservé)")
    yt = (1 + ret1).groupby(ret1.index.year).prod() - 1
    yb = (1 + bh).groupby(bh.index.year).prod() - 1
    print(" | ".join(f"{y}: {yt[y] * 100:+.0f}%/{yb[y] * 100:+.0f}%" for y in yt.index))

    print("\n-- Sensibilité des fenêtres (exécution t+1, information seulement, le verdict porte sur 40/20)")
    for e, x in ((20, 10), (30, 15), (40, 20), (55, 20), (60, 30), (100, 50)):
        r, _ = strategy_returns(btc, cash, 1, e, x)
        print(f"{e:3d}/{x:<3d} total {fmt(metrics(r.loc[START:END], 365))} || OOS {fmt(metrics(r.loc[SPLIT:END], 365))}")

    # Contrôle 50/50 BTC/ETH depuis 2018
    cash_e = bil.pct_change().reindex(eth.index).fillna(0.0)
    r_eth, _ = strategy_returns(eth, cash_e, 1)
    both = (0.5 * ret1 + 0.5 * r_eth).loc["2018-01-01":END].dropna()
    bh_both = (0.5 * bh + 0.5 * eth.pct_change()).loc["2018-01-01":END].dropna()
    print("\n-- Contrôle 50 % BTC / 50 % ETH (2018-2026, exécution t+1)")
    print(f"{'Tendance 50/50':22s} {fmt(metrics(both, 365))}")
    print(f"{'Conservé 50/50':22s} {fmt(metrics(bh_both, 365))}")
    print(f"{'ETH tendance seul':22s} {fmt(metrics(r_eth.loc['2018-01-01':END], 365))}")
    print(f"{'OOS tendance 50/50':22s} {fmt(metrics(both.loc[SPLIT:], 365))}")

    # Poche satellite : 85 % DM + 15 % BTC tendance, rééquilibrage mensuel, jours de bourse
    prices = dm.load_prices()
    sim = dm.simulate(prices)
    dm_ret = sim["net"].loc[START:END]
    eq_btc = (1 + ret1).cumprod()
    btc_bd = eq_btc.reindex(dm_ret.index, method="ffill").pct_change()
    btc_bd.iloc[0] = eq_btc.reindex(dm_ret.index, method="ffill").iloc[0] / eq_btc.loc[:dm_ret.index[0]].iloc[0] - 1
    month_ends = set(dm_ret.groupby(dm_ret.index.to_period("M")).tail(1).index)
    w_dm, w_btc, mix = 0.85, 0.15, []
    for dt in dm_ret.index:
        a, b = w_dm * (1 + dm_ret[dt]), w_btc * (1 + btc_bd[dt])
        total = a + b
        mix.append(total - 1)
        if dt in month_ends:
            cost = abs(b / total - 0.15) * 2 * 0.0005  # frais de rééquilibrage entre les deux poches
            mix[-1] -= cost
            w_dm, w_btc = 0.85, 0.15
        else:
            w_dm, w_btc = a / total, b / total
    mix = pd.Series(mix, index=dm_ret.index)
    m_dm, m_mix = metrics(dm_ret, 252), metrics(mix, 252)
    print("\n-- Poche satellite (2015-2026, jours de bourse)")
    print(f"{'DM 1,0x seul':22s} {fmt(m_dm)}")
    print(f"{'85% DM + 15% BTC tend.':22s} {fmt(m_mix)}")
    print(f"Corrélation journalière DM / BTC tendance : {dm_ret.corr(btc_bd):.2f}")
    print("   dont OOS 2021-2026 (information) :")
    print(f"{'DM 1,0x seul':22s} {fmt(metrics(dm_ret.loc[SPLIT:], 252))}")
    print(f"{'85% DM + 15% BTC tend.':22s} {fmt(metrics(mix.loc[SPLIT:], 252))}")

    # Verdict
    full, is_, oos = "2015-2026", "IS 2015-2020", "OOS 2021-2026"
    t = "Tendance Close[t+1]"
    p = f"Passif {exposure * 100:.0f}% BTC"
    c1 = (res[(full, t)]["MaxDD"] >= -40
          and all(res[(k, t)]["Sharpe"] > res[(k, "BTC conservé")]["Sharpe"] and res[(k, t)]["Sharpe"] > res[(k, p)]["Sharpe"] for k in (is_, oos)))
    c2 = res[(oos, t)]["CAGR"] >= 20 and res[(oos, t)]["Sharpe"] >= 0.80
    c3 = (m_mix["CAGR"] - m_dm["CAGR"] >= 2.0 and m_mix["Sharpe"] > m_dm["Sharpe"] and m_mix["MaxDD"] >= m_dm["MaxDD"] - 3)
    print("\n=== Verdict (critères fixés avant le test) ===")
    print(f"1. MaxDD >= -40 % et Sharpe > BTC conservé et > passif, en IS et OOS : {'OUI' if c1 else 'NON'}")
    print(f"2. OOS : CAGR >= 20 % et Sharpe >= 0,80 : {'OUI' if c2 else 'NON'}")
    print(f"3. Satellite : +2 pts de CAGR, Sharpe supérieur, MaxDD dégradé de 3 pts au plus : {'OUI' if c3 else 'NON'} "
          f"(écart CAGR {m_mix['CAGR'] - m_dm['CAGR']:+.2f}, Sharpe {m_mix['Sharpe']:.2f} contre {m_dm['Sharpe']:.2f}, "
          f"MaxDD {m_mix['MaxDD']:.1f} contre {m_dm['MaxDD']:.1f})")
    print(f"RETENUE : {'OUI' if (c1 and c2 and c3) else 'NON'}")


if __name__ == "__main__":
    main()
