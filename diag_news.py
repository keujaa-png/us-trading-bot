"""Sonde : les titres Benzinga d'Alpaca donnent-ils les dates de résultats depuis 2016 ? Combien de pages par jour ? Aucun ordre."""
import re
import time

import backtest_orb as bo

U = "https://data.alpaca.markets/v1beta1/news"; M = re.compile(r"\bEPS\b", re.I); t0 = time.time(); n = 0
for j in ("2016-02-04", "2017-08-03", "2019-05-02", "2020-07-30", "2022-10-27", "2024-02-08", "2025-11-06", "2026-07-30"):
    for a, b in (("10:00", "14:00"), ("20:00", "23:30")):
        tok, L = None, []
        while True:
            p = dict(start=f"{j}T{a}:00Z", end=f"{j}T{b}:00Z", limit=50, include_content="false", sort="asc"); p.update(page_token=tok) if tok else None; x = bo.get(U, **p); n += 1; L += x["news"]; tok = x.get("next_page_token")
            if not tok: break
        e = [y for y in L if M.search(y["headline"]) and len(y["symbols"]) == 1]; print(j, a, len(L), "titres,", len(e), "EPS,", len({y["symbols"][0] for y in e}), "actions", n, "requetes", f"{time.time() - t0:.0f} s"); [print("   ", y["created_at"], y["symbols"], y["headline"][:150]) for y in e[:4]]
