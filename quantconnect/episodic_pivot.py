# region imports
from AlgorithmImports import *
import numpy as np
from collections import deque
# endregion


class PctFee(FeeModel):
    """Frais de 0,10 % du montant de chaque ordre."""

    def get_order_fee(self, parameters):
        value = parameters.order.absolute_quantity * parameters.security.price
        return OrderFee(CashAmount(0.001 * value, "USD"))


class EpisodicPivot(QCAlgorithm):
    """Idee 2 : achat apres un bond a l'ouverture sur gros volume (proxy d'une surprise de resultats).

    Univers : actions ordinaires US, prix >= 10 $, capitalisation 0,5 a 20 Md$, volume moyen 20 j >= 10 M$.
    Signal (cloture t) : ouverture >= +10 % sur la cloture precedente, volume >= 3 x sa moyenne 20 j,
    cloture > ouverture, cloture dans les 40 % hauts de la bougie, hausse 6 mois avant le bond < 100 %.
    Achat a l'ouverture suivante, 10 positions de 10 %. Sorties : stop au plus bas du jour du bond,
    cloture sous la moyenne 20 jours, ou 60 jours de bourse.
    """

    MAX_POS, HOLD_DAYS, WEIGHT = 10, 60, 0.10

    def initialize(self):
        self.set_start_date(2006, 1, 1)
        self.set_end_date(2026, 11, 30)
        self.set_cash(1000000)
        self.universe_settings.resolution = Resolution.DAILY
        self.set_security_initializer(self._init_security)
        self._spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.set_benchmark(self._spy)
        self.add_universe(self._select)
        self._tick = 0
        self._track = {}    # symbole -> [dernier tick, dernier prix ajuste, volumes 20 j, volumes en dollars 20 j]
        self._entries = []  # [(symbole, stop, 20 dernieres clotures)] a acheter a la prochaine ouverture
        self._pos = {}      # symbole -> etat de la position
        self._values = {}
        self._trades = 0
        self._signals = 0
        self.schedule.on(self.date_rules.every_day("SPY"), self.time_rules.at(9, 0), self._buy_at_open)

    def _init_security(self, security):
        security.set_fee_model(PctFee())
        if security.price == 0:
            try:
                for bar in self.get_last_known_prices(security):
                    security.set_market_price(bar)
            except Exception:
                pass

    def _select(self, fundamental):
        self._tick += 1
        candidates = []
        for f in fundamental:
            if f.price < 10 or not f.has_fundamental_data:
                continue
            cap = f.market_cap
            if cap < 5e8 or cap > 2e10:
                continue
            s = f.symbol
            t = self._track.get(s)
            adj, vol = f.adjusted_price, f.volume
            if t is None:
                t = self._track[s] = [0, 0.0, deque(maxlen=20), deque(maxlen=20)]
            if t[0] == self._tick - 1 and len(t[2]) == 20 and t[1] > 0:
                avg_vol = sum(t[2]) / 20
                if (adj / t[1] - 1 >= 0.10 and avg_vol > 0 and vol >= 3 * avg_vol and sum(t[3]) / 20 >= 1e7
                        and f.security_reference.security_type == "ST00000001"):
                    candidates.append((vol / avg_vol, s))
            elif t[0] != self._tick - 1:
                t[2].clear()
                t[3].clear()
            t[0], t[1] = self._tick, adj
            t[2].append(vol)
            t[3].append(f.dollar_volume)

        self._entries = []
        if candidates:
            candidates.sort(key=lambda x: -x[0])
            symbols = [s for _, s in candidates[:10]]
            hist = self.history(symbols, 130, Resolution.DAILY)
            for s in symbols:
                try:
                    h = hist.loc[s]
                except Exception:
                    continue
                if len(h) < 127:
                    continue
                o, hi, lo, c = h["open"].iloc[-1], h["high"].iloc[-1], h["low"].iloc[-1], h["close"].iloc[-1]
                prev = h["close"].iloc[-2]
                if hi <= lo or prev <= 0:
                    continue
                gap = o / prev - 1
                ibs = (c - lo) / (hi - lo)
                run_up = prev / h["close"].iloc[-127] - 1
                if gap >= 0.10 and c > o and ibs >= 0.60 and run_up < 1.0:
                    self._entries.append((s, float(lo), [float(x) for x in h["close"].iloc[-20:]]))
            self._signals += len(self._entries)
        return [e[0] for e in self._entries] + list(self._pos.keys())

    def _buy_at_open(self):
        """Ordres passes a 9h00, marche ferme : executes a l'ouverture."""
        free = self.MAX_POS - len(self._pos)
        for s, stop, closes in self._entries[:max(free, 0)]:
            if s in self._pos or s not in self.securities:
                continue
            price = self.securities[s].price
            if price <= 0:
                continue
            qty = int(self.portfolio.total_portfolio_value * self.WEIGHT / price)
            if qty <= 0:
                continue
            self._pos[s] = {"stop": stop, "days": 0, "closes": deque(closes, maxlen=20), "live": False, "ticket": None}
            self.market_order(s, qty)
        self._entries = []

    def on_order_event(self, event):
        s = event.symbol
        p = self._pos.get(s)
        if p is None:
            return
        if event.status in (OrderStatus.CANCELED, OrderStatus.INVALID):
            if not p["live"]:
                del self._pos[s]
            return
        if event.status != OrderStatus.FILLED:
            return
        if event.fill_quantity > 0:
            p["live"] = True
            p["days"] = 0
            self._trades += 1
            p["ticket"] = self.stop_market_order(s, -event.fill_quantity, round(p["stop"], 2))
        else:
            del self._pos[s]

    def on_data(self, data):
        self._values[self.time.date()] = self.portfolio.total_portfolio_value
        for s in list(self._pos.keys()):
            p = self._pos[s]
            if not p["live"]:
                p["days"] += 1
                if p["days"] > 3:
                    del self._pos[s]
                continue
            if not self.portfolio[s].invested:
                del self._pos[s]
                continue
            bar = data.bars.get(s)
            if bar is None:
                continue
            p["days"] += 1
            p["closes"].append(float(bar.close))
            below_average = len(p["closes"]) == 20 and bar.close < sum(p["closes"]) / 20
            if below_average or p["days"] >= self.HOLD_DAYS:
                self.liquidate(s)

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
            sharpe = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0
            dd = (eq / eq.cummax() - 1).min()
            return f"{cagr * 100:.2f}% / {sharpe:.2f} / {dd * 100:.1f}%"

        split = pd.Timestamp("2019-01-01")
        self.set_runtime_statistic("Complet CAGR/Sharpe/MaxDD", stats(r))
        self.set_runtime_statistic("IS 2006-2018", stats(r[r.index < split]))
        self.set_runtime_statistic("OOS 2019-2026", stats(r[r.index >= split]))
        self.set_runtime_statistic("Signaux / trades", f"{self._signals} / {self._trades}")
        self.log(f"RESULTAT complet {stats(r)} | IS {stats(r[r.index < split])} | OOS {stats(r[r.index >= split])} | signaux {self._signals} trades {self._trades}")
        yearly = ((1 + r).groupby(r.index.year).prod() - 1) * 100
        self.log("ANNEES " + ", ".join(f"{y}: {v:.1f}" for y, v in yearly.items()))
