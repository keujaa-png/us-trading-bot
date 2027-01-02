"""Juge une idée de stratégie en l'ajoutant au robot IBKR de Jack (x1, avec le Canada). Autonome : robot.csv.gz contient les gains quotidiens simulés du robot, net de frais, 1999 - 28 déc. 2026.

    pip install pandas numpy yfinance --break-system-packages
    python juge.py            # vérifie que l'outil redonne un résultat connu (à lancer avant toute étude)

Dans une étude :
    from juge import *
    P = prix(["SPY", "TIP"]); x = P.pct_change(fill_method=None)
    juger("mon idée", lambda f: poche(x.TIP - CASH, signal, f))        # f = multiplicateur de frais (1 puis 2)
Le signal est connu à la clôture du jour t ; le gain commence à t+1. Écrire les règles AVANT de regarder un résultat, et ne plus y toucher.
"""
import io
import os
import subprocess

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
ROBOT = pd.read_csv(os.path.join(ICI, "robot.csv.gz"), index_col=0, parse_dates=True)
SIMULE = ROBOT.index[-1]                                                            # au-delà, le robot n'est plus simulé : seule l'idée est suivie


def _prolonger(d):
    """Ajoute les séances depuis la fin de la simulation, pour suivre une idée après sa découverte."""
    try:
        import yfinance as yf
        j = yf.download("SPY", start=str(SIMULE.date()), auto_adjust=True, progress=False).index
        j = pd.to_datetime(j).tz_localize(None)
    except Exception:
        j = pd.DatetimeIndex([])
    j = j[j > SIMULE]
    if not len(j):
        return d
    e = pd.DataFrame(0., index=j, columns=d.columns)
    e["cash"] = d.cash.iloc[-1]
    return pd.concat([d, e])


ROBOT = _prolonger(ROBOT)
I, Z, CASH = ROBOT.index, ROBOT.robot.fillna(0), ROBOT.cash.fillna(0)
PERIODES = (("2011", "2026"), ("2011", "2018"), ("2019", "2026"))
_mois = pd.Series(I.to_period("M"), I)
FIN = _mois.ne(_mois.shift(-1))                                                     # dernière séance du mois
_un = pd.Series(1, I)
RANG = _un.groupby(_mois.to_numpy()).cumsum()                                       # 1 = première séance du mois
RESTE = _un[::-1].groupby(_mois.to_numpy()[::-1]).cumsum()[::-1]                    # 1 = dernière séance du mois
DERNIERES = lambda n: (RESTE.shift(-1) <= n).astype(float)                          # signal : être investi pendant les n dernières séances
PREMIERES = lambda n: (RANG.shift(-1) <= n).astype(float)


def prix(titres, champ="Close", debut="1999-01-01"):
    """Yahoo, dividendes compris. Attention : les prix d'ouverture des indices et des vieux ETF y sont souvent faux."""
    import yfinance as yf
    d = yf.download(list(titres), start=debut, auto_adjust=True, progress=False)[champ]
    d.index = pd.to_datetime(d.index).tz_localize(None)
    d = d[d.index.dayofweek < 5]
    return d.reindex(d.index.union(I)).ffill(limit=3).reindex(I)


