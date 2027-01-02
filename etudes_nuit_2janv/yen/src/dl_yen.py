import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
import dl, os; dl.D="/tmp/nuit/agents/yen/hist/"
from dl import hd
def plan():
    for p in ("AUDUSD","EURUSD"):
        for y in list(range(2001,2012))+[2024,2025]: yield p,y,None
        for m in range(1,12): yield p,2026,m
    for p in ("NZDUSD",):
        for y in range(2006,2026): yield p,y,None
        for m in range(1,12): yield p,2026,m
ech=0
for p,y,m in plan():
    ok=hd(p,y,m); ech=0 if ok else ech+1
    if ech>=4: print("quatre refus de suite, arret",flush=True); break
