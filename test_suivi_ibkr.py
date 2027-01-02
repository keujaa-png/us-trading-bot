"""Tests hors ligne des données envoyées à l'app pour le compte IBKR. `python test_suivi_ibkr.py [fichier]` écrit un exemple."""
import json
import logging
import os
import sys
import types
from datetime import date, datetime, timedelta

import shutil
os.environ["IBKR_JOURNAL"] = "/tmp/test-suivi-ibkr"; shutil.rmtree("/tmp/test-suivi-ibkr", ignore_errors=True)
import numpy as np
import pandas as pd

import test_futures as tf
import test_ibkr as ti
import bot_base
import bot_protection as bp
import bot_taux as bx
import bot_zone as bz
import ibkr
import lanceur
import serveur
import suivi
import suivi_ibkr as si
from alpaca.trading.enums import OrderSide, OrderStatus

NY = bz.NY

if __name__ == "__main__":
    vu = si.masquer("Lanceur : le compte DUR123456 (ou U7654321) refuse, clé PKABCDEFGHIJKLMNOP et ghp_aB3dEfGh, serveur 10.20.30.40 ; ordre zone-20270104-MNQ+-achat à 27473.25, 6 contrats U.S. 2027")
    assert vu == "Lanceur : le compte (compte) (ou (compte)) refuse, clé *** et ***, serveur *** ; ordre zone-20270104-MNQ+-achat à 27473.25, 6 contrats U.S. 2027", vu; print("ok alertes publiques sans numéro de compte ni clé")
    logging.disable(logging.CRITICAL)
    # gains : achat, vente à découvert, contrats canadiens en dollars US, position en cours
    o = lambda t, s, q, px, j, i: types.SimpleNamespace(id=i, symbol=t, side=OrderSide.BUY if s > 0 else OrderSide.SELL, filled_qty=str(q), filled_avg_price=str(px), filled_at=datetime(2026, 12, j, 15, tzinfo=NY), submitted_at=datetime(2026, 12, j, 15, tzinfo=NY), status=OrderStatus.FILLED)
    tc = types.SimpleNamespace(montant=lambda n, px: ibkr.montant_local(n, px) * (.7 if n == "CGB" else 1))
    L = [o("MNQ+", 1, 10, 25000, 1, "zone-a"), o("MNQ+", -1, 10, 25100, 1, "zone-b"), o("MNQ-", 1, 10, 25100, 2, "zone-c"), o("MNQ-", -1, 10, 25000, 2, "zone-d"), o("MNQ+", 1, 5, 25000, 3, "soir-a"), o("MNQ+", -1, 5, 24900, 4, "soir-b"),
         o("CGB-", 1, 8, 115, 5, "taux-a"), o("ZT+", 1, 10, 101, 6, "taux-b"), o("ZT+", 1, 5, 102, 7, "taux-c"), o("SSO", 1, 10, 50, 8, "base-a")]
    r, lots = si.resultats(tc, L, [types.SimpleNamespace(symbol="CGB-", market_value=str(8 * 114_000 * .7)), types.SimpleNamespace(symbol="ZT+", market_value=str(15 * 2000 * 101.5))])
    assert [(x["gain"], x["sens"]) for x in r["zone"]["trades"]] == [(2000, 1), (2000, -1)] and [x["gain"] for x in r["soir"]["trades"]] == [-1000], r
    assert abs(r["mois"]["ouvert"] - 5600) < 1 and r["deux_ans"]["ouvert"] == 10 * 2000 * .5 - 5 * 2000 * .5 and "SSO" not in r; print("ok gains par stratégie, à l'achat comme à la vente")
    # courbe : départ figé, un point par séance, rien la nuit ni le week-end avant la première séance
    f = "/tmp/test-suivi-ibkr/c.json"; os.makedirs(os.path.dirname(f), exist_ok=True); os.path.exists(f) and os.remove(f)
    s = [date(2026, 12, 31), date(2027, 1, 4), date(2027, 1, 5)]; q = lambda m, j, h, mi=0: datetime(2027 if m == 1 else 2026, m, j, h, mi, tzinfo=NY)
    for quand, c in ((q(1, 2, 12), 1e6), (q(1, 3, 12), 1e6), (q(1, 4, 9, 29), 1.0e6), (q(1, 4, 9, 35), 1.001e6), (q(1, 4, 16, 5), 1.002e6), (q(1, 5, 3), 1.003e6), (q(1, 5, 10), 1.004e6)): h = si.courbe(f, c, [x for x in s if x <= quand.date()], quand)
    assert h["depart"] == ["2027-01-02", 1e6] and h["jours"] == {"2027-01-04": 1.003e6, "2027-01-05": 1.004e6} and len(h["intra"]) == 1, h; assert h["gains"]["2027-01-05"] == {}; print("ok courbe du capital")
    # fichier complet, sur un compte fictif qui a tourné trois séances
    H = ti.H; d = tf.tz.barres_simulees(70, seed=8); jours = sorted({k[0] for k in tf.tz.reference(d)})[-4:]; os.environ["IBKR_LEVIER"] = "1.25"; c, ib = tf.installer(d); os.environ["IBKR_JOURNAL"] = "/tmp/test-suivi-ibkr"; j0 = jours[0]
    bx.clotures = lambda dc, titres=("SHY", "BIL"), jours=460: tf.prix(.0001, titres); bx.calendrier = lambda tc, jour: [x.date() for x in pd.bdate_range(jour.replace(day=1), jour + timedelta(days=62))]; si.bt.calendrier = bx.calendrier
    idx = pd.bdate_range(end=pd.Timestamp(jours[-1]), periods=400); t = np.arange(400); import base_strategy as bs
    fermes = pd.DataFrame({k: 100 * np.exp((.0004 + .00002 * i) * t) for i, k in enumerate(bs.SIGNAL_TICKERS)} | {"HYG": 100 + t * .01, "SHY": 100 + t * .001}, index=idx)
    bot_base.fetch_closes = lambda dc: fermes; idl = pd.bdate_range(end=pd.Timestamp(jours[-1]), periods=800); bot_base.fetch_monde = lambda dc: pd.DataFrame({k: 100 + np.arange(800) * (.03 if k == "SPY" else .01) for k in bs.MONDE_TICKERS}, index=idl); bot_base.period_end_flags = lambda tc: (True, True); bot_base.load_dotenv = lambda: None; bp.indices = lambda m, controle_age=True: (16.2, 18.9)
    dc = bz.clients()[1]; vrai = dc.get_stock_bars
    def barres(r):
        if r.symbol_or_symbols != "SPY" and r.symbol_or_symbols != ["SPY"]: return vrai(r)
        k = pd.bdate_range(r.start, H.t.date()); return types.SimpleNamespace(df=pd.DataFrame({"close": 700 + np.arange(len(k)) * .8}, index=pd.MultiIndex.from_product([["SPY"], k.tz_localize(NY)])))
    dc.get_stock_bars = barres; dc.get_stock_snapshot = lambda r: {bz.SYMBOLE: types.SimpleNamespace(daily_bar=types.SimpleNamespace(close=603.0, high=611.0, low=601.0))}
    si.datetime = tf.tz.FauxDatetime; vus = []; fic = f"/tmp/test-suivi-ibkr/courbe-{c.compte}.json"; os.path.exists(fic) and os.remove(fic); si.suivi.regime  # noqa: B018
    si.regime.bourse = lambda clot, vix: {"fond": "hausse", "panique": False, **{s_: {"hausse": True, "depuis": 41, "seuil": 690, "prix": 723.4, "ecart": .048} for s_ in ("SPY", "QQQ")}}
    H.t = datetime(j0.year, j0.month, j0.day, 8, 0, tzinfo=NY) - timedelta(days=1); e = si.etat(); assert e["jours"] == [(e["debut"], 1e6)] and not e["positions"] and e["levier"] == 1.25 and not e["mois"]; json.dumps(e)
    for j in jours:
        H.t = datetime(j.year, j.month, j.day, 9, 31, tzinfo=NY); bot_base.run() if j == j0 else None; bx.agir(); tf.tz.journee(j)
        H.t = datetime(j.year, j.month, j.day, 16, 5, tzinfo=NY); e = si.etat({"t": H.t.isoformat(), "nom": "taux"}); vus.append(e["compte"]["capital"])
    assert e["signaux"]["base"]["pays"] == {"monde": .0753, "us": .2239, "ouvert": False}, e["signaux"]["base"].get("pays")
    json.dumps(e); p = {x["s"]: x for x in e["positions"]}; assert len(e["jours"]) == 5 and {"ZT", "SSO", "QLD"} <= set(p) and e["compte"]["veille"] == e["jours"][-2][1] and "DU" not in json.dumps({k: v for k, v in e.items() if k != "ordres"}) and c.compte not in json.dumps(e)
    autres = sum(sum(t["gain"] for t in r["trades"]) + r["ouvert"] for r in e["resultats"].values()); assert abs(autres) < 2e5 and {x["qui"] for x in e["ordres"]} >= {"base", "zone", "deux_ans"}, autres
    x = e["sante"]; assert set(x) == {"robot", "base", *si.NOMS} and {v["n"] for v in x.values()} <= {"v", "o"} and x["zone"]["seances"] == 4 and e["controle"] is None, x
    assert abs(p["ZT"]["part"]) > 3 and p["ZT"]["fut"] and not p["SSO"]["fut"] and .2 < e["regime"]["expo"] < 4; print(f"ok fichier de l'app : {len(e['positions'])} positions, {len(e['ordres'])} ordres, {len(json.dumps(e)) // 1000} ko, sans numéro de compte")
    # compte réel : rien ne part ; panne : les robots ne le voient pas ; clé jamais écrite dans le journal
    envois = []; si.deposer = lambda contenu, cle: envois.append(json.loads(contenu)); os.environ["GIST_TOKEN"] = "ghp_secret123"; assert si.publier() and envois[0]["courtier"] == "ibkr"
    c.compte, garde = "U777", c.compte; assert not si.publier() and len(envois) == 1; c.compte = garde; mots = []; si.log.warning = mots.append
    def panne(contenu, cle): raise RuntimeError("refus ghp_secret123")
    si.deposer = panne; assert si.publier() is False and "ghp_secret" not in mots[0]; print("ok compte réel jamais publié, pannes sans effet, clé masquée")
    # le serveur publie toutes les 10 minutes en séance, toutes les heures sinon
    n = []; si.publier = lambda x=None: n.append(H.t); serveur.datetime = tf.tz.FauxDatetime; serveur.prevenir = lambda *a: None; serveur.APP["fait"] = float("-inf"); H.t = datetime(jours[1].year, jours[1].month, jours[1].day, 11, tzinfo=NY); serveur.dormir(3600); a = len(n)
    H.t = datetime(jours[1].year, jours[1].month, jours[1].day, 20, tzinfo=NY); n.clear(); serveur.dormir(4 * 3600); assert 5 <= a <= 7 and 3 <= len(n) <= 5, (a, len(n)); print(f"ok {a} envois par heure en séance, {len(n)} en 4 heures la nuit")
    if len(sys.argv) > 1: json.dump(e, open(sys.argv[1], "w"))
