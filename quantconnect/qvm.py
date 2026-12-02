# region imports
from AlgorithmImports import *
import numpy as np
# endregion


class PctFee(FeeModel):
    """Frais de 0,10 % du montant de chaque ordre."""

    def get_order_fee(self, parameters):
        value = parameters.order.absolute_quantity * parameters.security.price
        return OrderFee(CashAmount(0.001 * value, "USD"))


class QualityValueMomentum(QCAlgorithm):
    """Idée 5 : Quality + Value + Momentum, Top 25 équipondéré, mensuel, buffer Top 50.

    Univers : actions ordinaires US, prix >= 5 $, capitalisation >= 1 Md$, 1 000 plus gros volumes en dollars.
    Score : moyenne de 3 rangs centiles (qualité = ROE et faible dette ; valorisation = FCF yield ; momentum 12-1).
    """

    N, KEEP, UNIVERSE_SIZE = 25, 50, 1000

    def initialize(self):
        self.set_start_date(2006, 1, 1)
        self.set_end_date(2026, 11, 30)
        self.set_cash(1000000)
        self.universe_settings.resolution = Resolution.DAILY
        self.set_security_initializer(self._init_security)
        self._spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.set_benchmark(self._spy)
        self.add_universe(self._select)
        self._month = -1
        self._targets = []
        self._pending = False
        self._values = {}
        self._logged = 0
        self.schedule.on(self.date_rules.every_day("SPY"), self.time_rules.at(9, 0), self._trade)

    def _init_security(self, security):
        security.set_fee_model(PctFee())
        if security.price == 0:
            try:
                for bar in self.get_last_known_prices(security):
                    security.set_market_price(bar)
            except Exception:
                pass

    def _select(self, fundamental):
        if self.time.month == self._month:
            return Universe.UNCHANGED
        self._month = self.time.month

        base = [f for f in fundamental
                if f.has_fundamental_data and f.price >= 5 and f.market_cap >= 1e9
                and f.security_reference.security_type == "ST00000001" and f.security_reference.is_primary_share]
        base = sorted(base, key=lambda f: f.dollar_volume, reverse=True)[:self.UNIVERSE_SIZE]

        rows = []
        for f in base:
            roe = f.operation_ratios.roe.value
            de = f.operation_ratios.total_debt_equity_ratio.value
            fcf = f.valuation_ratios.fcf_yield
            if any(x is None or np.isnan(x) for x in (roe, de, fcf)) or fcf <= 0 or de < 0:
                continue
            rows.append((f.symbol, roe, de, fcf))
        if len(rows) < self.KEEP:
            return Universe.UNCHANGED

        symbols = [r[0] for r in rows]
        hist = self.history(symbols, 253, Resolution.DAILY)
        if hist.empty:
            return Universe.UNCHANGED
        closes = hist["close"].unstack(level=0)
        mom = {}
        for s in symbols:
            try:
                c = closes[s].dropna()
            except Exception:
                continue
            if len(c) >= 250:
                mom[s] = c.iloc[-22] / c.iloc[0] - 1
        if self._logged < 3:
            self._logged += 1
            self.debug(f"{self.time.date()} univers {len(base)} | filtres {len(rows)} | avec momentum {len(mom)}")

        df = pd.DataFrame([(s, roe, de, fcf, mom[s]) for s, roe, de, fcf in rows if s in mom],
                          columns=["symbol", "roe", "de", "fcf", "mom"]).set_index("symbol")
        if len(df) < self.KEEP:
            return Universe.UNCHANGED
        pct = lambda col, asc=True: df[col].rank(pct=True, ascending=asc) * 100
        quality = (pct("roe") + pct("de", False)) / 2
        df["score"] = (quality + pct("fcf") + pct("mom")) / 3
        ranked = list(df.sort_values("score", ascending=False).index)

        held = [s for s in self._targets if self.portfolio[s].invested]
        kept = [s for s in held if s in ranked[:self.KEEP]][:self.N]
        self._targets = kept + [s for s in ranked[:self.N] if s not in kept][:self.N - len(kept)]
        self._pending = True
        return self._targets

    def _trade(self):
        """Ordres passés à 9h00, marché fermé : exécutés à l'ouverture du jour."""
        if not self._pending:
            return
        self._pending = False
        ready = [s for s in self._targets if s in self.securities and self.securities[s].price > 0]
        targets = [PortfolioTarget(s, 1.0 / self.N) for s in ready]
        self.set_holdings(targets, True)

    def on_data(self, data):
        self._values[self.time.date()] = self.portfolio.total_portfolio_value

    def on_end_of_algorithm(self):
        s = pd.Series(self._values).sort_index()
        s.index = pd.to_datetime(s.index)
        r = s.pct_change().dropna()

        def stats(x):
            if len(x) < 20:
                return "n/a"
            eq = (1 + x).cumprod()
            years = (x.index[-1] - x.index[0]).days / 365.25
            cagr = eq.iloc[-1] ** (1 / years) - 1
            sharpe = x.mean() / x.std() * np.sqrt(252)
            dd = (eq / eq.cummax() - 1).min()
            return f"{cagr * 100:.2f}% / {sharpe:.2f} / {dd * 100:.1f}%"

        split = pd.Timestamp("2019-01-01")
        self.set_runtime_statistic("Complet CAGR/Sharpe/MaxDD", stats(r))
        self.set_runtime_statistic("IS 2006-2018", stats(r[r.index < split]))
        self.set_runtime_statistic("OOS 2019-2026", stats(r[r.index >= split]))
        self.log(f"RESULTAT complet {stats(r)} | IS {stats(r[r.index < split])} | OOS {stats(r[r.index >= split])}")
        yearly = ((1 + r).groupby(r.index.year).prod() - 1) * 100
        self.log("ANNEES " + ", ".join(f"{y}: {v:.1f}" for y, v in yearly.items()))
