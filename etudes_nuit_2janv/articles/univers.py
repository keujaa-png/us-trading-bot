"""Univers et téléchargements (cache commun)."""
import sys; sys.path.insert(0, "/tmp/nuit/kit")
SECT = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
MOM13 = "SPY IWM EFA EEM IYR QQQ LQD IEF TIP GLD USO DBC FXE".split()
BONDS = "SHY IEI IEF TLT TIP LQD BWX IGOV".split()
TSY = "SHV SHY IEI IEF TLH TLT".split()
CMD = "GLD SLV PPLT PALL USO BNO UNG UGA DBA CORN WEAT SOYB CANE DBB CPER DBC".split()
PAYS = "SPY EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ".split()
FX = "FXA FXB FXC FXE FXF FXY".split()
AUTRES = "VWO VEA VNQ BIL IWD IWF QUAL MTUM UUP DX-Y.NYB ^GSPC GOVT".split()
# ETF sectoriels étroits et thématiques, cités sans regarder leur parcours
THEMES = """PBW TAN FAN ICLN QCLN PBD GRID ACES CNRG LIT BATT URA URNM NLR HYDR HDRO SMOG PHO CGW FIW PIO EVX MOO VEGI WOOD CUT SLX XME REMX COPX SIL SILJ
GDX GDXJ PICK SGDM GOEX KOL SKYY HACK CIBR BUG IHAK ROBO BOTZ ARTY ARKQ ARKK ARKW ARKG ARKF ARKX PRNT IZRL FINX IPAY BLOK BLCN LEGR KOIN SOCL FDN PNQI CLOU WCLD
ESPO HERO NERD GAMR SNSR FIVG AIQ THNQ ROBT QTUM METV UFO ROKT ITA PPA XAR JETS AWAY BETZ BJK PEJ MJ YOLO MSOS POTX THCX CNBS TOKE PSIL VICE HAIL DRIV IDRV KARS
MOON BUZZ MEME IPO FPX XBI PBE FBT BBH SBIO BBC BBP CNCR GNOM IDNA EDOC XHE XHS IHI IHF IHE XPH PJP AGNG GERM XRT IBUY ONLN CHIQ KWEB CQQQ EMQQ PAWZ KRMA MILN EATZ
SRVR INDS HOMZ VPN PAVE IFRA IGF GII CARZ XTN XES XOP IEO IEZ PXE PXJ OIH FCG AMZA CRAK KBE KRE KIE IAI IAK IAT KCE ITB XHB XSD PSI SMH XSW XNTK PSJ XTL CHAT WTAI
BKCH BITQ DAPP WGMI SATO KROP BOAT CTEC RAYS WNDY NUKZ SHLD HELX BIZD TOLZ RTH PBJ PBS PEZ PKB PSCH FXG RING SEA SIMS FTXL FTXO FTXR NFRA CHIX CHII FTXG FTXN FTXH IETC IEDI IFRA
GNOM OGIG XITK KOMP HIPS IBBQ BIBL SUBZ NFTZ FOMO DTEC LRNZ TMFC IGPT DIVS LOUP GXTG BFTR CHNA PSCT UTES SLIM OBOR DUSL KEMX RNRG""".split()
THEMES = [t for t in dict.fromkeys(THEMES) if t not in "BIZD AMZA DUSL KEMX TMFC DIVS HIPS BIBL".split()]   # crédit, levier, larges : hors sujet
if __name__ == "__main__":
    from juge import *
    import time
    L = list(dict.fromkeys(SECT + MOM13 + BONDS + TSY + CMD + PAYS + FX + AUTRES))
    for i in range(0, len(L), 40): brut(L[i:i + 40]); time.sleep(2)
    for i in range(0, len(THEMES), 40): brut(THEMES[i:i + 40]); time.sleep(3)
    d = brut(L + THEMES)["Close"]
    deb = d.apply(lambda s: s.first_valid_index()); fin = d.apply(lambda s: s.last_valid_index())
    pd.DataFrame({"debut": deb, "fin": fin, "n": d.notna().sum()}).to_csv("data/couverture.csv")
    print(pd.DataFrame({"debut": deb, "fin": fin}).loc[L].to_string())
    print(len(THEMES), d[[t for t in THEMES if t in d]].shape)
    print("thèmes finis avant déc. 2026 :", [(t, str(fin[t].date())) for t in THEMES if t in fin and fin[t] < pd.Timestamp("2026-12-20")])
