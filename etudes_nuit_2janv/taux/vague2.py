"""Vague 2 : règles W1 à W9 de REGLES.md. Un essai chacune."""
from vague1 import *
P2 = prix(["STIP", "IEI", "SPHB", "SPY", "KBE", "XLU", "XHB"])
for t in P2: X[t] = P2[t].pct_change(fill_method=None)
J = {}
d = pd.read_csv(D + "auctions.csv", na_values="null", low_memory=False)
for c in ("auction_date", "issue_date", "maturity_date"): d[c] = pd.to_datetime(d[c])
t = d[(d.inflation_index_security == "Yes") & (d.offering_amt > 1e9)].sort_values("auction_date").reset_index(drop=True).copy()
t["ech"] = t.original_security_term.str.extract(r"^(\d+)-Year")[0].astype(float).replace({20: 30})
for c in ("bid_to_cover_ratio", "high_yield", "avg_med_yield"): t[c] = pd.to_numeric(t[c], errors="coerce")
t = t[t.bid_to_cover_ratio.notna()].copy(); t["disp"] = t.high_yield - t.avg_med_yield
t["score"] = pd.concat([zech(t, "bid_to_cover_ratio"), -zech(t, "disp")], axis=1).mean(axis=1)
J["W1 retour après adjudication de TIPS"] = OB(b1(-parjour(t.auction_date, t.score, 5)))

ipc = lit("CPIAUCNS"); ipc = ipc.reindex(pd.date_range(ipc.index[0], ipc.index[-1], freq="MS"))
acc = (ipc / ipc.shift(1) - 1); acc.index = acc.index.to_period("M") + 2              # crédité en mois M = IPC(M-2)/IPC(M-3)
pmn = pd.Series(I.to_period("M") + 1, I)                                            # mois suivant
s = np.sign(pmn.map(acc.to_dict()).astype(float) - sur(lit("T5YIE"), 1) / 1200)
s2 = s.where(FIN.to_numpy()).ffill().fillna(0)
ys = couvert("STIP", "IEI")
J["W2 portage connu des TIPS"] = EC(ys, s2)
g = lit("GASREGW"); J["W3 essence et TIPS courts"] = EC(ys, np.sign(sur(g.diff(4), 1)).fillna(0))
yb, _ = duel("SHY", "TLT"); J["W4 pari contre la duration"] = lambda f: poche(yb, yb.notna().astype(float), f, cout=4e-4, roulement=.004)

d["m"] = pd.to_numeric(d.total_accepted, errors="coerce").fillna(0)
k = jour(d.issue_date); ok = k < len(I); ne = np.zeros(len(I)); np.add.at(ne, k[ok], d.m[ok])
k = jour(d.maturity_date); ok = (k < len(I)) & (d.maturity_date >= I[0]); np.add.at(ne, k[ok], -d.m[ok])
ne = S(ne); zn = (ne - ne.rolling(252).mean()) / ne.rolling(252).std()
J["W5 règlements du Trésor et actions"] = AC(pd.Series(np.where(zn > 1, -1., np.where(zn < -1, 1., 0.)), I).shift(-1).fillna(0))   # montant du lendemain, connu à l'avance
h6 = pd.Series(np.where(d20 > 0, "KBE", "XLU"), I); b6 = pd.Series(np.where(d20 > 0, "XLU", "KBE"), I)
W6 = choix(h6, b6, ["KBE", "XLU"]); J["W6 taux et secteurs"] = lambda f: jambes(W6.where(W6.notna().all(axis=1)), f)
r5 = ex("IEF").rolling(5).sum() / (ex("IEF").rolling(63, min_periods=40).std() * 5 ** .5)
J["W7 retour à 5 séances sur IEF"] = OB(b1(-r5).fillna(0))
J["W8 taux hypothécaire et constructeurs"] = EC(couvert("XHB", "SPY"), -np.sign(sur(pm.diff(4), 1)).fillna(0))
J["W9 liquidité et valeurs spéculatives"] = EC(couvert("SPHB", "SPY"), np.sign(sur(nl.diff(13), 2)).fillna(0))

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        for n, g in J.items(): juger(n, g)
    else:
        print((ne[abs(zn) > 1] / 1e9).describe(), (zn["2011":] > 1).mean(), (zn["2011":] < -1).mean()); print(ne["2024-02-01":"2024-02-29"] / 1e9); print(pd.concat([s2, pmn.map(acc.to_dict())], axis=1)[FIN].tail(16))
        for n, g in J.items():
            r = g(1); q = r[r.ne(0)].index; print(f"{n:42s} début {q[0].date()} actifs {(r['2011':] != 0).mean():.0%} agitation {r['2011':].std() * 252 ** .5:.1%}")
