"""Robot d'exécution quotidien sur Alpaca (paper par défaut).

Usage :
    python bot.py                 # exécution immédiate (marché US ouvert)
    python bot.py --dry-run       # calcule les signaux, n'envoie AUCUN ordre
    python bot.py --check-window  # mode cron : attend 15h50 NY puis exécute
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

from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, OrderStatus, TimeInForce
from alpaca.trading.requests import MarketOrderRequest

from config import EQUITY_TICKERS, CASH_TICKER, CASH_BUFFER_PCT
from strategy import evaluate_signal

NY = ZoneInfo("America/New_York")
EXEC_HOUR, EXEC_MINUTE = 15, 50  # exécution visée : 15h50 heure de New York
FINAL_STATUSES = {OrderStatus.FILLED, OrderStatus.CANCELED, OrderStatus.REJECTED, OrderStatus.EXPIRED}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler("trading_bot.log"), logging.StreamHandler()],
)
log = logging.getLogger("USBot")


def send_discord(message: str):
    webhook = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        return
    try:
        requests.post(webhook, json={"content": message}, timeout=10)
    except Exception as e:  # une alerte ratée ne doit jamais bloquer le robot
        log.warning(f"Impossible d'envoyer l'alerte Discord : {e}")


def wait_for_fill(trading_client: TradingClient, order_id, timeout: int = 30):
    """Attend l'exécution de l'ordre avant de passer à la suite."""
    start = time.time()
    order = trading_client.get_order_by_id(order_id)
    while order.status not in FINAL_STATUSES and time.time() - start < timeout:
        time.sleep(1.5)
        order = trading_client.get_order_by_id(order_id)
    if order.status != OrderStatus.FILLED:
        log.warning(f"Ordre {order.symbol} non exécuté (statut : {order.status})")
    return order


def fetch_close_series_with_live(data_client: StockHistoricalDataClient, tickers: list[str]) -> dict[str, pd.Series]:
    """Clôtures ajustées des ~360 derniers jours + dernier prix en direct comme clôture du jour."""
    now_utc = datetime.now(timezone.utc)
    bars = data_client.get_stock_bars(
        StockBarsRequest(
            symbol_or_symbols=tickers,
            timeframe=TimeFrame.Day,
            start=now_utc - timedelta(days=360),
            end=now_utc.replace(hour=0, minute=0, second=0, microsecond=0),  # barres jusqu'à hier
            adjustment=Adjustment.ALL,
            feed=DataFeed.IEX,
        )
    ).df
    latest = data_client.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=tickers, feed=DataFeed.IEX))

    today_ts = pd.Timestamp(now_utc.date(), tz="UTC")
    result = {}
    for sym in tickers:
        closes = bars.loc[sym].sort_index()["close"].copy()
        closes.loc[today_ts] = float(latest[sym].price)
        result[sym] = closes
    return result


def wait_for_execution_window() -> bool:
    """Mode cron : n'exécute que pendant l'heure 15h NY, et patiente jusqu'à 15h50.

    Les crons GitHub Actions démarrent souvent avec 5 à 30 minutes de retard : on
    déclenche donc tôt (15h20) et c'est le script qui attend l'heure exacte.
    """
    ny_now = datetime.now(NY)
    if ny_now.hour != EXEC_HOUR:
        log.info(f"Hors fenêtre d'exécution (NY={ny_now:%H:%M}). Arrêt propre.")
        return False
    target = ny_now.replace(minute=EXEC_MINUTE, second=0, microsecond=0)
    wait_s = (target - ny_now).total_seconds()
    if wait_s > 0:
        log.info(f"Attente de {wait_s / 60:.0f} min jusqu'à {EXEC_HOUR}h{EXEC_MINUTE} NY...")
        time.sleep(wait_s)
    return True


def run_bot(check_time_window: bool = False, dry_run: bool = False):
    load_dotenv()
    api_key = os.environ["ALPACA_API_KEY"]
    secret_key = os.environ["ALPACA_SECRET_KEY"]
    paper = os.getenv("PAPER_TRADING", "true").lower() != "false"  # paper sauf mention explicite

    if check_time_window and not wait_for_execution_window():
        return

    ny_now = datetime.now(NY)
    mode_str = ("PAPER" if paper else "LIVE (ARGENT RÉEL)") + (" - DRY RUN" if dry_run else "")
    log.info(f"=== Démarrage du robot ({mode_str}) | NY: {ny_now:%Y-%m-%d %H:%M} ===")

    trading_client = TradingClient(api_key, secret_key, paper=paper)
    data_client = StockHistoricalDataClient(api_key, secret_key)

    # 1. Wall Street ouvert ? (gère week-ends, jours fériés et demi-séances)
    if not trading_client.get_clock().is_open:
        log.info("Le marché US est fermé. Aucune action.")
        return

    # 2. État du compte
    account = trading_client.get_account()
    positions = {p.symbol: p for p in trading_client.get_all_positions()}
    log.info(f"Capital total : ${float(account.equity):,.2f} | Positions : {list(positions.keys())}")

    # 3. Signaux
    price_series = fetch_close_series_with_live(data_client, EQUITY_TICKERS)
    buys, sells, summary_lines = [], [], []
    for sym in EQUITY_TICKERS:
        sig = evaluate_signal(price_series[sym], currently_holding=sym in positions)
        line = (f"{sym}: {sig['action']:<4} | Prix=${sig['price']:.2f} | RSI(2)={sig['rsi']:.1f} | "
                f"SMA5=${sig['sma_exit']:.2f} | SMA200=${sig['sma_trend']:.2f}")
        log.info(line)
        summary_lines.append(line)
        if sig["action"] == "SELL":
            sells.append(sym)
        elif sig["action"] == "BUY":
            buys.append(sym)

    if dry_run:
        log.info(f"DRY RUN — ordres qui seraient envoyés : achats={buys or 'aucun'}, ventes={sells or 'aucune'}")
        return

    # 4. Ventes d'abord (libère le cash)
    for sym in sells:
        log.info(f"VENTE totale {sym}...")
        wait_for_fill(trading_client, trading_client.close_position(sym).id)

    # 5. Achats
    if buys:
        account = trading_client.get_account()
        equity, cash = float(account.equity), float(account.cash)
        slot_usd = equity * (1.0 - CASH_BUFFER_PCT) / len(EQUITY_TICKERS)
        total_needed = slot_usd * len(buys)

        # Cash insuffisant : on vend ce qu'il faut de BIL
        if cash < total_needed and CASH_TICKER in positions:
            bil_value = float(positions[CASH_TICKER].market_value)
            to_sell = min(total_needed - cash + 25.0, bil_value)
            if to_sell >= bil_value * 0.98:
                log.info(f"Vente totale de {CASH_TICKER} (${bil_value:,.2f})...")
                bil_order = trading_client.close_position(CASH_TICKER)
            else:
                log.info(f"Vente partielle de {CASH_TICKER} (${to_sell:,.2f})...")
                bil_order = trading_client.submit_order(MarketOrderRequest(
                    symbol=CASH_TICKER, notional=round(to_sell, 2),
                    side=OrderSide.SELL, time_in_force=TimeInForce.DAY))
            wait_for_fill(trading_client, bil_order.id)

        for sym in buys:
            cash = float(trading_client.get_account().cash)
            amount = round(min(slot_usd, cash * 0.99), 2)
            if amount < 10.0:
                log.warning(f"Cash insuffisant (${amount}) pour acheter {sym}.")
                continue
            log.info(f"ACHAT {sym} pour ${amount:,.2f}...")
            order = trading_client.submit_order(MarketOrderRequest(
                symbol=sym, notional=amount, side=OrderSide.BUY, time_in_force=TimeInForce.DAY))
            wait_for_fill(trading_client, order.id)

    # 6. Parking du cash excédentaire dans BIL
    account = trading_client.get_account()
    excess = round(float(account.cash) - float(account.equity) * CASH_BUFFER_PCT, 2)
    if excess >= 50.0:
        log.info(f"Parking de ${excess:,.2f} dans {CASH_TICKER}...")
        order = trading_client.submit_order(MarketOrderRequest(
            symbol=CASH_TICKER, notional=excess, side=OrderSide.BUY, time_in_force=TimeInForce.DAY))
        wait_for_fill(trading_client, order.id)

    # 7. Rapport
    account = trading_client.get_account()
    report = (
        f"**Rapport Bot US ({mode_str}) - {ny_now:%Y-%m-%d}**\n"
        f"Capital : **${float(account.equity):,.2f}** | Cash : ${float(account.cash):,.2f}\n"
        f"Achats : `{buys or 'Aucun'}` | Ventes : `{sells or 'Aucune'}`\n"
        "```\n" + "\n".join(summary_lines) + "\n```"
    )
    log.info("Exécution terminée.")
    send_discord(report)


if __name__ == "__main__":
    try:
        run_bot(check_time_window="--check-window" in sys.argv, dry_run="--dry-run" in sys.argv)
    except Exception as exc:
        log.exception("Erreur critique dans le robot !")
        send_discord(f"🚨 **ERREUR BOT TRADING** : `{exc}`")
        sys.exit(1)
