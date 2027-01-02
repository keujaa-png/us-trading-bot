"""Tests hors ligne des données de suivi. `python test_app.py`"""
import os
import types
from datetime import date, datetime, timezone

import test_zone as tz          # règle l'environnement de test
import lanceur
import notif
import suivi
from alpaca.trading.enums import OrderSide, OrderStatus

T = lambda j, h, m=0: datetime(2026, 12, j, h, m, tzinfo=timezone.utc)


def o(sym, sens, q, prix, quand, cid): return types.SimpleNamespace(symbol=sym, side=OrderSide.BUY if sens > 0 else OrderSide.SELL, filled_qty=str(q), filled_avg_price=str(prix), filled_at=quand,
                                                                    submitted_at=quand, client_order_id=cid, status=OrderStatus.FILLED)


if __name__ == "__main__":
    # une position appartient à la stratégie qui l'ouvre, même si une autre la solde ; retournement achat -> vente le même jour ; VIXY réajusté
    L = [o("QQQ", 1, 10, 100, T(1, 15), "zone-a-achat"), o("QQQ", -1, 10, 103, T(1, 16), "zone-a-sortie"), o("QQQ", -1, 10, 103, T(1, 16, 1), "zone-a-vente"), o("QQQ", 1, 10, 101, T(1, 20), "zone-a-fin0"),
         o("QQQ", 1, 20, 100, T(1, 21), "soir-1-achat"), o("QQQ", -1, 20, 98, T(2, 15), "zone-b-reliquat"), o("QQQ", 1, 5, 100, T(3, 15), "zone-c-achat"), o("BIL", 1, 5, 90, T(3, 15), "base-x"),
         o("VIXY", 1, 100, 20, T(1, 21), "prot-1-achat"), o("VIXY", -1, 40, 30, T(2, 21), "prot-2-vente"), o("VIXY", -1, 60, 25, T(3, 21), "prot-3-vente")]
    r = suivi.resultats(L, [types.SimpleNamespace(symbol="QQQ", market_value="520")])
    x3 = suivi.resultats([o("TQQQ", 1, 10, 50, T(1, 15), "zone-a-hausse"), o("TQQQ", -1, 10, 52, T(1, 16), "zone-a-sortie"), o("SQQQ", 1, 20, 30, T(1, 16, 1), "zone-a-baisse"), o("SQQQ", -1, 20, 31, T(1, 20), "zone-a-fin0"),
                          o("TQQQ", 1, 10, 50, T(1, 21), "soir-1-achat"), o("TQQQ", -1, 10, 53, T(2, 14), "soir-1-vente"), o("SQQQ", 1, 5, 30, T(2, 15), "zone-b-baisse")], [types.SimpleNamespace(symbol="SQQQ", market_value="160")])
    assert [(x["gain"], x["sens"]) for x in x3["zone"]["trades"]] == [(20, 1), (20, -1)] and x3["zone"]["ouvert"] == 10 and [x["gain"] for x in x3["soir"]["trades"]] == [30], x3
    assert [x["gain"] for x in r["zone"]["trades"]] == [30, 20] and r["zone"]["ouvert"] == 20 and [x["gain"] for x in r["soir"]["trades"]] == [-40] and [x["gain"] for x in r["protection"]["trades"]] == [700], r
    print("ok gains rangés par stratégie")
    m = suivi.mois([("2026-12-02", 100000), ("2026-12-31", 99000), ("2027-01-04", 98000), ("2027-01-29", 103950)], [("2026-12-02", 600), ("2026-12-31", 606), ("2027-01-29", 600)])
    assert [(x["m"], x["p"]) for x in m] == [("2026-12", -0.01), ("2027-01", 0.05)]; print("ok perf par mois")
    # dernier point de la courbe : la nuit, la séance de la veille manque encore chez Alpaca ; en séance, le point du jour est en direct
    s = [date(2026, 12, 28), date(2026, 12, 29), date(2026, 12, 30)]; h = [("2026-12-24", 98344.0), ("2026-12-28", 98561.0)]; q = lambda j, hh, mm=0: datetime(2026, 12, j, hh, mm, tzinfo=lanceur.bz.NY)
    assert suivi.completer(h, 99020, s, q(30, 2)) == h + [("2026-12-29", 99020)] == suivi.completer(h, 99020, s[:2], q(29, 20)) and suivi.completer(h + [("2026-12-29", 99027.0)], 99020, s, q(30, 9, 29))[-1] == ("2026-12-29", 99027.0)
    assert suivi.completer(h + [("2026-12-29", 99027.0)], 99100, s, q(30, 9, 30)) == h + [("2026-12-29", 99027.0), ("2026-12-30", 99100)] and suivi.completer(h, 98500, s[:1], datetime(2026, 12, 27, 12, tzinfo=lanceur.bz.NY)) == h; print("ok dernier point de la courbe, de nuit comme en séance")
    # dividendes : droit acquis la veille du détachement, comptés au paiement, nets d'impôt, jamais deux fois
    A = lambda t, ex, p, x: types.SimpleNamespace(symbol=t, ex_date=date(2026, 12, ex), payable_date=p and date(2026, 12, p), rate=x)
    D = [o("XLP", 1, 100, 90, T(3, 20), "base-a"), o("XLP", -1, 100, 90, T(21, 15), "base-b"), o("XLE", 1, 50, 60, T(21, 15), "base-c"), o("BIL", 1, 10, 91, T(3, 20), "base-d"), o("BIL", -1, 4, 91, T(10, 20), "base-e")]
    N = [A("XLP", 21, 23, 1.0), A("XLE", 21, 23, 1.0), A("BIL", 22, 28, .5), A("XLP", 21, None, 9.0)]
    f = lambda j, credites=(): [(x["s"], x["j"], x["net"]) for x in suivi.dividendes(D, N, credites, date(2026, 12, j))]
    assert f(22) == [] and f(23) == [("XLP", "2026-12-23", 70.0)] and f(28) == f(23) + [("BIL", "2026-12-28", 3.0)]
    assert f(28, [{"symbol": "XLP", "date": "2026-12-23"}]) == [("BIL", "2026-12-28", 3.0)] and f(28, [{"symbol": "XLP", "date": "2026-09-23"}]) == f(28)
    assert suivi.avec_dividendes([("2026-12-22", 1000), ("2026-12-23", 990), ("2026-12-29", 995)], suivi.dividendes(D, N, [], date(2026, 12, 31))) == [("2026-12-22", 1000), ("2026-12-23", 1060.0), ("2026-12-29", 1068.0)]; print("ok dividendes")
    # perf du mois envoyée au soir du dernier jour seulement ; ordres neufs annoncés une fois
    envois = []; notif.envoyer = lambda g, t, c, *a, **k: envois.append((g, t, c)); os.environ["GH_TOKEN"] = "essai"
    base = {"mois": [{"m": "2026-12", "p": -0.0051, "spy": 0.004}], "compte": {"capital": 99490}, "jours": [["2026-12-02", 100000]], "ordres": [], "sante": {"robot": {"n": "v"}, "zone": {"n": "v"}}, "controle": None}; suivi.publier = lambda p: base
    cal = [date(2026, 12, 30), date(2026, 12, 31), date(2027, 1, 4)]; lanceur.perf_du_mois(cal[0], cal); assert not envois; lanceur.perf_du_mois(cal[1], cal)
    assert envois == [("mois", "Perf du mois : −0,51 %", "S&P 500 : +0,40 %\nDepuis le début : −0,51 %\nStratégies : rien d'anormal.")]; print("ok perf du mois :", envois[0][1], "|", envois[0][2].replace("\n", " | ")); envois.clear()
    x = {"t": "1", "s": "QQQ", "sens": 1, "q": 100, "prix": 680.0, "etat": "filled"}; lanceur.noter_ordres({"ordres": []}); lanceur.noter_ordres({"ordres": [x]}); lanceur.noter_ordres({"ordres": [x]})
    assert envois == [("ordres", "Ordre passé", "Achat QQQ, 68 000 $")], envois; print("ok ordre annoncé une seule fois")
    # l'attente tient l'app à jour sans dépasser l'heure
    t = [1e9]; n = []; lanceur.time = types.SimpleNamespace(time=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s)); notif.demandes = lambda: n.append(t[0]); suivi.publier = lambda p: (t.__setitem__(0, t[0] + 25), base)[1]; lanceur._etat["publie"] = 0
    lanceur.patienter(1800); assert abs(t[0] - 1e9 - 1800) < 1 and len(n) > 8 and max(n) <= 1e9 + 1800 - 90, (t[0] - 1e9, len(n)); print(f"ok attente de 30 min tenue à la seconde, {len(n)} passages pour l'app")
