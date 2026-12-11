"""Randfälle und Gegenproben: sehr kleine Karten, Gleichstände, Schrittweite 0, kleines Budget, Nachbarliste, Torus."""

import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import ust_baum as T
import ust_daten as D
import ust_evaluation as ev
import ust_instanz as I
import ust_nachbarliste as N
import ust_schaetzung as E
import ust_schranken as R

ROOT = Path(__file__).resolve().parent.parent


def matrix(orte):
    d = np.zeros((len(orte), len(orte)), dtype=np.int64)
    for i, p in enumerate(orte):
        for j, q in enumerate(orte):
            s = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2
            r = math.isqrt(s)
            d[i, j] = r if r * r == s else r + 1
    return d


def test_drei_orte_der_einsbaum_ist_die_tour():
    d = matrix([(0, 0), (30, 0), (0, 40)])
    assert T.einsbaum(d).schranke == 120
    lauf = T.subgradient(d, 10)
    assert lauf.tour is not None and lauf.benutzt == 1 and lauf.schranke == 120


def test_vier_orte_die_ganze_leiter():
    d = matrix([(0, 0), (10, 0), (10, 10), (0, 10)])
    leiter = R.leiter(d)
    for s in R.SPROSSEN:
        assert leiter.werte[s] <= 40 + 1e-6
    assert leiter.werte["subtour_lp"] == pytest.approx(40, abs=1e-6)
    assert R.optimum(d).wert == 40


def test_alle_orte_auf_einer_geraden():
    d = matrix([(x, 0) for x in (0, 3, 7, 12, 20, 21, 30, 44)])
    leiter = R.leiter(d)
    opt = R.optimum(d)
    assert opt.bewiesen and opt.wert == 88                          # hin und zurück
    assert leiter.werte["spannbaum"] == 44
    assert leiter.werte["subtour_lp"] == pytest.approx(88, abs=1e-5)
    assert all(leiter.werte[s] <= 88 + 1e-5 for s in R.SPROSSEN)


def test_regelmaessiges_gitter_mit_vielen_gleichstaenden():
    d = matrix([(10 * x, 10 * y) for x in range(4) for y in range(4)])
    leiter = R.leiter(d)
    opt = R.optimum(d)
    assert opt.bewiesen and opt.wert == 160
    assert all(leiter.werte[s] <= 160 + 1e-5 for s in R.SPROSSEN)
    assert leiter.werte["subtour_lp"] == pytest.approx(160, abs=1e-5)


def test_doppelte_orte():
    d = matrix([(0, 0), (0, 0), (10, 0), (10, 0), (5, 8)])
    leiter = R.leiter(d)
    opt = R.optimum(d)
    assert opt.bewiesen
    assert all(leiter.werte[s] <= opt.wert + 1e-5 for s in R.SPROSSEN)


@pytest.mark.parametrize("familie", D.FAMILIEN)
def test_jede_kartenform_in_der_kleinsten_groesse(familie):
    k = I.karte(familie, 20, 3)
    leiter = R.leiter(k.d)
    opt = R.optimum(k.d, 60)
    assert opt.bewiesen
    assert all(leiter.werte[s] <= opt.wert * (1 + 1e-6) + 1e-6 for s in R.SPROSSEN)


def test_gegenprobe_schrittweite_null_aendert_nichts():
    k = I.karte("gleich", 20, 35)
    lauf = T.subgradient(k.d, 50, "fest", par=0.0)
    assert lauf.schranke == T.einsbaum(k.d).schranke
    assert set(lauf.verlauf) == {lauf.schranke}


def test_budget_ein_einziger_einsbaum():
    k = I.karte("gleich", 20, 35)
    lauf = T.subgradient(k.d, 1)
    assert lauf.benutzt == 1 and lauf.schranke == T.einsbaum(k.d).schranke


