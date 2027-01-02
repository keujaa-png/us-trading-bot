import A_run as A, E_run as E, W2_run as W
from controles import ev
from lib import *
G_ = {A.NOMS[n]: A.gain_A(s, list(s))(1) for n, s in pickle.load(open(D + "A_sig.pkl", "rb")).items()}
for k in "B C W2".split(): G_.update(pickle.load(open(D + f"{k}_gains.pkl", "rb")))
G_["DMN"] = E.gain_E(pd.read_pickle(D + "E_pos.pkl"))(1)
pickle.dump(G_, open(D + "tous_gains.pkl", "wb"))
sp = X.SPY.reindex(I); T = []
for n, g in G_.items():
    g = g.reindex(I).fillna(0)["2011":]; z = Z["2011":]; y = g.groupby(g.index.year).sum() * 100; t = mesures(z + g); k = (z - CASH["2011":]).std() / (z + g - CASH["2011":]).std(); e = mesures(CASH["2011":] + (z + g - CASH["2011":]) * k)
    T.append(dict(nom=n[:48], S=sh(g), S_robot=t[1], gain_meme_vol=100 * (e[0] - REF[0][0]), perte_meme_vol=100 * e[2], beta=g.cov(sp["2011":]) / sp["2011":].var(), cor_robot=g.corr(z), an_pos=int((y > 0).sum()), sans5=100 * (g.sum() - g.nlargest(5).sum()) / 16, moy=100 * g.sum() / 16))
print("robot seul", REF[0]); print(pd.DataFrame(T).set_index("nom").round(2).to_string())
print("--- deuxième vague, un jour de retard de plus")
for n, i in W.idees(1).items(): ev("+1 j " + n, i)
print("--- DMN dates mélangées")
for k in (1, 2): ev(f"mélange {k} DMN", E.gain_E(E.dmn(E.CH, 5, (2008, 2026), graines=2, pas_j=5, tous=3, perm=k)))
