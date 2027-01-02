"""Tests hors ligne des voyants de santé et de la comparaison avec la simulation. `python test_sante.py`"""
import logging
import types
from datetime import date, datetime, timedelta

import numpy as np

import test_soir as ts
import test_zone as tz
import bot_zone as bz
import lanceur
import sante
import suivi

if __name__ == "__main__":
    logging.disable(logging.CRITICAL); lanceur.PROTECTION_ACTIVE = False
    if hasattr(lanceur, "TRESOR_ACTIF"): lanceur.TRESOR_ACTIF = False
    # répartition du gain : la somme des stratégies redonne celui du compte
    j = [(date(2027, 1, 4) + timedelta(days=i)).isoformat() for i in range(5)]; jours = list(zip(j, [100_000, 101_000, 100_500, 102_000, 101_000]))
    c = sante.cumul_des_trades({"zone": {"trades": [{"j": j[1], "gain": 600}, {"j": j[3], "gain": 900}], "ouvert": 0.0}, "soir": {"trades": [], "ouvert": -300.0}}, j[4]); q = sante.quotidien(jours, c)
    assert np.allclose([sum(q[k][i] for k in q) for i in range(4)], [b / a - 1 for (_, a), (_, b) in zip(jours, jours[1:])]) and np.isclose(q["zone"][0], .006) and np.isclose(q["soir"][3], -300 / 102_000) and np.isclose(q["base"][0], .004); print("ok gains répartis par stratégie")
    # voyants
    L = sante.LIMITES["alpaca"]["zone"]; f = lambda *x: sante.juger(list(x), L)["n"]; plat = [0.0] * 200
    assert f(.01, -.05) == "v" and f(.02, -.11) == "o" and f(.02, -.12, -.10) == "r" and f(.10, -.05, .2) == "v"
    assert f(*plat, -.05) == "v" and f(*plat, *plat, -.04) == "o" and f(*([-.0002] * 755)) == "o" and f(*([-.0002] * 756)) == "r" and f(*([.0005] * 800)) == "v"
    P = sante.LIMITES["ibkr"]["protection"]; assert sante.juger([-.0001] * 1000, P)["n"] == "v" and sante.juger([-.001] * 200, P)["n"] == "o"; print("ok voyants : pertes, 12 mois, 3 ans, assurance")
    for v in sante.LIMITES: assert all(l["perte"] < l.get("coupe", 1) for l in sante.LIMITES[v].values())
    for fin, n in ((.85, "v"), (.82, "o"), (.74, "r")): assert sante.bilan("ibkr", [("2027-01-04", 1e6), ("2027-01-05", 1e6 * fin)], {})["robot"]["n"] == n
    b = sante.bilan("alpaca", jours, c); assert set(b) == {"robot", "base", "zone", "soir"} and sante.resume(b, None, {}) == "Stratégies : rien d'anormal."
    b["zone"]["n"] = "r"; b["soir"]["n"] = "o"; assert sante.resume(b, {"zone": {"n": "o"}}, {"zone": "zone de bruit"}) == "À couper : zone de bruit. À surveiller : soir. Réel différent de la simulation : zone de bruit."; print("ok phrase du mois")
    # comparaison : les vrais robots tournent sur des séances simulées, le rejeu doit retrouver leurs trades
    d = tz.barres_simulees(70, seed=8); seances = sorted({k[0] for k in tz.reference(d)}); tc = ts.installer(d); sante.DEPUIS = seances[0]
    for x in seances: tz.journee(x)
    r = suivi.resultats([o for o in tc.ordres if o.filled_avg_price], [types.SimpleNamespace(symbol=p.symbol, market_value=float(p.qty) * tz.prix(p.symbol, d.close.iloc[-1])) for p in tc.get_all_positions()]); ts.H.t = datetime(seances[-1].year, seances[-1].month, seances[-1].day, 17, tzinfo=bz.NY); dc = bz.clients()[1]
    k = sante.controle(dc, r, 1, ts.H.t); n = len(r["zone"]["trades"]); assert n > 15 and k["zone"]["jours"] == min(21, len(seances)), (n, k)
    assert not k["zone"]["differents"] and not k["soir"]["differents"] and abs(k["zone"]["reel"] - k["zone"]["simule"]) < .012 and abs(k["soir"]["reel"] - k["soir"]["simule"]) < .012 and k["zone"]["n"] == k["soir"]["n"] == "v", k
    print(f"ok rejeu identique aux vrais robots : {k['zone']['jours']} séances, zone {k['zone']['reel']:+.2%} contre {k['zone']['simule']:+.2%}, soir {k['soir']['reel']:+.2%} contre {k['soir']['simule']:+.2%}")
    # un robot qui a raté des trades se voit ; le rejeu n'est lu qu'une fois par séance
    coupe = {**r, "zone": {"trades": r["zone"]["trades"][:-8], "ouvert": 0.0}}; assert sante.comparer(sante._rejeu["r"], coupe, 1)["zone"]["n"] == "o"
    dc.get_stock_bars = None; assert sante.controle(dc, r, 1, ts.H.t) == k and sante.controle(dc, r, bz.LEVIER, datetime(2026, 1, 2, 12, tzinfo=bz.NY)) is None; print("ok trades manqués repérés, une seule lecture par séance")
