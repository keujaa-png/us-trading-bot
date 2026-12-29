"""Régime de la Bourse américaine vu par les robots, pour l'app. Aucun ordre."""
import numpy as np


def bourse(c, vix) -> dict:
    """c : clôtures quotidiennes ajustées (SPY, QQQ), la dernière étant le prix du moment. vix : (VIX, VIX3M) ou None."""
    t = {}
    for s in ("SPY", "QQQ"):
        d = (c[s] > c[s].rolling(200).mean()).iloc[200:]
        chg = np.flatnonzero(d.to_numpy() != d.iloc[-1])
        t[s] = {"hausse": bool(d.iloc[-1]), "depuis": int(len(d) - 1 - chg[-1]) if len(chg) else len(d), "ecart": round(float(c[s].iloc[-1] / c[s].iloc[-200:].mean() - 1), 4),
                "prix": round(float(c[s].iloc[-1]), 2), "seuil": round(float(c[s].iloc[-200:].mean()), 2)}
    n = t["SPY"]["hausse"] + t["QQQ"]["hausse"]
    return {"fond": ("baisse", "mitigé", "hausse")[n], "panique": bool(vix and vix[0] > vix[1]), **t}
