import sys; sys.path.insert(0,"/tmp/nuit/kit")
from juge import *
L="FXE FXY FXA FXC FXF FXB UUP EURUSD=X JPY=X AUDUSD=X CAD=X GBPUSD=X CHF=X NOK=X SEK=X EURNOK=X NOKSEK=X ^STOXX50E ^N225 ^FTSE ^SSMI ^GSPTSE ^AXJO ^GSPC SPY EFA EEM IEF TLT EWJ EWA FEZ IWM IJR VB IWB USO USL UNG UNL GSG DBC BNO USCI ANGL HYG JNK MUB PCEF PKW GLD SLV CORN WEAT SOYB CPER CANE UGA DBA DBB SMH GDX XBI XLF QQQ RSP NVG NEA NAD NZF MUI MYI VKQ NXP IQI MQY VMO BLE STW.AX IAF.AX ISF.L IGLT.L EXX6.DE EXS1.DE EXW1.DE EXHA.DE 1306.T 2510.T 2561.T VGB.AX CSGE.SW CSBGC0.SW CSSMI.SW".split()
d=brut(L)["Close"]
for t in d: 
    s=d[t].dropna(); print(f"{t:10s} {s.index[0].date()} {s.index[-1].date()} n={len(s)} manq/an={(1-len(s)/max(1,len(pd.bdate_range(s.index[0],s.index[-1]))))*100:.1f}% max|r|={s.pct_change().abs().max():.3f}")