def test_kleines_budget_hebt_die_schranke_nicht_und_das_verdikt_sagt_es():
    """Fallende Schritte mit 30 1-Bäumen bei 50 Orten: die großen ersten Schritte verschlechtern nur."""
    ohne_gewinn = [e for e in D.laden()["budget30"] if e["mit_budget_30"] <= e["ohne_preise"] + 1e-6]
    assert ohne_gewinn
    e = ohne_gewinn[0]
    k = I.karte(e["familie"], 50, e["seed"])
    lauf = T.subgradient(k.d, 30, merke=True)
    assert lauf.schranke == pytest.approx(lauf.schritte_wert[0], abs=1e-6)
    art, text = ev.verdict_preise(lauf.tour is not None, lauf.schritte_wert[0], lauf.schranke, lauf.schranke * 1.1, 10, lauf.benutzt)
    assert art == "warning" and "nicht gehoben" in text


def test_gegenprobe_nachbarliste_liefert_einen_wert_ueber_dem_optimum():
    """Nur Kanten zu den 5 nächsten Orten: die Zahl kann über der kürzesten Tour liegen, ist also keine Schranke."""
    opt = {(z["familie"], z["seed"]): z["optimum"] for z in D.zelle(n=100)}
    treffer = [e for e in D.laden()["liste"]
               if e["wert"] is not None and (e["familie"], e["seed"]) in opt and e["wert"] > 1.01 * opt[(e["familie"], e["seed"])]]
    assert treffer
    e = treffer[0]
    k = I.karte(e["familie"], 100, e["seed"])
    assert N.listenwert(k.d) > opt[(e["familie"], e["seed"])]
    assert T.subgradient(k.d, N.LISTE_SCHRITTE).schranke <= opt[(e["familie"], e["seed"])] + 1e-6


def test_liste_die_zerfaellt_gibt_keinen_wert():
    links = [(x, y) for x in range(3) for y in range(3)]
    rechts = [(1000 + x, y) for x in range(3) for y in range(3)]
    d = matrix(links + rechts)
    assert N.zerfaellt(N.listenmaske(d, 5))
    assert N.listenwert(d, 5) is None


def test_volle_liste_ist_der_normale_lauf():
    k = I.karte("gleich", 20, 35)
    assert N.listenwert(k.d, 19, 100) == pytest.approx(T.subgradient(k.d, 100).schranke)


def test_torus_abstand_nimmt_den_kuerzeren_weg():
    assert E.torus_abstand((0, 0), (9999, 0)) == 1
    assert E.torus_abstand((100, 100), (100, 100)) == 0
    assert E.torus_abstand((0, 0), (5000, 0)) == 5000
    assert E.torus_abstand((0, 0), (9997, 9996)) == 5


def test_torus_ist_nie_weiter_als_das_quadrat():
    k = I.karte("gleich", 30, 5)
    assert (E.torus_abstaende(k.orte) <= k.d).all()


def test_formel():
    assert E.formel(100) == pytest.approx(0.7124 * 10 * 10000)


def test_torus_gibt_es_nur_gleichverteilt():
    with pytest.raises(ValueError):
        D.schaetzung("gitter", 20, "torus")


def test_ergebnisse_haengen_nicht_am_hash_seed():
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "import ust_instanz as I, ust_schranken as R;"
        "k = I.karte('cluster_eng', 30, 4); l = R.leiter(k.d, 200);"
        "print(sorted((s, round(v, 6)) for s, v in l.werte.items()), R.tour_lokal(k.d), sorted(l.subtour_kanten))"
    )
    aus = []
    for seed in ("0", "1"):
        env = dict(os.environ, PYTHONHASHSEED=seed, OMP_NUM_THREADS="1")
        r = subprocess.run([sys.executable, "-c", code, str(ROOT)], capture_output=True, text=True, env=env, timeout=300,
                           stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stderr
        aus.append(r.stdout)
    assert aus[0] == aus[1]
