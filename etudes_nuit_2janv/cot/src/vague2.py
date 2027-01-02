from vague1 import *
W = {}
PM = (det["prod_merc_positions_long"] - det["prod_merc_positions_short"]) / (det["prod_merc_positions_long"] + det["prod_merc_positions_short"]).replace(0, np.nan)
W["W1 Vrais producteurs, fort contre faible"] = (lambda s: lambda f: classe(s, MP, 3, f, FM))(jour(-etf(M52(PM), MP)))
SPR = anc[[c for c in anc if "spread" in c][0]] / OI
W["W2 Pression des écarts de calendrier (Gong)"] = (lambda s: lambda f: classe(s, MP, 3, f, FM))(jour(-etf(M52(SPR), MP)))
def evt4(x): return x.where(x.ne(0)).ffill(limit=3).fillna(0)
vix = brut(["^VIX"])["Close"]["^VIX"]; Od = det["open_interest_all"]
v = vix.reindex(vix.index.union(Od.index)).ffill(limit=3).reindex(Od.index).diff()
mmq = etf((det["m_money_positions_long_all"] - det["m_money_positions_short_all"]).diff() / Od.shift(1), MP)
vh = haut(v.to_frame("v"), .2).v
w3 = evt4(bas(mmq, .2).mul(vh, axis=0).astype(float))
W["W3 Ventes des fonds quand le VIX bondit"] = (lambda s: lambda f: chacun(s, MP, f))(jour(w3, 9))
d4 = etf(LF.diff(4), OBL[1:])
w4 = evt4(((d4 >= d4.rolling(156, min_periods=104).quantile(.9)) & d4.notna()).astype(float))
W["W4 Débouclage du basis trade sur le Trésor"] = (lambda s: lambda f: chacun(s, OBL[1:], f))(jour(w4, 9))
w5 = np.sign(jour(etf(CRO, DEV).mean(axis=1).to_frame("x")).x).fillna(0)
W["W5 Intérêt ouvert des devises (Hong-Yogo)"] = lambda f: chacun(pd.DataFrame({t: w5 for t in DEV}), DEV, f)
NRf = net(fin, "nonrept_positions_long_all", "nonrept_positions_short_all")
W["W6 Gérants contre petits porteurs, devises"] = (lambda s: lambda f: classe(s, DEV, 2, f, FM))(jour(etf(AM.diff(4) - NRf.diff(4), DEV)))
mv = np.sign(P[TOUT].pct_change(65, fill_method=None)).fillna(0); dn = np.sign(jour(etf(NC.diff(13), TOUT)))
W["W7 Mouvement de prix contre la foule"] = (lambda s: lambda f: chacun(s, TOUT, f))(mv.where(mv * dn < 0, 0))
nt = anc["traders_tot_all"] if "traders_tot_all" in anc else None
W["W8 Afflux de participants à contre-pied"] = (lambda s: lambda f: classe(s, TOUT, 5, f, FM))(jour(-etf((lambda l: l - l.shift(52))(np.log(nt.replace(0, np.nan)).rolling(4, min_periods=3).mean()), TOUT)))
zd = (DL - M52(DL)) / DL.rolling(52, min_periods=40).std()
W["W9 Demande de levier entre indices, 1 contre 1"] = (lambda s: lambda f: classe(s, I4, 1, f, FM))(jour(etf(zd, I4)))
w10 = jour(seuils(rang(NC[["JPY"]]), 90, 10)).JPY.fillna(0)
W["W10 Portage en yen trop chargé, sur SPY"] = lambda f: poche(X.SPY, w10, f)
if __name__ == "__main__":
    import os; os.chdir(A)
    assert len(W) == 10
    for n, g in W.items():
        juger("COT " + n, g)
