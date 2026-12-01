"""Stratégie « base » sans marge : 50 % Dual Momentum sectoriel (1,0x) + 50 % tendance à levier SSO/QLD.

Fonctions pures (aucun accès courtier) : à partir des clôtures journalières ajustées, elles renvoient
les poids cibles en fraction du capital total. Utilisées par bot_base.py.
"""
import pandas as pd

OFFENSIVE = ["XLK", "XLF", "XLV", "XLE", "XLI", "XLP", "XLU", "XLY", "XLB", "GLD"]
BOND = "IEF"
CASH_SIGNAL = "SHY"   # référence « cash » pour les signaux (comme dans le backtest)
CASH_HOLD = "BIL"     # ce qu'on détient réellement comme cash rémunéré
TREND_POCKETS = [("SPY", "SSO"), ("QQQ", "QLD")]  # (indice 1x pour le signal, ETF 2x détenu)
SIGNAL_TICKERS = OFFENSIVE + [BOND, CASH_SIGNAL, "SPY", "QQQ"]
HOLDABLE = OFFENSIVE + [BOND, CASH_HOLD, "SSO", "QLD"]

TOP_N = 3
LOOKBACKS = [63, 126, 252]
SMA_TREND = 200
DM_SHARE = 0.5        # part du capital allouée au Dual Momentum
TREND_SHARE = 0.5     # part du capital allouée à la tendance à levier
DM_LEVERAGE = 1.0     # levier sur les slots offensifs du Dual Momentum (1.0 = sans marge, 1.5 = marge)
MIN_HISTORY = max(LOOKBACKS) + 1


def last_period_ends(index: pd.DatetimeIndex, today_is_week_end: bool, today_is_month_end: bool):
    """Dernières dates d'évaluation : fin de semaine (tendance) et fin de mois (Dual Momentum)."""
    s = pd.Series(index, index=index)
    iso = index.isocalendar()
    week_last = s.groupby([iso.year.values, iso.week.values]).tail(1).index
    month_last = s.groupby(index.to_period("M")).tail(1).index
    today = index[-1]
    week_asof = today if today_is_week_end else week_last[week_last < today][-1]
    month_asof = today if today_is_month_end else month_last[month_last < today][-1]
    prev_week = week_last[week_last < week_asof][-1]
    return week_asof, month_asof, prev_week


def dm_weights(closes: pd.DataFrame, asof, leverage: float = DM_LEVERAGE) -> dict:
    """Dual Momentum sectoriel : Top 3 par score 3/6/12 mois, repli IEF ou cash slot par slot."""
    c = closes.loc[:asof]
    if len(c) < MIN_HISTORY:
        raise ValueError(f"Historique insuffisant : {len(c)} jours < {MIN_HISTORY}")
    score = sum(c.iloc[-1] / c.iloc[-1 - lb] - 1 for lb in LOOKBACKS) / len(LOOKBACKS)
    cash_sc = score[CASH_SIGNAL]
    w = {}
    for asset in score[OFFENSIVE].nlargest(TOP_N).index:
        if score[asset] > cash_sc:
            w[asset] = w.get(asset, 0.0) + DM_SHARE * leverage / TOP_N
        else:
            d = BOND if score[BOND] > cash_sc else CASH_HOLD
            w[d] = w.get(d, 0.0) + DM_SHARE / TOP_N
    return w


def trend_weights(closes: pd.DataFrame, asof) -> dict:
    """Tendance à levier : ETF 2x si l'indice 1x est au-dessus de sa SMA200, sinon IEF ou cash."""
    c = closes.loc[:asof]
    ief_better = (c[BOND].iloc[-1] / c[BOND].iloc[-127] - 1) > (c[CASH_SIGNAL].iloc[-1] / c[CASH_SIGNAL].iloc[-127] - 1)
    w = {}
    for base, lev in TREND_POCKETS:
        up = c[base].iloc[-1] > c[base].iloc[-SMA_TREND:].mean()
        t = lev if up else (BOND if ief_better else CASH_HOLD)
        w[t] = w.get(t, 0.0) + TREND_SHARE / len(TREND_POCKETS)
    return w


def merge(*parts) -> dict:
    out = {}
    for p in parts:
        for k, v in p.items():
            out[k] = out.get(k, 0.0) + v
    return {k: round(v, 6) for k, v in out.items() if v > 0}


def net_cash_against_margin(targets: dict) -> dict:
    """Si l'exposition totale dépasse 100 %, on réduit d'abord le cash (BIL) plutôt que d'emprunter pour en détenir."""
    excess = sum(targets.values()) - 1.0
    if excess > 0 and CASH_HOLD in targets:
        t = dict(targets)
        t[CASH_HOLD] = round(t[CASH_HOLD] - min(t[CASH_HOLD], excess), 6)
        return {k: v for k, v in t.items() if v > 0}
    return targets


def decide(closes: pd.DataFrame, today_is_week_end: bool, today_is_month_end: bool, leverage: float = DM_LEVERAGE, force: bool = False) -> dict:
    """Renvoie les poids cibles et s'il faut rééquilibrer aujourd'hui.

    Rééquilibrage complet : en fin de mois, ou en fin de semaine si une poche de tendance a changé d'état,
    ou si force=True (premier lancement).
    """
    week_asof, month_asof, prev_week = last_period_ends(closes.index, today_is_week_end, today_is_month_end)
    dm = dm_weights(closes, month_asof, leverage)
    trend = trend_weights(closes, week_asof)
    trend_before = trend_weights(closes, prev_week)
    today = closes.index[-1]
    trend_changed = today_is_week_end and week_asof == today and trend != trend_before
    if force:
        reason = "rééquilibrage forcé (premier lancement)"
    elif today_is_month_end:
        reason = "fin de mois"
    elif trend_changed:
        reason = "changement d'état de la tendance"
    else:
        reason = None
    return {
        "targets": net_cash_against_margin(merge(dm, trend)), "dm": dm, "trend": trend, "rebalance": reason is not None, "reason": reason,
        "dm_asof": month_asof, "trend_asof": week_asof,
    }


def plan_orders(targets: dict, positions: dict, equity: float, min_trade_pct: float = 0.02) -> list:
    """positions : {symbole: valeur de marché en $}. Renvoie [(symbole, montant $ signé)], ventes d'abord."""
    orders = []
    for sym in sorted(set(targets) | set(positions)):
        diff = targets.get(sym, 0.0) * equity - positions.get(sym, 0.0)
        closing = sym not in targets and positions.get(sym, 0.0) > 0
        if closing or abs(diff) >= max(min_trade_pct * equity, 10.0):
            orders.append((sym, round(diff, 2)))
    return sorted(orders, key=lambda o: o[1])
