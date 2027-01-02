import sys; sys.path.insert(0, "/tmp/nuit/kit"); from juge import *
T="SPY QQQ IWM DIA SHY IEI IEF TLT UUP FXE FXY FXB FXF FXC FXA GLD SLV PPLT PALL CPER USO BNO UNG UGA CORN WEAT SOYB CANE DBA DBC DBB JO NIB BAL COW VIXY TIP".split()
d=brut(T)["Close"]
for t in T:
    if t in d: x=d[t].dropna(); print(t,x.index[0].date(),x.index[-1].date(),len(x))
print(I[0],I[-1],list(ROBOT.columns)); print([tuple(round(float(v),4) for v in r) for r in REF])
