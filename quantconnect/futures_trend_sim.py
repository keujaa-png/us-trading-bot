# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
# endregion


class TrendSim(QCAlgorithm):
    """Suivi de tendance sur 17 contrats a terme, simule sur les series continues ajustees.

    Aucun ordre n'est passe : les executions journalieres de LEAN sur des contrats peu
    liquides faussaient le resultat. Les couts sont retires explicitement.
    """

    FIN = ["ES", "NQ", "ZN", "ZB", "ZF", "6E", "6J", "6B", "6A"]
    PHYS = ["GC", "SI", "HG", "CL", "NG"]
    GRAINS = ["ZC", "ZS", "ZW"]
    MAPPING = DataMappingMode.OPEN_INTEREST
    # Marches dont la serie continue journaliere ne contient aucun saut aberrant (controle DATA ci-dessous)
    CLEAN = ["ES", "NQ", "ZN", "ZB", "ZF", "6E", "ZC", "ZS", "ZW"]
    RISK = 0.015
    MAX_WEIGHT = 0.5
    LOOKBACKS = (63, 126, 252)

    def initialize(self):
        self.set_start_date(2010, 1, 1)
        self.set_end_date(2026, 8, 31)
        self.set_cash(1000000)
        self._spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self._bil = self.add_equity("BIL", Resolution.DAILY).symbol
        self._futures = {}
        for ticker in self.FIN + self.PHYS + self.GRAINS:
            future = self.add_future(ticker, Resolution.DAILY,
                                     data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO,
                                     data_mapping_mode=self.MAPPING,
                                     contract_depth_offset=0)
            self._futures[ticker] = future.symbol
        self._rows = []
        self._dates = []
        self.schedule.on(self.date_rules.every_day("SPY"), self.time_rules.at(10, 0), self._record)

    def _record(self):
        row = {}
        for name, symbol in list(self._futures.items()) + [("SPY", self._spy), ("BIL", self._bil)]:
            price = self.securities[symbol].price
            row[name] = price if price > 0 else np.nan
        self._rows.append(row)
        self._dates.append(self.time.date())

    def _stats(self, r, cash):
        equity = (1 + r).cumprod()
        years = len(r) / 252
        cagr = equity.iloc[-1] ** (1 / years) - 1
        excess = r - cash
        sharpe = excess.mean() / excess.std() * 252 ** 0.5
        mdd = (equity / equity.cummax() - 1).min()
        return f"CAGR {cagr * 100:.2f}% | vol {r.std() * 252 ** 0.5 * 100:.1f}% | Sharpe {sharpe:.2f} | MaxDD {mdd * 100:.1f}%"

    def on_end_of_algorithm(self):
        px = pd.DataFrame(self._rows, index=pd.to_datetime(self._dates)).ffill()
        rets = px.pct_change()
        markets = list(self._futures.keys())
        for m in markets:
            s = px[m].dropna()
            r = rets[m].dropna()
            worst = r.abs().idxmax()
            years = (s.index[-1] - s.index[0]).days / 365.25
            annual = (s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1
            self.debug(f"DATA {m} {s.index[0].date()} {s.iloc[0]:.4f} -> {s.iloc[-1]:.4f} | an {annual * 100:.1f}% | "
                       f"vol {r.std() * 252 ** 0.5 * 100:.1f}% | max jour {r[worst] * 100:.1f}% le {worst.date()} | "
                       f"jours >10% : {int((r.abs() > 0.10).sum())}")

        self._evaluate("17 MARCHES", px, rets, markets)
        self._evaluate("9 MARCHES FIABLES", px, rets, self.CLEAN)

    def _evaluate(self, label, px, rets, markets):
        fut = px[markets]
        fr = rets[markets]
        score = sum(fut / fut.shift(lb) - 1 for lb in self.LOOKBACKS) / len(self.LOOKBACKS)
        vol = fr.rolling(60).std() * 252 ** 0.5
        moving = (fr.abs() > 0).rolling(60).sum()
        raw = np.sign(score) * (self.RISK / vol).clip(upper=self.MAX_WEIGHT)
        raw = raw.where((vol >= 0.02) & (moving >= 40))

        idx = px.index
        last = pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max()
        decisions = raw.loc[last.values].fillna(0.0)
        w = decisions.reindex(idx).ffill().shift(2).fillna(0.0)

        leg = {}
        rolls = {}
        for m in self.FIN:
            leg[m], rolls[m] = 0.0001, 4
        for m in self.PHYS:
            leg[m], rolls[m] = 0.0003, 6
        for m in self.GRAINS:
            leg[m], rolls[m] = 0.0005, 6
        leg = pd.Series(leg)[markets]
        rolls = pd.Series(rolls)[markets]
        cost = (w.diff().abs().fillna(0.0) * leg).sum(axis=1) + (w.abs() * leg * 2 * rolls / 252).sum(axis=1)
        contrib = w * fr.fillna(0.0)
        gross = contrib.sum(axis=1)

        start = (w.abs().sum(axis=1) > 0).idxmax()
        cash = rets["BIL"].fillna(0.0).loc[start:]
        spy = rets["SPY"].fillna(0.0).loc[start:]
        gross = gross.loc[start:]
        cost = cost.loc[start:]
        trend = gross - cost + cash
        trend3 = gross - 3 * cost + cash
        mix = 0.7 * spy + 0.3 * trend

        self.debug(f"{label} | PERIODE {start.date()} -> {idx[-1].date()} | exposition brute moyenne {w.abs().sum(axis=1).loc[start:].mean() * 100:.0f}% | "
                   f"couts {cost.mean() * 252 * 100:.2f}%/an | cash (BIL) {cash.mean() * 252 * 100:.2f}%/an")
        self.debug(label + " | " + "RESULTAT TENDANCE " + self._stats(trend, cash) + f" | hors interets {(gross - cost).mean() * 252 * 100:.2f}%/an")
        self.debug(label + " | " + "RESULTAT TENDANCE couts x3 " + self._stats(trend3, cash))
        self.debug(label + " | " + "RESULTAT SPY " + self._stats(spy, cash))
        self.debug(label + " | " + "RESULTAT MIX 70 SPY / 30 TENDANCE " + self._stats(mix, cash))
        split = pd.Timestamp(2019, 1, 1)
        self.debug(label + " | " + "TENDANCE avant 2019 " + self._stats(trend[trend.index < split], cash[cash.index < split]))
        self.debug(label + " | " + "TENDANCE depuis 2019 " + self._stats(trend[trend.index >= split], cash[cash.index >= split]))
        monthly_t = (1 + trend - cash).groupby([trend.index.year, trend.index.month]).prod() - 1
        monthly_s = (1 + spy - cash).groupby([spy.index.year, spy.index.month]).prod() - 1
        self.debug(label + " | " + f"CORRELATION avec SPY : jour {(trend - cash).corr(spy - cash):.2f} | mois {monthly_t.corr(monthly_s):.2f}")

        parts = []
        for name, group in (("actions", ["ES", "NQ"]), ("taux", ["ZN", "ZB", "ZF"]), ("devises", ["6E", "6J", "6B", "6A"]),
                            ("metaux", ["GC", "SI", "HG"]), ("energie", ["CL", "NG"]), ("grains", self.GRAINS)):
            group = [m for m in group if m in markets]
            if not group:
                continue
            parts.append(f"{name} {contrib[group].loc[start:].sum(axis=1).mean() * 252 * 100:+.2f}%")
        self.debug(label + " | " + "CONTRIBUTION par an avant couts | " + " | ".join(parts))

        yearly_t = (1 + trend).groupby(trend.index.year).prod() - 1
        yearly_s = (1 + spy).groupby(spy.index.year).prod() - 1
        parts = [f"{y}: {yearly_t[y] * 100:+.1f}/{yearly_s[y] * 100:+.1f}" for y in yearly_t.index]
        for i in range(0, len(parts), 6):
            self.debug(label + " | " + "ANNEES tendance/SPY | " + " | ".join(parts[i:i + 6]))
