"""Tests hors ligne de Dual Momentum + tendance : filtres du levier, réserve d'or et d'obligations, déclenchement. `python test_base.py`"""
import numpy as np
import pandas as pd

import base_strategy as bs

JOURS = pd.bdate_range(end="2026-12-31", periods=330)      # jeudi 31 déc. 2026 : dernière séance de la semaine et du mois


def marche(credit=1, emergents=1, bourse=1, tournant=None):
    """Clôtures en pente régulière ; chaque signal monte (1) ou baisse (-1), `tournant` = nombre de séances depuis que HYG est passé sous sa moyenne."""
    t = np.arange(len(JOURS)); pente = lambda s: 100 * np.exp(s * 0.001 * t)
    c = {k: pente(0.4 + 0.1 * i) for i, k in enumerate(bs.OFFENSIVE)}
    c |= {bs.BOND: pente(0.05), bs.CASH_SIGNAL: pente(0.1), "SPY": pente(bourse), "QQQ": pente(bourse), bs.CREDIT: pente(credit), bs.EMERGENTS: pente(emergents)}
    if tournant:
        c[bs.CREDIT][-tournant:] *= 0.5
    return pd.DataFrame(c, index=JOURS)


def cibles(**k): return bs.decide(marche(**k), True, True)["targets"]


if __name__ == "__main__":
    # part de SSO et de QLD (chacun) selon les filtres : 20 % du compte au complet, 10 % avec un filtre en baisse, 0 avec deux ou si la Bourse baisse
    for (cr, em, bo), part in {(1, 1, 1): .20, (-1, 1, 1): .10, (1, -1, 1): .10, (-1, -1, 1): 0, (1, 1, -1): 0, (-1, 1, -1): 0}.items():
        w = cibles(credit=cr, emergents=em, bourse=bo)
        assert np.isclose(w.get("SSO", 0), part) and np.isclose(w.get("QLD", 0), part) and np.isclose(sum(w.values()), 1), (cr, em, bo, w)
        assert w["GLD"] >= .10 - 1e-9 and w[bs.BOND] >= .10 - 1e-9 and set(w) <= set(bs.HOLDABLE), w
        assert np.isclose(w.get(bs.CASH_HOLD, 0), .4 - 2 * part), w          # ce qui sort du levier va au cash rémunéré (ici mieux classé qu'IEF)
    print("ok levier : 20 % + 20 %, moitié avec un filtre en baisse, rien avec deux ; 10 % or et 10 % obligations toujours là ; total 100 %")
    w = cibles(); secteurs = [k for k in bs.OFFENSIVE if k in w]; assert np.isclose(sum(w[k] for k in secteurs), .5), w          # 40 % de secteurs + 10 % d'or
    print("ok secteurs à 40 %")
    # un filtre qui bascule dans la semaine déclenche un rééquilibrage en fin de semaine, même hors fin de mois ; en milieu de semaine, rien
    c = marche(tournant=2); d = bs.decide(c, True, False); assert d["rebalance"] and "filtre" in d["reason"] and not d["filtres"]["credit"]
    d = bs.decide(c, False, False); assert not d["rebalance"]; d = bs.decide(marche(), True, False); assert not d["rebalance"]
    print("ok un filtre qui bascule déclenche les ordres en fin de semaine seulement")
    # le jour de la mise en service : le compte actuel passe aux nouvelles cibles, ventes d'abord, sans dépasser 100 %
    pos = {"BIL": 25000, "SSO": 25000, "XLE": 16667, "XLP": 16667, "XLV": 16666}; w = cibles(); o = bs.plan_orders(w, pos, 100000)
    assert [x for _, x in o] == sorted(x for _, x in o) and abs(sum(x for _, x in o)) < 1 and all(abs(w.get(k, 0) * 100000 - pos.get(k, 0) - dict(o).get(k, 0)) < 2001 for k in set(w) | set(pos)); print("ok passage aux nouvelles cibles, ventes d'abord")
    # historique trop court ou signal absent : erreur visible, jamais un ordre au hasard
    for faux in (marche().iloc[-200:], marche().drop(columns=[bs.CREDIT])):
        try: bs.decide(faux, True, True); raise SystemExit("aurait dû refuser")
        except (ValueError, KeyError): pass
    print("ok données incomplètes : refus")
