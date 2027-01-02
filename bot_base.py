"""Robot Alpaca pour la stratégie « base » sans marge (Dual Momentum 1,0x + tendance SSO/QLD filtrée + or et obligations). Paper par défaut.

Usage :
    python bot_base.py --dry-run          # affiche signaux, cibles et ordres prévus ; n'envoie RIEN
    python bot_base.py --force            # premier lancement : entre en position tout de suite
    python bot_base.py                    # exécution du jour (ne traite qu'en fin de semaine / fin de mois)
    python bot_base.py --check-window     # mode cron : attend 15h50 New York puis exécute

Clés lues dans .env (ALPACA_API_KEY, ALPACA_SECRET_KEY). PAPER_TRADING=false passe en argent réel.
"""
import logging
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from dotenv import load_dotenv

from alpaca.common.exceptions import APIError
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, OrderStatus, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest, MarketOrderRequest

import base_strategy as bs

NY = ZoneInfo("America/New_York")
EXEC_HOUR, EXEC_MINUTE = 15, 50
FINAL = {OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED, OrderStatus.EXPIRED}

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s",
                    handlers=[logging.FileHandler("trading_bot.log"), logging.StreamHandler()])
log = logging.getLogger("BaseBot")


def notify(message: str):
    webhook = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        return
    try:
        requests.post(webhook, json={"content": message}, timeout=10)
    except Exception as e:
        log.warning(f"Alerte Discord non envoyée : {e}")


def wait_for_fill(tc: TradingClient, order_id, timeout: int = 45):
    start = time.time()
    order = tc.get_order_by_id(order_id)
    while order.status not in FINAL and time.time() - start < timeout:
        time.sleep(1.5)
        order = tc.get_order_by_id(order_id)
    if order.status != OrderStatus.FILLED:
        log.warning(f"Ordre {order.symbol} non exécuté (statut {order.status})")
    return order


def fetch_closes(dc: StockHistoricalDataClient) -> pd.DataFrame:
    """Clôtures ajustées (~18 mois) + dernier prix en direct comme clôture du jour."""
    now = datetime.now(timezone.utc)
    bars = dc.get_stock_bars(StockBarsRequest(
        symbol_or_symbols=bs.SIGNAL_TICKERS, timeframe=TimeFrame.Day, start=now - timedelta(days=560),
        end=now.replace(hour=0, minute=0, second=0, microsecond=0), adjustment=Adjustment.ALL, feed=DataFeed.IEX)).df
    closes = bars["close"].unstack(level=0)
    closes.index = pd.DatetimeIndex(closes.index).tz_convert(NY).normalize().tz_localize(None)
    latest = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=bs.SIGNAL_TICKERS, feed=DataFeed.IEX))
    today = pd.Timestamp(datetime.now(NY).date())
    closes.loc[today] = {s: float(latest[s].price) for s in bs.SIGNAL_TICKERS}
    return closes[bs.SIGNAL_TICKERS].sort_index().dropna()


def fetch_monde(dc: StockHistoricalDataClient) -> pd.DataFrame:
    """3 ans et demi de clôtures ajustées des pays, d'EFA, d'EEM et de SPY, et leur prix d'il y a un quart d'heure comme clôture du jour.

    Flux complet (SIP) : plusieurs de ces ETF s'échangent trop peu sur IEX. Lu à part, pour qu'un pays sans cours n'efface jamais un jour des autres titres."""
    now = datetime.now(timezone.utc)
    minuit = now.replace(hour=0, minute=0, second=0, microsecond=0)
    lire = lambda pas, debut, fin: dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=bs.MONDE_TICKERS, timeframe=pas, start=debut, end=fin, adjustment=Adjustment.ALL, feed=DataFeed.SIP)).df["close"].unstack(level=0)
    c = lire(TimeFrame.Day, now - timedelta(days=1280), minuit)
    c.index = pd.DatetimeIndex(c.index).tz_convert(NY).normalize().tz_localize(None)
    today = pd.Timestamp(datetime.now(NY).date())
    c = c[c.index < today].reindex(columns=bs.MONDE_TICKERS)
    d = lire(TimeFrame.Minute, now - timedelta(hours=6), now - timedelta(minutes=16)) if datetime.now(NY).weekday() < 5 else pd.DataFrame()
    if len(d):
        d = d[pd.DatetimeIndex(d.index).tz_convert(NY).normalize().tz_localize(None) == today]
    if len(d):
        c.loc[today] = d.ffill().iloc[-1].reindex(bs.MONDE_TICKERS)
    return c.sort_index().ffill(limit=5)


