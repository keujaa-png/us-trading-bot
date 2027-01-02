#!/usr/bin/env bash
# État du serveur, en lecture seule : aucun ordre, aucune clé affichée.
cd "$(dirname "$0")"
docker compose ps --format '{{.Service}} : {{.Status}}'
echo "--- journal des robots"; docker compose logs --no-log-prefix --tail 12 robots | cut -c1-170
echo "--- compte"
docker compose exec -T robots python - <<'P' 2>&1 | cut -c1-170
from ib_async import IB, Future
ib = IB(); ib.connect("passerelle", 4004, clientId=79, readonly=True)
for x in ib.accountValues():
    if x.tag in ("CashBalance", "TotalCashBalance", "TotalCashValue", "AvailableFunds", "SMA", "DayTradesRemaining", "ExchangeRate", "AccountType", "NetLiquidation"):
        print(x.tag, x.currency or "-", x.value)
ib.reqMarketDataType(3)
for n, b, d, t in (("XT", "SNFE", "AUD", ""), ("CGB", "CDE", "CAD", ""), ("TSE60", "CDE", "CAD", "SXM"), ("MNQ", "CME", "USD", "")):
    k = ib.reqContractDetails(Future(n, "202703", b, currency=d, tradingClass=t))[0]
    print(n, "|", k.longName, "| multiplicateur", k.contract.multiplier, "| pas", k.minTick, "| clôture", ib.reqTickers(k.contract)[0].close)
ib.disconnect()
P
echo FINI
