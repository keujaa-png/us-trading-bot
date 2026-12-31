"""Marges demandées par Alpaca pour les ETF envisagés. Aucun ordre."""
import bot_zone as bz
tc, _ = bz.clients()
for s in ("UPRO", "SPXL", "TQQQ", "SQQQ", "SSO", "QLD", "BIL", "IEF", "GLD", "XLK", "VIXY"):
    x = tc.get_asset(s).model_dump(); print("MARGE", s, {k: v for k, v in x.items() if "margin" in k}, x.get("tradable"))
