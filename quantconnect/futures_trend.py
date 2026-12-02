# region imports
from AlgorithmImports import *
import numpy as np
# endregion


class FuturesTrend(QCAlgorithm):
    """Suivi de tendance sur contrats a terme, long ou short, toutes classes d'actifs.

    Signal mensuel : signe de la moyenne des rendements 3, 6 et 12 mois du contrat continu.
    Taille : meme risque par marche (1,5 % de volatilite annualisee du capital, volatilite 60 jours).
    Execution le lendemain du calcul. Frais du courtier par defaut + glissement de 0,02 %.
    """

    TICKERS = ["ES", "NQ", "ZN", "ZB", "ZF", "GC", "SI", "HG", "CL", "NG", "6E", "6J", "6B", "6A", "ZC", "ZS", "ZW"]
    RISK = 0.015
    MAX_WEIGHT = 0.5
    LOOKBACKS = (63, 126, 252)

    def initialize(self):
        self.set_start_date(2010, 1, 1)
        self.set_end_date(2026, 11, 30)
        self.set_cash(1000000)
        self._spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.set_benchmark(self._spy)
        self._futures = []
        for ticker in self.TICKERS:
            future = self.add_future(ticker, Resolution.DAILY,
                                     data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO,
                                     data_mapping_mode=DataMappingMode.OPEN_INTEREST,
                                     contract_depth_offset=0)
            self._futures.append(future)
        self._month = -1
        self._targets = {}
        self._rebalance_due = False
        self._held = {}
        self._values = {}
        self._spy_px = {}
        self._orders = 0
        self._logged = 0
        self._logged_orders = 0
        self.schedule.on(self.date_rules.every_day("SPY"), self.time_rules.at(10, 0), self._daily)

    def on_securities_changed(self, changes):
        for security in changes.added_securities:
            if security.type == SecurityType.FUTURE:
                security.set_slippage_model(ConstantSlippageModel(0.0002))

    def _daily(self):
        self._values[self.time.date()] = self.portfolio.total_portfolio_value
        spy_price = self.securities[self._spy].price
        if spy_price > 0:
            self._spy_px[self.time.date()] = spy_price

        # roulement : si le contrat detenu n'est plus le contrat de reference, on bascule la position
        for future in self._futures:
            held = self._held.get(future.symbol)
            mapped = future.mapped
            if held is None or mapped is None or held == mapped:
                continue
            qty = self.portfolio[held].quantity
            if qty != 0:
                self.liquidate(held)
                if mapped in self.securities and self.securities[mapped].price > 0:
                    self.market_order(mapped, qty)
                    self._orders += 2
            self._held[future.symbol] = mapped

        if self._rebalance_due:
            self._rebalance_due = False
            self._rebalance()
        if self.time.month != self._month:
            self._month = self.time.month
            self._compute_targets()
            self._rebalance_due = True

    def _compute_targets(self):
        targets = {}
        for future in self._futures:
            hist = self.history(future.symbol, 260, Resolution.DAILY)
            if hist.empty:
                continue
            closes = hist["close"].dropna().values
            if len(closes) < 253 or closes.min() <= 0:
                continue
            score = np.mean([closes[-1] / closes[-1 - lb] - 1 for lb in self.LOOKBACKS])
            returns = np.diff(closes[-61:]) / closes[-61:-1]
            vol = returns.std() * np.sqrt(252)
            # garde-fous de donnees : serie trop plate ou volatilite aberrante -> marche ignore ce mois-ci
            if score == 0 or vol < 0.02 or np.count_nonzero(returns) < 40:
                continue
            targets[future.symbol] = float(np.sign(score) * min(self.RISK / vol, self.MAX_WEIGHT))
        self._targets = targets
        if self._logged < 3:
            self._logged += 1
            self.debug("CIBLES " + ", ".join(f"{k.value}:{v:+.2f}" for k, v in targets.items()))

    def _rebalance(self):
        equity = self.portfolio.total_portfolio_value
        notes = []
        for future in self._futures:
            mapped = future.mapped
            if mapped is None or mapped not in self.securities:
                continue
            security = self.securities[mapped]
            if security.price <= 0:
                continue
            weight = self._targets.get(future.symbol, 0.0)
            multiplier = security.symbol_properties.contract_multiplier
            qty = int(round(weight * equity / (security.price * multiplier)))
            held = self._held.get(future.symbol)
            if held is not None and held != mapped and self.portfolio[held].quantity != 0:
                self.liquidate(held)
            current = self.portfolio[mapped].quantity
            if qty != current:
                self.market_order(mapped, qty - current)
                self._orders += 1
            self._held[future.symbol] = mapped
            notes.append(f"{future.symbol.value} w{weight:+.2f} px{security.price:.4f} x{multiplier:g} q{qty}")
        if self._logged_orders < 2:
            self._logged_orders += 1
            self.debug("ORDRES " + " | ".join(notes))

    def on_end_of_algorithm(self):
        s = pd.Series(self._values).sort_index()
        s.index = pd.to_datetime(s.index)
        r = s.pct_change().dropna()
        p = pd.Series(self._spy_px).sort_index()
        p.index = pd.to_datetime(p.index)
        spy = p.pct_change().reindex(r.index).fillna(0)

        def stats(x):
            if len(x) < 20:
                return "n/a"
            eq = (1 + x).cumprod()
            years = (x.index[-1] - x.index[0]).days / 365.25
            cagr = eq.iloc[-1] ** (1 / years) - 1
            sharpe = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0
            dd = (eq / eq.cummax() - 1).min()
            return f"{cagr * 100:.2f}% / {sharpe:.2f} / {dd * 100:.1f}%"

        split = pd.Timestamp("2019-01-01")
        mix = 0.7 * spy + 0.3 * r
        yearly = ((1 + r).groupby(r.index.year).prod() - 1) * 100
        self.debug("RESULTAT tendance " + stats(r) + " | 2010-18 " + stats(r[r.index < split]) + " | 2019-26 " + stats(r[r.index >= split]))
        self.debug("RESULTAT SPY " + stats(spy) + " | 70/30 " + stats(mix) + f" | corr {r.corr(spy):.2f} | vol {r.std() * np.sqrt(252) * 100:.1f}% | ordres {self._orders}")
        self.debug("ANNEES " + ", ".join(f"{y}: {v:.1f}" for y, v in yearly.items()))
        self.set_runtime_statistic("Tendance CAGR/Sharpe/MaxDD", stats(r))
