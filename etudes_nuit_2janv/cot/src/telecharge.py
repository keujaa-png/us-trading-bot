"""Positions CFTC (contrats seuls) par l'API publique, par code de contrat. Aucune clé, aucune donnée personnelle."""
import json, subprocess, os, time
import pandas as pd
ICI = "/tmp/nuit/agents/cot"
CODES = dict(
 SP=["13874A","138741","13874+"], NQ=["209742","209741","20974+"], RTY=["239742","23977A","239777"], DJ=["124603","124601","12460+"], VX=["1170E1"],
 T2=["042601"], T5=["044601"], T10=["043602"], T30=["020601"], UB=["020604"], TN=["043607"], FF=["045601"], ED=["132741"], SR3=["134741"],
 DX=["098662"], EUR=["099741"], JPY=["097741"], GBP=["096742"], CHF=["092741"], CAD=["090741"], AUD=["232741"], MXN=["095741"], NZD=["112741"],
 GC=["088691"], SI=["084691"], HG=["085692"], PL=["076651"], PA=["075651"], CL=["067651"], NG=["023651"], HO=["022651"], RB=["111659"],
 C=["002602"], W=["001602"], KW=["001612"], S=["005602"], SM=["026603"], BO=["007601"], LC=["057642"], FC=["061641"], LH=["054642"],
 KC=["083731"], SB=["080732"], CT=["033661"], CC=["073732"])
JEUX = dict(ancien="6dca-aqww", fin="gpe5-46if", detail="72hh-3qpy")
def api(jeu, code):
    u = f"https://publicreporting.cftc.gov/resource/{JEUX[jeu]}.json"
    for k in range(4):
        t = subprocess.run(["curl","-sL","-m","60","-G",u,"--data-urlencode",f"$where=cftc_contract_market_code='{code}'","--data-urlencode","$limit=5000","--data-urlencode","$order=report_date_as_yyyy_mm_dd"],capture_output=True,text=True).stdout
        try:
            j = json.loads(t); assert isinstance(j, list); return pd.DataFrame(j)
        except Exception: time.sleep(5*(k+1))
    raise SystemExit(f"échec {jeu} {code}")
GARDE = ("open_interest_all","positions_long","positions_short","postions","conc_net_le_4","contract_units","market_and","traders_tot_all")
FIN = set("SP NQ RTY DJ VX T2 T5 T10 T30 UB TN FF ED SR3 DX EUR JPY GBP CHF CAD AUD MXN NZD".split())
for jeu in JEUX:
    f = f"{ICI}/raw/{jeu}.pkl"
    if os.path.exists(f): continue
    L = []
    for m, cs in CODES.items():
        if jeu=="fin" and m not in FIN or jeu=="detail" and m in FIN: continue
        for c in cs:
            d = api(jeu, c)
            if not len(d): print(jeu, m, c, "vide"); continue
            d = d[[x for x in d if x.startswith(("report_date_as","cftc_contract_market_code")) or (any(g in x for g in GARDE) and not x.endswith(("_old","_other","_1","_2")) and not x.startswith("pct"))]].copy()
            d.insert(0,"m",m); L.append(d)
            dt = pd.to_datetime(d.report_date_as_yyyy_mm_dd); print(jeu, m, c, len(d), dt.min().date(), dt.max().date(), d.market_and_exchange_names.iloc[0][:40], "|", d.market_and_exchange_names.iloc[-1][:40], "|", sorted(set(d.contract_units.dropna()))[:3], flush=True)
    pd.concat(L).to_pickle(f)
