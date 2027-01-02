#!/usr/bin/env bash
# Comment IBKR appelle les contrats sur la Bourse de Toronto. Lecture seule : aucun ordre.
cd "$(dirname "$0")"
docker compose exec -T robots python - <<'P' 2>&1 | cut -c1-165
import logging
from ib_async import IB, Contract, Future
logging.getLogger("ib_async").setLevel(logging.CRITICAL)
ib = IB(); ib.connect("passerelle", 4004, clientId=78, readonly=True); ib.RequestTimeout = 15
vus = set()
def lire(quoi, **k):
    try:
        for d in ib.reqContractDetails(Contract(secType="FUT", **k))[:40]:
            c = d.contract
            if c.conId not in vus:
                vus.add(c.conId); print(quoi, "|", c.symbol, c.localSymbol, c.tradingClass, c.exchange, c.currency, "x" + str(c.multiplier), c.lastTradeDateOrContractMonth, "|", d.longName)
    except Exception as e:
        print(quoi, type(e).__name__, e)
for s in ("SXM", "SXF", "TSX60", "TSE60", "TX60", "XIU", "SPTSX60", "MSXF"):
    for b in ("CDE", ""):
        lire(f"{s} {b or '-'}", symbol=s, exchange=b, currency="CAD")
for l in ("SXMH7", "SXMH27", "SXFH7", "SXFH27"):
    lire(f"local {l}", localSymbol=l, exchange="CDE", currency="CAD")
for t in ("SXM", "SXF", "S&P/TSX 60", "TSX 60"):
    try:
        for m in ib.reqMatchingSymbols(t) or []:
            c = m.contract; print("recherche", t, "|", c.secType, c.symbol, c.primaryExchange, c.currency, c.description, m.derivativeSecTypes)
    except Exception as e:
        print(t, type(e).__name__, e)
    ib.sleep(1.2)
ib.disconnect()
P
echo FINI
