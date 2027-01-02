"""Construit les fichiers intermédiaires (aucun rendement de stratégie ici)."""
import sys; sys.path.insert(0, "/tmp/nuit/kit")
from juge import *
import json, glob
D = "/tmp/nuit/agents/options/data/"
def cboe(n):
    d = pd.read_csv(D + n + ".csv"); d.index = pd.to_datetime(d.iloc[:, 0]); return pd.to_numeric(d.iloc[:, -1], errors="coerce").dropna()
out = {n: cboe(n) for n in "VIX VVIX SKEW VIX9D VIX3M VIX6M COR1M COR3M VXTLT GVZ OVX RVX VXN VXD VXEEM VXEWZ VXFXI VXGDX VXSLV DSPX".split()}
# GVZ et OVX : FRED remonte à 2008 / 2007
def fredbrut(s):
    t = subprocess.run(["curl", "-s", "-m", "60", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}"], capture_output=True, text=True).stdout
    return pd.to_numeric(pd.read_csv(io.StringIO(t), index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()
for n, s in (("GVZ", "GVZCLS"), ("OVX", "OVXCLS")):
    out[n] = out[n].combine_first(fredbrut(s))
d = pd.read_csv("/tmp/nuit/dix.csv", index_col=0, parse_dates=True); out["DIX"], out["GEX"] = d.dix, d.gex
# put/call
def pc(f, skip, col):
    x = pd.read_csv(D + f, skiprows=skip, header=None, encoding="latin1"); x[0] = pd.to_datetime(x[0], errors="coerce"); x = x.dropna(subset=[0]).set_index(0)
    return pd.to_numeric(x[col], errors="coerce").dropna()
js = {}
for f in glob.glob(D + "pcd/*.json"):
    try:
        for r in json.load(open(f))["ratios"]:
            js.setdefault(r["name"], {})[pd.Timestamp(f[-15:-5])] = float(r["value"])
    except Exception: pass
js = {k: pd.Series(v).sort_index() for k, v in js.items()}
print({k: len(v) for k, v in js.items() if len(v) > 300})
for n, k, f in (("PCE", "EQUITY PUT/CALL RATIO", "pc_equitypc.csv"), ("PCI", "INDEX PUT/CALL RATIO", "pc_indexpc.csv"), ("PCT", "TOTAL PUT/CALL RATIO", "pc_totalpc.csv"), ("PCF", "EXCHANGE TRADED PRODUCTS PUT/CALL RATIO", "pc_etppc.csv")):
    a = pc(f, 3, 4); b = js[k]; b = b[(b > 0) & (b < 20)]
    out[n] = pd.concat([a[a.index < "2019-10-05"], b[b.index >= "2019-10-05"]]); print(n, a.index[0], a.index[-1], b.index[0], b.index[-1], "fin", a.tail(3).tolist(), b.head(3).tolist())
a = pc("pc_equitypcarchive.csv", 3, 4); print("archive vs", a["2011"].mean(), out["PCE"]["2011"].mean(), a["2012"].mean(), out["PCE"]["2012-01":"2012-05"].mean(), out["PCE"]["2012-07":"2012-12"].mean())
# journaux, GPR, EPU
n = pd.read_excel("/tmp/nuit/newssent.xlsx", sheet_name="Data"); out["NEWS"] = n.set_index("date").iloc[:, 0]
g = pd.read_excel("/tmp/nuit/gpr.xls"); out["GPR"] = g.set_index("date")["GPRD"]
out["EPU"] = fredbrut("USEPUINDXD")
S = {}
for k, s in out.items():
    s = s[~s.index.duplicated(keep="last")].sort_index()
    if k in ("NEWS", "GPR", "EPU"):                     # séries calendaires : moyenne glissante calendaire, puis séances
        w = {"NEWS": 30, "GPR": 7, "EPU": 30}[k]
        s = s.rolling(w, min_periods=w - 2).mean()
    S[k] = s.reindex(s.index.union(I)).ffill(limit=5).reindex(I)
S = pd.DataFrame(S); S.to_pickle(D + "S.pkl"); print(S["2011":].notna().mean().round(3).to_string()); print(S.tail(2).T.to_string())
# contrats VIX : réglement par échéance
T = {}; V = {}
for f in sorted(glob.glob(D + "vx/*.csv")):
    L = open(f, encoding="latin1").read().splitlines(); h = next(i for i, l in enumerate(L) if l.startswith("Trade Date"))
    d = pd.read_csv(io.StringIO("\n".join(l.rstrip(",") for l in L[h:])), index_col=False); d.index = pd.to_datetime(d["Trade Date"]); d = d[~d.index.duplicated(keep="last")]
    s = pd.to_numeric(d["Settle"], errors="coerce"); c = pd.to_numeric(d["Close"], errors="coerce")
    s = s.where(s > 0, c.where(c > 0)); s[s.index < "2007-03-26"] /= 10
    T[(f, d.index[-1])] = s; V[(f, d.index[-1])] = pd.to_numeric(d["Total Volume"], errors="coerce")
Q = pd.DataFrame({k: v for k, v in T.items()}); VV = pd.DataFrame(V)
# échéance = nom du fichier (nouveaux) ou dernier jour coté (anciens)
e = []
for f, l in Q.columns:
    b = os.path.basename(f); e.append(pd.Timestamp(b[4:14]) if b.startswith("new") else l)
Q.columns = VV.columns = e
# doublons 2013 (ancien + nouveau) : combiner
Q = Q.T.groupby(level=0).first().T; VV = VV.T.groupby(level=0).first().T
Q.to_pickle(D + "VX.pkl"); VV.to_pickle(D + "VXvol.pkl"); print(Q.shape, [str(c.date()) for c in Q.columns[:110]])
