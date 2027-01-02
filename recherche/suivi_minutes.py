"""Suivi des idées qui se jouent à la minute, à relancer au moins une fois par mois (Yahoo ne garde que 60 jours de barres de 5 minutes).

    pip install pandas numpy yfinance jpholiday holidays --break-system-packages
    python suivi_minutes.py          # complète suivi_trades.csv puis affiche le bilan depuis la découverte

Gains en points de base par opération, sur le vrai contrat, frais déduits. Règles gelées le 2 janv. 2027 : ne pas y toucher.
  yen      : les 5, 10, 15, 20, 25 et dernier jour du mois (avancés au jour ouvré japonais), sauf le lundi : vendre 6J à 0h00 Tokyo, racheter de 9h50 à 9h55.
  nisa     : 1er et 2e jours ouvrés japonais du mois qui ne sont pas déjà des jours « yen », sauf le lundi : même chose. Indice depuis 2024 seulement.
  tokyo    : 1re séance japonaise après au moins un jour de semaine fermé au Japon et ouvert à New York : sens du Nikkei (NIY) de la clôture d'avant à 9h30, suivi de 9h30 à la clôture.
  vendredi : 3e vendredi : acheter NQ le jeudi à 16h00, vendre et se retourner vendredi à 9h30, racheter à 16h00 (New York).
  mexique  : le 17 (ou jour ouvré suivant) acheter 6M de 9h à 12h Mexico ; le lendemain ouvré le vendre de 9h à 12h.
"""
import datetime as dt
import os

import holidays
import jpholiday
import numpy as np
import pandas as pd
import yfinance as yf

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, "suivi_trades.csv")
DECOUVERTE = dt.date(2027, 1, 2)
FRAIS = {"yen": 1.4, "nisa": 1.4, "tokyo": 3.0, "vendredi": 1.2, "mexique": 3.0}
ATTENDU = {"yen": "5,2 brut depuis 2023, soit 3,8 net", "nisa": "8,6 brut depuis 2024", "tokyo": "15,5 brut 2011-26", "vendredi": "15 brut depuis 2023", "mexique": "13 brut depuis 2023"}
TK, NY, MX = "Asia/Tokyo", "America/New_York", "America/Mexico_City"


def barres(titre, fuseau):
    d = yf.download(titre, period="60d", interval="5m", progress=False, auto_adjust=False, multi_level_index=False)
    d.index = d.index.tz_convert(fuseau)
    return d[["Open", "High", "Low", "Close"]].dropna()


def prix(d, jour, h, m, tol=20):
    """Dernier prix connu à h:m pile (clôture de la barre de 5 minutes qui se termine alors)."""
    t = pd.Timestamp(jour).tz_localize(d.index.tz) + pd.Timedelta(hours=h, minutes=m)
    x = d[(d.index < t) & (d.index >= t - pd.Timedelta(minutes=tol))]
    return float(x.Close.iloc[-1]) if len(x) else np.nan


def ouvert_jp(d):
    return d.weekday() < 5 and not jpholiday.is_holiday(d) and not (d.month == 12 and d.day == 31) and not (d.month == 1 and d.day <= 3)


def suivant(d, ouvert, pas=1):
    d += dt.timedelta(pas)
    while not ouvert(d):
        d += dt.timedelta(pas)
    return d


def jours_yen(jours):
    s = set()
    for a, m in {(d.year, d.month) for d in jours}:
        fin = (pd.Timestamp(a, m, 1) + pd.offsets.MonthEnd(0)).day
        for k in (5, 10, 15, 20, 25, fin):
            d = dt.date(a, m, k)
            s.add(d if ouvert_jp(d) else suivant(d, ouvert_jp, -1))
    return s


def calculer():
    yen, nik, nq, mxn = barres("6J=F", TK), barres("NIY=F", TK), barres("NQ=F", NY), barres("6M=F", MX)
    us, mx, lignes = holidays.NYSE(), holidays.Mexico(), []
    ouvert_us = lambda d: d.weekday() < 5 and d not in us
    ouvert_mx = lambda d: d.weekday() < 5 and d not in mx
    jours = [x.date() for x in pd.date_range(yen.index[0].date() + dt.timedelta(2), yen.index[-1].date())]
    G = jours_yen(jours)
    for d in jours:
        if ouvert_jp(d):
            premier = d.month != suivant(d, ouvert_jp, -1).month
            deuxieme = not premier and suivant(d, ouvert_jp, -1).month != suivant(suivant(d, ouvert_jp, -1), ouvert_jp, -1).month
            if d.weekday() and (d in G or premier or deuxieme):
                b = yen[(yen.index >= pd.Timestamp(f"{d} 09:50", tz=TK)) & (yen.index < pd.Timestamp(f"{d} 09:55", tz=TK))]
                if len(b):
                    lignes.append(("yen" if d in G else "nisa", d, 1e4 * (1 - float(b[["Open", "High", "Low", "Close"]].mean(axis=1).iloc[0]) / prix(yen, d, 0, 0))))
            veille = suivant(d, ouvert_jp, -1)
            if any(ouvert_us(veille + dt.timedelta(i)) for i in range(1, (d - veille).days)):
                a, o, c = prix(nik, veille, 15, 30), prix(nik, d, 9, 30), prix(nik, d, 15, 30)
                lignes.append(("tokyo", d, 1e4 * np.sign(o / a - 1) * (c / o - 1)))
        if d.weekday() == 4 and 15 <= d.day <= 21 and ouvert_us(d):
            a, o, c = prix(nq, suivant(d, ouvert_us, -1), 16, 0), prix(nq, d, 9, 30), prix(nq, d, 16, 0)
            lignes.append(("vendredi", d, 1e4 * ((o / a - 1) - (c / o - 1))))
        if d.day == 17:
            j = d if ouvert_mx(d) else suivant(d, ouvert_mx)
            for k, sens in ((j, 1), (suivant(j, ouvert_mx), -1)):
                lignes.append(("mexique", k, 1e4 * sens * (prix(mxn, k, 12, 0) / prix(mxn, k, 9, 0) - 1)))
    t = pd.DataFrame(lignes, columns=["idee", "jour", "brut"]).dropna()
    t["jour"], t["brut"] = t.jour.astype(str), t.brut.round(1)
    t["net"] = (t.brut - t.idee.map(FRAIS)).round(1)
    return t[t.jour < str(dt.date.today())]


if __name__ == "__main__":
    t = calculer()
    if os.path.exists(FICHIER):
        vieux = pd.read_csv(FICHIER, dtype={"jour": str})
        t = pd.concat([vieux, t]).drop_duplicates(["idee", "jour"])        # une opération déjà notée n'est jamais réécrite
    t = t.sort_values(["idee", "jour"])
    t.to_csv(FICHIER, index=False)
    for lab, q in (("avant la découverte (ne prouve rien)", t[t.jour <= str(DECOUVERTE)]), ("DEPUIS LA DÉCOUVERTE", t[t.jour > str(DECOUVERTE)])):
        print(lab)
        for n, x in q.groupby("idee"):
            print(f"  {n:9s} {len(x):3d} opérations, {x.net.mean():+6.1f} pb net chacune (t {x.net.mean() / x.net.std() * len(x) ** .5 if len(x) > 2 else float('nan'):+.1f}), attendu {ATTENDU[n]}")
