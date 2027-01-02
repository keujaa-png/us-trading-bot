import pandas as pd
d=pd.read_pickle("/tmp/nuit/agents/cot/raw/ancien.pkl"); d=d[d.m=="RTY"]; d["t"]=pd.to_datetime(d.report_date_as_yyyy_mm_dd)
print(d.groupby(["cftc_contract_market_code","contract_units"]).t.agg(["min","max","count"]))
x=d[(d.t>"2017-06-01")&(d.t<"2017-11-01")]; print(x.pivot_table(index="t",columns="cftc_contract_market_code",values="open_interest_all",aggfunc="first"))
x=d[(d.t>"2016-11-01")&(d.t<"2017-04-01")&(d.cftc_contract_market_code=="23977A")]; print(x[["t","open_interest_all","contract_units"]].to_string())
x=d[(d.t>"2008-06-01")&(d.t<"2008-12-31")]; print(x.pivot_table(index="t",columns="cftc_contract_market_code",values="open_interest_all",aggfunc="first"))
