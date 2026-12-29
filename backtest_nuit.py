"""Contre-vérification : acheter à la clôture quand elle est dans les 20 % du bas de la journée, vendre à l'ouverture suivante.
Données Yahoo depuis 1999 : années (avant 2016) et marchés que la première étude n'a pas utilisés. N'envoie aucun ordre."""
import numpy as np
import pandas as pd
import yfinance as yf

T = ["QQQ", "SPY", "IWM", "DIA", "EFA", "EEM", "XLK", "XLF", "XLE", "GLD", "TLT", "^IRX"]
d = yf.download(T, start="1999-03-10", auto_adjust=True, progress=False)
taux = (d["Close"]["^IRX"].ffill() / 100).fillna(0.03)


def calcul(t, seuil=0.2, frais=1e-4, haut=False):
    x = pd.DataFrame({k: d[k][t] for k in ("Open", "High", "Low", "Close")}).dropna(); x = x[x.High > x.Low]
    ibs = (x.Close - x.Low) / (x.High - x.Low); s = (ibs > 1 - seuil) if haut else (ibs < seuil)
    j = pd.Series(x.index, x.index).diff().dt.days; r = x.Open / x.Close.shift(1) - 1 - (taux.reindex(x.index).ffill() + .025) / 360 * j - 2 * frais
    return r.where(s.shift(1).fillna(False).astype(bool)).iloc[1:]


def l(r):
    a = r.dropna(); q = r.fillna(0); e = (1 + q).cumprod()
    return f"{len(a):4d} nuits, moy {a.mean() * 1e4:+5.1f} pb, t {a.mean() / a.std() * len(a) ** .5:+.1f}, {e.iloc[-1] ** (252 / len(q)) - 1:+5.1%}/an, perte {(e / e.cummax().clip(lower=1) - 1).min():.0%}" if len(a) > 20 else "-"


for t in T[:-1]:
    r = calcul(t); print(f"{t:4s} avant 2016 : {l(r[r.index < '2016'])} || depuis 2016 : {l(r[r.index >= '2016'])}")
print("-- QQQ, autres réglages, avant 2016 || depuis 2016")
for n, k in (("seuil 10 %", dict(seuil=.1)), ("seuil 30 %", dict(seuil=.3)), ("frais x2", dict(frais=2e-4)), ("frais x3", dict(frais=3e-4)), ("inverse : clôture près du plus haut", dict(haut=True))):
    r = calcul("QQQ", **k); print(f"{n:36s} {l(r[r.index < '2016'])} || {l(r[r.index >= '2016'])}")
r = calcul("QQQ").fillna(0); print("QQQ par an : " + ", ".join(f"{y} {v:+.1%}" for y, v in ((1 + r).groupby(r.index.year).prod() - 1).items()))
