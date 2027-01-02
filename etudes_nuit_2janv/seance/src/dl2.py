import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
from dl import hd
for y in list(range(2001,2013))+[2024,2025]: hd("USDJPY",y)
for m in range(1,13): hd("USDJPY",2026,m)