def monde(dc, positions) -> pd.DataFrame | None:
    """Clôtures des pays, ou None si elles sont illisibles : Dual Momentum reste alors sur les secteurs US. Si un pays est détenu, on s'arrête plutôt que de le vendre à l'aveugle."""
    for essai in range(3):
        time.sleep(5 * essai)
        try:
            c = fetch_monde(dc)
            bs.bascule(c, c.index[-1])
            return c
        except Exception as e:
            erreur = e
    if any(s in bs.PAYS for s in positions):
        raise RuntimeError(f"Cours des pays illisibles ({type(erreur).__name__}) alors qu'un pays est détenu : rien n'est changé aujourd'hui.")
    log.warning(f"Cours des pays illisibles ({type(erreur).__name__}) : Dual Momentum reste sur les secteurs US.")
    return None


def period_end_flags(tc: TradingClient):
    """Aujourd'hui est-il le dernier jour de bourse de la semaine / du mois ? (calendrier officiel Alpaca)"""
    today = datetime.now(NY).date()
    cal = tc.get_calendar(GetCalendarRequest(start=today, end=today + timedelta(days=10)))
    days = [c.date for c in cal if c.date > today]
    nxt = days[0]
    return nxt.isocalendar()[:2] != today.isocalendar()[:2], nxt.month != today.month


def already_traded_today(tc: TradingClient) -> bool:
    """Un autre passage a-t-il déjà traité aujourd'hui ? (le 3 déc. 2026, deux passages simultanés ont tout acheté en double)"""
    start = datetime.now(NY).replace(hour=0, minute=0, second=0, microsecond=0)
    orders = tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.ALL, after=start, limit=500))
    return any(o.symbol in bs.HOLDABLE and o.status not in (OrderStatus.REJECTED, OrderStatus.CANCELED) for o in orders)


def order_id(symbol: str, side: OrderSide) -> str:
    """Identifiant unique par jour, titre et sens : Alpaca refuse le second ordre si deux passages se croisent."""
    return f"base-{datetime.now(NY):%Y%m%d-%H}-{symbol}-{side.value}"


def wait_for_window() -> bool:
    ny = datetime.now(NY)
    if ny.hour != EXEC_HOUR:
        log.info(f"Hors fenêtre d'exécution (NY={ny:%H:%M}). Arrêt propre.")
        return False
    wait_s = (ny.replace(minute=EXEC_MINUTE, second=0, microsecond=0) - ny).total_seconds()
    if wait_s > 0:
        log.info(f"Attente de {wait_s / 60:.0f} min jusqu'à {EXEC_HOUR}h{EXEC_MINUTE} NY...")
        time.sleep(wait_s)
    return True


