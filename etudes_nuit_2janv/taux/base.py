"""Données et petits outils de la famille taux. Lit les fichiers de data/ (téléchargés le 2 janv. 2027)."""
import json, sys
sys.path.insert(0, "/tmp/nuit/kit")
from juge import *
D = "/tmp/nuit/agents/taux/data/"

P = prix(["SHY", "IEI", "IEF", "TLH", "TLT", "TIP", "MBB", "LQD", "SPY", "^MOVE", "^VIX", "RB=F"])
X = P.pct_change(fill_method=None)
ex = lambda t: X[t] - CASH

def lit(s):
    y = pd.to_numeric(pd.read_csv(f"{D}f_{s}.csv", index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()
    return y[~y.index.duplicated()]
sur = lambda y, k=0: y.reindex(y.index.union(I)).ffill().reindex(I).shift(k)        # aligne sur les séances, décalage de publication k
z = lambda s, n, m=None: (s - s.rolling(n, min_periods=m or n // 2).mean()) / s.rolling(n, min_periods=m or n // 2).std()
b1 = lambda s: s.clip(-1, 1)

def beta(a, b, n=63):
    a, b = ex(a), ex(b)
    return (a.rolling(n, min_periods=40).cov(b) / b.rolling(n, min_periods=40).var()).shift(1)
def couvert(a, b, n=63):
    return ex(a) - beta(a, b, n) * ex(b)
vol = lambda y, n=63: y.rolling(n, min_periods=40).std() * 252 ** .5
def duel(a, b):
    """a contre b à agitation égale, exprimé pour 5 % d'agitation par patte ; poids de la veille"""
    va, vb = vol(ex(a)).shift(1), vol(ex(b)).shift(1)
    return ex(a) * .05 / va - ex(b) * .05 / vb, .05 / va + .05 / vb

def adj():
    d = pd.read_csv(D + "auctions.csv", na_values="null", low_memory=False)
    d = d[d.security_type.isin(["Note", "Bond"]) & (d.inflation_index_security != "Yes") & (d.floating_rate != "Yes")].copy()
    for c in ("auction_date", "announcemt_date", "issue_date"):
        d[c] = pd.to_datetime(d[c])
    d["ech"] = d.original_security_term.str.extract(r"^(\d+)-Year")[0].astype(float).replace({29: 30})
    d = d[d.offering_amt > 1e9]                                                      # retire les mini-adjudications d essai (25 M$)
    return d.sort_values("auction_date").reset_index(drop=True)
def jour(dates, k=0):
    """position dans I de la première séance >= date"""
    return np.searchsorted(I.to_numpy(), pd.DatetimeIndex(dates).to_numpy()) + k

def dealers():
    p = pd.read_csv(D + "pdall.csv"); p.columns = ["d", "k", "v"]
    p["v"] = pd.to_numeric(p.v, errors="coerce"); p["d"] = pd.to_datetime(p.d)
    w = p[p.k.str.contains("PDPUSGCS|PDPOSGSC|PDPCS|PDPOSCSBND|PDPMBS|PDPOSMBS")].pivot_table(index="d", columns="k", values="v")
    g = lambda *c: w[[x for x in c if x in w]].sum(axis=1, min_count=1)
    return pd.DataFrame({"m3": g("PDPUSGCS3LNOP", "PDPOSGSC-L2", "PDPOSGSC-G2L3"), "a3_6": g("PDPUSGCS36NOP", "PDPOSGSC-G3L6"),
                         "a6_11": g("PDPUSGCS611NOP", "PDPOSGSC-G6L7", "PDPOSGSC-G7L11"),
                         "a11": g("PDPUSGCSM11NOP", "PDPOSGSC-G11", "PDPOSGSC-G11L21", "PDPOSGSC-G21")})["2001-07":]

def tga():
    d = pd.concat([pd.DataFrame(json.load(open(D + f"tga{i}.json"))["data"]) for i in (1, 2)])
    d["j"] = pd.to_datetime(d.record_date)
    for c in ("close_today_bal", "open_today_bal"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    a = d[d.account_type.isin(["Federal Reserve Account", "Treasury General Account (TGA)"])].set_index("j").close_today_bal
    b = d[d.account_type == "Treasury General Account (TGA) Closing Balance"].set_index("j").open_today_bal
    f = pd.concat([a, b]).sort_index(); f = f[~f.index.duplicated()]
    autres = d[~d.account_type.str.contains("TGA") & ~d.account_type.isin(["Federal Reserve Account"])].groupby("j").close_today_bal.sum()
    return f, f.add(autres, fill_value=0)                                           # compte à la Fed ; tout l'argent du Trésor
def dette():
    r = [pd.DataFrame(json.load(open(D + f"debt{i}.json"))["data"]).assign(s=s) for i, s in ((1, 1), (2, -1), (3, 1), (4, -1))]
    d = pd.concat(r); d["v"] = pd.to_numeric(d.transaction_today_amt, errors="coerce") * d.s
    return d.groupby(pd.to_datetime(d.record_date)).v.sum()
def retenues():
    a = pd.DataFrame(json.load(open(D + "wh1.json"))["data"]); b = pd.DataFrame(json.load(open(D + "wh2.json"))["data"])
    a = pd.to_numeric(a.tax_deposit_today_amt, errors="coerce").groupby(pd.to_datetime(a.record_date)).sum()
    b = pd.to_numeric(b.transaction_today_amt, errors="coerce").groupby(pd.to_datetime(b.record_date)).sum()
    s = pd.concat([a, b]).sort_index(); return s[~s.index.duplicated()]
def repo():
    g = pd.read_excel(D + "gc.xlsx", header=None).iloc[1:]
    g = pd.Series(pd.to_numeric(g[1], errors="coerce").to_numpy(), pd.DatetimeIndex(g[0])).dropna()
    return pd.concat([g[:"2018-04-02"], lit("SOFR")["2018-04-03":]])
def gsw():
    g = pd.read_csv(D + "gsw.csv", skiprows=9, index_col=0, parse_dates=True, na_values="NA")
    return g[[f"SVENY{n:02d}" for n in range(1, 31)]].set_axis(range(1, 31), axis=1).dropna(how="all") / 100