def fred(serie):
    """Série de la Fed de Saint-Louis. Un chiffre mensuel n'est connu qu'un mois plus tard : décaler soi-même."""
    t = subprocess.run(["curl", "-s", "-m", "60", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}"], capture_output=True, text=True).stdout
    y = pd.to_numeric(pd.read_csv(io.StringIO(t), index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna()
    return y.reindex(y.index.union(I)).ffill().reindex(I)


def mesures(r):
    """(gain par an, Sharpe au-dessus du cash, perte max)"""
    e = (1 + r).cumprod()
    x = r - CASH.reindex(r.index)
    return e.iloc[-1] ** (252 / len(r)) - 1, x.mean() / x.std() * 252 ** .5, (e / e.cummax().clip(lower=1) - 1).min()


def sharpe(g):
    return g.mean() / g.std() * 252 ** .5 if len(g) > 250 and g.std() > 0 else float("nan")


def mensuel(s):
    """Garde la valeur décidée à la dernière clôture du mois."""
    return s.where(FIN.to_numpy()).ffill().fillna(0)


def poche(y, signal, f=1, cible=.05, maxi=2., cout=1e-4, pret=.0, roulement=.0):
    """Gain d'une poche ramenée à `cible` d'agitation annuelle (63 séances, connues la veille), taille limitée à `maxi` fois le capital.
    y : gain quotidien EN PLUS DU CASH. cout : par unité échangée (1 pb ; ETF peu liquides 2 à 3 pb). pret : coût annuel d'emprunt de titres ou d'argent. roulement : futures, 0,0008."""
    v = y.rolling(63, min_periods=40).std() * 252 ** .5
    u = (pd.Series(signal, I).astype(float) * (cible / v.replace(0, np.nan)).clip(upper=maxi)).where(y.notna()).fillna(0).to_numpy()
    h, p = np.zeros(len(u)), 0.
    for t in range(len(u)):
        if np.sign(u[t]) != np.sign(p) or (p and abs(u[t] / p - 1) > .25):
            p = u[t]
        h[t] = p
    w = pd.Series(h, I)
    return (w.shift(1) * y.fillna(0) - w.diff().abs() * cout * f - w.shift(1).abs() * (pret + roulement) / 252 * f).fillna(0)


def panier(gains, cible=.05):
    """Moyenne de plusieurs poches, ramenée à `cible` d'agitation avec le passé seulement."""
    g = pd.concat(gains, axis=1).fillna(0).mean(axis=1)
    v = g.rolling(252, min_periods=120).std() * 252 ** .5
    return g * mensuel((cible / v.replace(0, np.nan)).clip(upper=4)).shift(1).fillna(0)


def croise(X, score, k, f=1, cout=1e-4, pret=.01):
    """Les k meilleurs scores contre les k moins bons, revu en fin de mois. X : gains quotidiens, une colonne par titre."""
    s = score.where(X.notna())
    a, n = s.rank(axis=1), s.notna().sum(axis=1)
    w = ((a.gt(n - k, axis=0)).astype(float) - (a.le(k)).astype(float)).where(n >= 2 * k + 2, 0) / k
    w = w.where(FIN, np.nan).ffill().fillna(0)
    g = (w.shift(1) * X.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * cout * f - w.shift(1).abs().sum(axis=1) / 2 * pret / 252 * f
    return panier([g.where(g.ne(0).cumsum() > 0)])


REF = [mesures(Z[a:b]) for a, b in PERIODES]


def juger(nom, idee, montrer=True):
    """RETENUE si : +1 pt/an au moins, gain sur 2011-18 ET 2019-26, perte max pas pire de plus de 0,5 pt, encore positive à frais doublés, Sharpe seul > 0,2 sur chaque moitié, 8 ans de données."""
    g, g2 = idee(1).reindex(I).fillna(0), idee(2).reindex(I).fillna(0)
    q = [mesures((Z + g)[a:b]) for a, b in PERIODES]
    d = [100 * (x[0] - r[0]) for x, r in zip(q, REF)]
    s = [sharpe(g[a:b][g[a:b].ne(0).cumsum() > 0]) for a, b in PERIODES[1:]]
    f2 = 100 * (mesures((Z + g2)["2011":])[0] - REF[0][0])
    avant = g[:"2010"]
    avant = sharpe(avant[avant.ne(0).cumsum() > 0])
    actif = (g["2011":].ne(0).cumsum() > 0).sum()
    ok = d[0] >= 1 and min(d[1:]) > 0 and 100 * (q[0][2] - REF[0][2]) >= -.5 and f2 > 0 and min(s) > .2 and actif > 2000
    proche = {c: round(g["2011":].corr(ROBOT[c]["2011":]), 2) for c in ROBOT if c not in ("robot", "cash") and abs(g["2011":].corr(ROBOT[c]["2011":])) > .3}
    if montrer:
        print(f"{nom:56s} robot {q[0][0]:+.1%} ({d[0]:+.1f} ; {d[1]:+.1f} {d[2]:+.1f}) perte {q[0][2]:.1%} | seule S [{s[0]:+.2f} {s[1]:+.2f}] avant 2011 {avant:+.2f} | frais x2 {f2:+.1f} | proche de {proche or 'rien'} {'<<< RETENUE' if ok else ''}", flush=True)
    return ok, d, s


def suivre(nom, idee, depuis):
    """Ce que l'idée a fait depuis le jour de sa découverte : la seule vraie preuve. Compter au moins un an avant de conclure."""
    g = idee(1).reindex(I).fillna(0)[pd.Timestamp(depuis):].iloc[1:]
    e = (1 + g).cumprod()
    print(f"{nom:56s} depuis le {pd.Timestamp(depuis):%d/%m/%Y} : {len(g)} séances, {100 * g.sum():+.1f} pts, Sharpe {sharpe(g):+.2f}, recul {100 * (e / e.cummax().clip(lower=1) - 1).min() if len(g) else 0:.1f} %", flush=True)


if __name__ == "__main__":
    print("robot :", " | ".join(f"{a}-{b[2:]} {r[0]:+.1%} perte {r[2]:.1%}" for (a, b), r in zip(PERIODES, REF)))
    x = prix(["TIP", "SPY"]).pct_change(fill_method=None)
    ok, d, _ = juger("TEST : obligations indexées, 5 dernières séances", lambda f: poche(x.TIP - CASH, DERNIERES(5), f))
    assert ok and abs(d[0] - 4.3) < .6, "L'outil ne redonne pas le résultat connu (+4,3 pts/an) : ne rien conclure avant d'avoir compris pourquoi."
    print("Outil en ordre.")