def run(check_window=False, dry_run=False, force=False):
    load_dotenv()
    key, secret = os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"]
    paper = os.getenv("PAPER_TRADING", "true").lower() != "false"
    if check_window and not wait_for_window():
        return
    chez_ibkr = os.getenv("COURTIER", "alpaca").strip().lower() == "ibkr"
    mode = ("IBKR" if chez_ibkr else "PAPER" if paper else "LIVE (ARGENT RÉEL)") + (" - DRY RUN" if dry_run else "")
    log.info(f"=== Stratégie base ({mode}) | NY {datetime.now(NY):%Y-%m-%d %H:%M} ===")

    tc = TradingClient(key, secret, paper=paper)
    dc = StockHistoricalDataClient(key, secret)
    if chez_ibkr:
        import ibkr
        tc = ibkr.compte(TradingClient(key, secret, paper=True), dc, client=72)      # 71 est pris par lanceur.py, qui appelle ce programme
    if not tc.get_clock().is_open:
        if not dry_run:
            log.info("Marché US fermé. Aucune action.")
            return
        log.info("Marché US fermé : dry-run poursuivi avec les derniers cours connus.")

    account = tc.get_account()
    equity = float(account.equity)
    leverage = bs.DM_LEVERAGE
    if float(account.multiplier or 1) < 2 and leverage > 1:
        log.warning("Compte sans marge (capital < 2 000 $ ?) : Dual Momentum exécuté sans levier (1,0x).")
        leverage = 1.0

    week_end, month_end = period_end_flags(tc)
    positions = {p.symbol: float(p.market_value) for p in tc.get_all_positions()}
    d = bs.decide(fetch_closes(dc), week_end, month_end, leverage, force, monde(dc, positions))
    if d["pays"]:
        log.info(f"Autres pays : {'OUVERTS' if d['pays']['ouvert'] else 'fermés'} (reste du monde {d['pays']['monde']:+.0%} sur 3 ans, S&P 500 {d['pays']['us']:+.0%})")
    log.info(f"Dual Momentum (signal du {d['dm_asof'].date()}) : {d['dm']}")
    log.info(f"Tendance (signal du {d['trend_asof'].date()}) : {d['trend']}")
    log.info("Filtres du levier : " + ", ".join(f"{n} {'en hausse' if v else 'EN BAISSE, moitié du levier coupée'}" for n, v in d["filtres"].items()))
    log.info(f"Cibles (% du capital) : " + ", ".join(f"{k} {v * 100:.1f}%" for k, v in d["targets"].items())
             + f" | exposition totale {sum(d['targets'].values()) * 100:.0f}%")

    foreign = [s for s in positions if s not in bs.HOLDABLE]
    if foreign:
        log.warning(f"Positions hors stratégie laissées intactes : {foreign}")
    positions = {s: v for s, v in positions.items() if s in bs.HOLDABLE}

    if not positions and not d["rebalance"]:
        d["rebalance"], d["reason"] = True, "premier lancement (aucune position de la stratégie)"
    exposure, target = sum(positions.values()) / equity, sum(d["targets"].values())
    if not d["rebalance"] and exposure > target + 0.15:   # n'arrive qu'après une anomalie, comme le double achat du 3 déc. 2026
        d["rebalance"], d["reason"] = True, f"exposition anormale ({exposure:.0%} du capital au lieu de {target:.0%})"
    if not d["rebalance"]:
        log.info("Ni fin de semaine avec changement de tendance, ni fin de mois : aucun ordre aujourd'hui.")
        return
    orders = bs.plan_orders(d["targets"], positions, equity)
    log.info(f"Rééquilibrage ({d['reason']}) | capital ${equity:,.2f} | ordres prévus : {orders or 'aucun'}")
    if dry_run or not orders:
        return
    if not force and already_traded_today(tc):
        log.info("Ordres déjà passés aujourd'hui par une autre exécution : rien à refaire.")
        return

    done = []
    for sym, amount in orders:  # ventes d'abord (montants négatifs), puis achats
        try:
            if amount < 0 and sym not in d["targets"]:
                order = tc.close_position(sym)
            elif amount < 0:
                order = tc.submit_order(MarketOrderRequest(symbol=sym, notional=abs(amount), side=OrderSide.SELL, time_in_force=TimeInForce.DAY,
                                                           client_order_id=order_id(sym, OrderSide.SELL)))
            else:
                bp = float(tc.get_account().buying_power)
                amount = round(min(amount, bp * 0.98), 2)
                if amount < 10:
                    log.warning(f"Pouvoir d'achat insuffisant pour {sym}.")
                    continue
                order = tc.submit_order(MarketOrderRequest(symbol=sym, notional=amount, side=OrderSide.BUY, time_in_force=TimeInForce.DAY,
                                                           client_order_id=order_id(sym, OrderSide.BUY)))
        except APIError as e:           # un titre refusé ne doit pas empêcher les autres de passer
            if type(e).__name__ == "TropPetit":
                log.info(f"{e} Laissé tel quel.")
            else:
                log.error(f"Ordre {sym} {amount:+,.0f}$ refusé : {e}")
                done.append(f"{sym} {amount:+,.0f}$ (refusé)")
            continue
        filled = wait_for_fill(tc, order.id)
        done.append(f"{sym} {amount:+,.0f}$ ({filled.status.value})")
        log.info(f"Ordre {done[-1]}")

    account = tc.get_account()
    notify(f"**Bot base ({mode}) - {datetime.now(NY):%Y-%m-%d}** | {d['reason']}\n"
           f"Capital **${float(account.equity):,.2f}** | cash ${float(account.cash):,.2f}\n" + "\n".join(done))
    log.info("Exécution terminée.")


if __name__ == "__main__":
    try:
        run("--check-window" in sys.argv, "--dry-run" in sys.argv, "--force" in sys.argv)
    except Exception as exc:
        log.exception("Erreur critique")
        notify(f"🚨 **ERREUR BOT BASE** : `{exc}`")
        sys.exit(1)
