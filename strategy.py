"""Logique unique de la stratégie, partagée par le backtest et le robot."""
import numpy as np
import pandas as pd

from config import SMA_TREND_PERIOD, SMA_EXIT_PERIOD, RSI_PERIOD, RSI_ENTRY_THRESHOLD


def compute_rsi(series: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    """RSI avec lissage de Wilder."""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(100.0)


def compute_indicators(close: pd.Series) -> pd.DataFrame:
    """Indicateurs nécessaires à partir d'une série de clôtures."""
    df = pd.DataFrame({"Close": close})
    df["SMA_TREND"] = df["Close"].rolling(SMA_TREND_PERIOD).mean()
    df["SMA_EXIT"] = df["Close"].rolling(SMA_EXIT_PERIOD).mean()
    df["RSI"] = compute_rsi(df["Close"], RSI_PERIOD)
    return df


def next_state(holding: bool, price: float, sma_trend: float, sma_exit: float, rsi: float) -> bool:
    """Règle de transition : renvoie True si on doit être en position après cette clôture."""
    if not holding:
        return price > sma_trend and rsi < RSI_ENTRY_THRESHOLD
    return not (price > sma_exit or price < sma_trend)


def evaluate_signal(close_series: pd.Series, currently_holding: bool) -> dict:
    """Signal du jour ('BUY', 'SELL', 'HOLD'), à évaluer juste avant la clôture US."""
    if len(close_series) < SMA_TREND_PERIOD:
        raise ValueError(f"Pas assez de données ({len(close_series)} < {SMA_TREND_PERIOD})")

    ind = compute_indicators(close_series).iloc[-1]
    price = float(ind["Close"])
    sma_trend = float(ind["SMA_TREND"])
    sma_exit = float(ind["SMA_EXIT"])
    rsi = float(ind["RSI"])

    after = next_state(currently_holding, price, sma_trend, sma_exit, rsi)
    if after and not currently_holding:
        action = "BUY"
    elif currently_holding and not after:
        action = "SELL"
    else:
        action = "HOLD"

    return {"action": action, "price": price, "sma_trend": sma_trend, "sma_exit": sma_exit, "rsi": rsi}
