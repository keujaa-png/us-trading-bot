import sys; sys.path.insert(0,"/tmp/nuit/agents/seance/src")
import dl; dl.D="/tmp/nuit/agents/monnaies/hist/"
from dl import hd
DEB=dict(USDMXN=2010,USDCAD=2001,EURNOK=2010,EURPLN=2010,EURSEK=2010,USDCHF=2001,USDZAR=2010,EURCZK=2010,EURHUF=2010,USDTRY=2010,GBPUSD=2001)
def plan():
    for p,d in DEB.items():
        ys=list(range(d,2012))+[2024,2025] if p=="GBPUSD" else range(d,2026)
        for y in ys: yield p,y,None
        for m in range(1,13): yield p,2026,m
ech=0
for p,y,m in plan():
    if (p,y,m)[1:]==(2026,12): continue
    ok=hd(p,y,m); ech=0 if ok else ech+1
    if ech>=6: print("six refus de suite, arret",flush=True); break
print("FINI",flush=True)
