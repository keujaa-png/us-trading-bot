import sys; sys.path.insert(0, "/tmp/nuit/kit"); from juge import *
import warnings; warnings.filterwarnings("ignore")
A = "/tmp/nuit/agents/cot"
ACT, OBL = "SPY QQQ IWM".split(), "SHY IEI IEF TLT".split()
DEV = "FXE FXY FXB FXF FXC FXA".split()
MP = "GLD SLV PPLT PALL CPER USO UNG UGA CORN WEAT SOYB CANE".split()
TOUT = ACT + OBL + DEV + MP
M = dict(SPY="SP", QQQ="NQ", IWM="RTY", DIA="DJ", SHY="T2", IEI="T5", IEF="T10", TLT="T30", FXE="EUR", FXY="JPY", FXB="GBP", FXF="CHF", FXC="CAD", FXA="AUD",
         GLD="GC", SLV="SI", PPLT="PL", PALL="PA", CPER="HG", USO="CL", UNG="NG", UGA="RB", CORN="C", WEAT="W", SOYB="S", CANE="SB")
FR = {**{t: (1e-4, 0.) for t in ACT + OBL + ["DIA"]}, **{t: (2e-4, .005) for t in DEV}, **{t: (3e-4, .01) for t in MP + ["DBC"]}}
POIDS = {"13874A": 1, "138741": 5, "209742": 1, "209741": 5, "124603": 1, "124601": 2}
RETARDS = {**{d: "2013-11-08" for d in ("2013-10-01", "2013-10-08", "2013-10-15", "2013-10-22")},
  "2018-12-24": "2019-02-01", "2018-12-31": "2019-02-05", "2019-01-08": "2019-02-08", "2019-01-15": "2019-02-12", "2019-01-22": "2019-02-15", "2019-01-29": "2019-02-20",
  "2019-02-05": "2019-02-22", "2019-02-12": "2019-02-26", "2019-02-19": "2019-03-01", "2019-02-26": "2019-03-05", "2019-03-05": "2019-03-08",
  "2023-01-31": "2023-02-24", "2023-02-07": "2023-03-03", "2023-02-14": "2023-03-08", "2023-02-21": "2023-03-10", "2023-02-28": "2023-03-14", "2023-03-07": "2023-03-16", "2023-03-14": "2023-03-21",
  "2025-09-30": "2025-11-19", "2025-10-07": "2025-11-21", "2025-10-14": "2025-11-25", "2025-10-21": "2025-12-02", "2025-10-28": "2025-12-05", "2025-11-04": "2025-12-09", "2025-11-10": "2025-12-10",
  "2025-11-18": "2025-12-12", "2025-11-25": "2025-12-15", "2025-12-02": "2025-12-17", "2025-12-09": "2025-12-19", "2025-12-16": "2025-12-23", "2025-12-23": "2025-12-31"}


def charger(jeu):
    """dict champ -> tableau (date du relevé x marché), un relevé par semaine, contrats convertis."""
    d = pd.read_pickle(f"{A}/raw/{jeu}.pkl").copy()
    d = d[~d.cftc_contract_market_code.str.endswith("+")]
    d["t"] = pd.to_datetime(d.report_date_as_yyyy_mm_dd)
    num = [c for c in d if ("positions" in c or "open_interest" in c or "postions" in c or "conc" in c or "traders_tot" in c)]
    d[num] = d[num].apply(pd.to_numeric, errors="coerce")
    p = d.cftc_contract_market_code.map(POIDS).fillna(1.).astype(float)
    r = d.m.eq("RTY")
    p[r] = d.contract_units[r].str.extract(r"\$\s*(\d+)")[0].astype(float).fillna(100) / 50
    pos = [c for c in num if "conc" not in c and "traders" not in c]
    d[pos] = d[pos].mul(p, axis=0)
    d = d[d.t >= "1992-10-01"]
    o = {}
    for c in num:
        x = d.pivot_table(index="t", columns="m", values=c, aggfunc="sum" if "conc" not in c else "first")
        s = x.index.to_period("W-FRI")
        x = x[~s.duplicated()]                       # premier relevé de la semaine
        o[c] = x.ffill(limit=2)
    return o


