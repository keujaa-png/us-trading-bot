import yfinance as yf,pandas as pd
T=['EXX6.DE','IS04.DE','DBXG.DE','IBCL.DE','EUN3.DE','GLTL.L','IGLT.L','VGOV.L','XLB.TO','ZFL.TO','XGB.TO','VGLT','EDV','ZROZ','GOVT','SPTL','2510.T','1482.T','IGOV','BWX','BNDX','GOVL.MI','X25E.DE','IAG.AX','GOVT.AX','IGB.AX']
d=yf.download(T,start='2003-01-01',auto_adjust=True,progress=False)['Close']; d.to_pickle('/tmp/fut/euro.pkl'); print(d.apply(lambda s:(str(s.first_valid_index())[:10],s.count())).T.to_string())
