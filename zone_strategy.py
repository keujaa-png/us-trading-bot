"""Stratégie « zone de bruit » (Zarattini, Aziz, Barbon, 2024) sur QQQ : calculs purs, sans réseau.

Chaque séance va de la minute 0 (9h30-9h31 à New York) à la minute 389 (15h59-16h00).
- Zone : amplitude moyenne |prix / ouverture - 1| à la même minute, sur les 14 séances complètes précédentes.
- Borne haute = max(ouverture, clôture de la veille) x (1 + zone) ; borne basse = min(...) x (1 - zone).
- Contrôle à 10h00, 10h30, ... 15h30 seulement.
- Achat si le prix dépasse la borne haute et le VWAP ; vente à découvert si l'inverse.
- Sortie si le prix repasse le VWAP (prix moyen de la séance), et toujours avant 16h00.
  Jusqu'au 30 déc. 2026, la sortie se faisait aussi dès le retour dans la zone : plus d'ordres et un peu moins de gain (voir README).
"""
import numpy as np
import pandas as pd

MINUTES = 390
MEMOIRE = 14
CONTROLES = list(range(30, 390, 30))      # minutes depuis 9h30 : 10h00 ... 15h30


def seance(barres: pd.DataFrame) -> dict | None:
    """barres : open/high/low/close/volume indexées par minute (0-389). Renvoie None si la séance est incomplète."""
    b = barres[(barres.index >= 0) & (barres.index < MINUTES)].sort_index()
    if b["close"].notna().sum() < 380:
        return None
    c = b["close"].reindex(range(MINUTES)).ffill().bfill().to_numpy(float)
    o = float(b["open"].iloc[0])
    return {"ouverture": o, "cloture": float(c[-1]), "ecart": np.abs(c / o - 1)}


def vwap(barres: pd.DataFrame) -> float:
    v = barres["volume"].fillna(0).to_numpy(float)
    p = ((barres["high"] + barres["low"] + barres["close"]) / 3).to_numpy(float)
    return float((p * v).sum() / v.sum()) if v.sum() > 0 else float(p[-1])


def bornes(passees: list, ouverture: float, cloture_veille: float, minute: int) -> tuple[float, float]:
    """Bornes au contrôle `minute` : utilise la minute qui vient de se terminer (minute - 1)."""
    if len(passees) < MEMOIRE:
        raise ValueError(f"Historique insuffisant : {len(passees)} séances complètes sur {MEMOIRE}.")
    z = float(np.mean([s["ecart"][minute - 1] for s in passees[-MEMOIRE:]]))
    return max(ouverture, cloture_veille) * (1 + z), min(ouverture, cloture_veille) * (1 - z)


def decider(position: int, prix: float, haut: float, bas: float, vw: float) -> int:
    """position et résultat : +1 acheteur, -1 vendeur, 0 à plat."""
    seuil_haut, seuil_bas = max(haut, vw), min(bas, vw)
    if position > 0 and prix < vw or position < 0 and prix > vw:
        position = 0
    if position == 0:
        if prix > seuil_haut:
            return 1
        if prix < seuil_bas:
            return -1
    return position