anc, fin, det = charger("ancien"), charger("fin"), charger("detail")
net = lambda o, l, s: (o[l] - o[s]) / o["open_interest_all"].replace(0, np.nan)
OI = anc["open_interest_all"]
NCl, NCs, CMl, CMs = (anc[c] for c in ("noncomm_positions_long_all", "noncomm_positions_short_all", "comm_positions_long_all", "comm_positions_short_all"))
NC, CM = (NCl - NCs) / OI, (CMl - CMs) / OI
NR = net(anc, "nonrept_positions_long_all", "nonrept_positions_short_all")
DL = net(fin, "dealer_positions_long_all", "dealer_positions_short_all")
AM = net(fin, "asset_mgr_positions_long", "asset_mgr_positions_short")
LF = net(fin, "lev_money_positions_long", "lev_money_positions_short")
MM = net(det, "m_money_positions_long_all", "m_money_positions_short_all")
CONC = anc["conc_net_le_4_tdr_short_all"] - anc["conc_net_le_4_tdr_long_all"]
M52 = lambda x: x.rolling(52, min_periods=40).mean()
RETARD_SUP = int(os.environ.get("RS", 0))                                       # contrôle (a) : séances de retard en plus


def rang(x, n=156, mini=None):
    mini = mini or int(n * 2 / 3)
    return 100 * (x.rolling(n, min_periods=mini).rank() - 1) / (x.rolling(n, min_periods=mini).count() - 1)


def connus(idx):
    """Séance à la clôture de laquelle on a le droit d'utiliser chaque relevé (première séance APRÈS la publication)."""
    pub = pd.DatetimeIndex([pd.Timestamp(RETARDS.get(str(t.date()), t + pd.Timedelta(days=3))) for t in idx])
    k = I.searchsorted(pub, side="right") + RETARD_SUP
    return k


def jour(x, limite=None):
    """Tableau par relevé -> tableau par séance, à la date où il est utilisable."""
    k = connus(x.index)
    ok = (k < len(I)) & (x.index >= I[0] - pd.Timedelta(days=10))
    y = x[ok].copy()
    y.index = I[k[ok]]
    y = y[~y.index.duplicated(keep="last")].sort_index()
    return y.reindex(I).ffill(limit=limite)


def nouveaux(x):
    k = connus(x.index); k = k[k < len(I)]
    return pd.Series(np.isin(np.arange(len(I)), k), I)


P = prix(TOUT + ["DIA", "DBC"])
X = P.pct_change(fill_method=None).sub(CASH, axis=0)
etf = lambda x, L: x.reindex(columns=[M[t] for t in L]).set_axis(L, axis=1)     # colonnes marché -> ETF


def chacun(S, L, f):
    return panier([poche(X[t], S[t].fillna(0), f, cout=FR[t][0], pret=FR[t][1]) for t in L])


def classe(score, L, k, f, quand):
    """k meilleurs contre k pires, poids ramenés à 10 % d'agitation, revus aux dates `quand`."""
    Y = X[L]; v = Y.rolling(63, min_periods=40).std() * 252 ** .5
    s = score[L].where(Y.notna() & v.notna())
    a, n = s.rank(axis=1, method="first"), s.notna().sum(axis=1)
    w = (a.gt(n - k, axis=0).astype(float) - a.le(k).astype(float)).where(n >= 2 * k + (2 if k > 1 else 1), 0) / k
    w = (w * (.10 / v).clip(upper=4).fillna(0)).where(quand, np.nan).ffill().fillna(0)
    c, p = pd.Series({t: FR[t][0] for t in L}), pd.Series({t: FR[t][1] for t in L})
    g = (w.shift(1) * Y.fillna(0)).sum(axis=1) - (w.diff().abs() * c).sum(axis=1) * f - (w.shift(1).abs() * p).sum(axis=1) / 252 * f
    return panier([g.where(g.ne(0).cumsum() > 0)])


def seuils(p, haut, bas, sens=1):
    return sens * ((p > haut).astype(float) - (p < bas).astype(float))
