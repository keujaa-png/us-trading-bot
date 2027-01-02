import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from dl import hd
for y in (2024,2025): hd("SPXUSD",y)
for m in range(1,12): hd("SPXUSD",2026,m)
for y in range(2010,2026): hd("WTIUSD",y)
for m in range(1,12): hd("WTIUSD",2026,m)
