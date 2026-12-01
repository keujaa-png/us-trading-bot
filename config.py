# --- UNIVERS & ALLOCATION ---
EQUITY_TICKERS = ["SPY", "QQQ", "IWM", "DIA"]
CASH_TICKER = "BIL"       # ETF T-Bills US 1-3 mois pour rémunérer le cash dormant
CASH_BUFFER_PCT = 0.02    # 2% gardés en cash pur pour absorber les écarts à l'exécution

# --- PARAMÈTRES DE LA STRATÉGIE ---
SMA_TREND_PERIOD = 200      # Filtre de tendance haussière de fond
SMA_EXIT_PERIOD = 5         # Sortie sur rebond court terme
RSI_PERIOD = 2              # RSI ultra-court terme
RSI_ENTRY_THRESHOLD = 10.0  # Seuil de survente pour entrer

# --- PARAMÈTRES DU BACKTEST ---
BACKTEST_START = "2008-01-01"  # Inclut 2008, Covid 2020, bear market 2022
SPLIT_OOS_DATE = "2019-01-01"  # Séparation In-Sample / Out-of-Sample
FEE_RATE = 0.0005              # 0,05% par transaction (slippage + spread)
