import sys; sys.path.insert(0, "/tmp/nuit/agents/options")
import io as _io, contextlib
with contextlib.redirect_stdout(_io.StringIO()):
    from vague1 import *
w_ = (.05 / (yc.rolling(63, min_periods=40).std() * 252 ** .5)).clip(upper=2)["2011":]
print("taille VIX", w_.mean().round(3), "| jambe S&P", (w_ * (k.abs() / F)["2011":]).mean().round(2), "| bêta résiduel de yc", round(yc["2011":].cov(X.SPY["2011":]) / X.SPY["2011":].var(), 2))
t = pd.DataFrame(dict(VIX=S.VIX, F=F, n=n, prev=prev, s17=s17, dF=dF, k=k, yc=yc)).round(3)
print(t["2018-01-31":"2018-02-09"].to_string()); print(t["2024-07-31":"2024-08-07"].to_string())
b = y16 * s16.shift(1); print("16 brut par an, par unité (%):", (100 * b.groupby(b.index.year).sum()).round(0)["2006":].to_dict() if False else {y: round(100 * v) for y, v in b.groupby(b.index.year).sum().items() if y > 2005})
print("h moyen", h["2011":].mean().round(2), "contango", (s16["2011":] != 0).mean().round(2))
g = poche_vx(yc, s17.clip(lower=0), chg, F, 1, cout_pt=cpt); g.to_pickle(D + "g17_acheteur.pkl"); poche_vx(yc, s17, chg, F, 1, cout_pt=cpt).to_pickle(D + "g17.pkl")
# qualité des règlements : sauts aberrants
print("variations > 40 % du contrat :", dF[(dF / F.shift(1)).abs() > .4].round(2).to_dict())
