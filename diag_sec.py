"""Un seul essai par adresse : que répond la SEC à notre identification déclarée ? Aucun contournement."""
import time

import backtest_dirigeants as b

for u in ("https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/2024q1_form345.zip", "https://data.sec.gov/submissions/CIK0000320193.json"):
    r = b.SEC.get(u, timeout=60); print(u, r.status_code, len(r.content), dict(r.headers), r.text[:900] if not r.ok else "ok", flush=True); time.sleep(2)
