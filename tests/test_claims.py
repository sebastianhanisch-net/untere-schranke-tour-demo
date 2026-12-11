"""Jede Zahl der README und der App wird hier aus den eingefrorenen Messreihen (oder neu) berechnet.

Die großen Tabellen erzeugt tools/ust_readme_tabellen.py; hier steht, dass sie wortgleich in der README stehen.
Dazu die Kriterien, die vor dem Messlauf festgelegt wurden (Kopf von tools/ust_make_tables.py), und eine Stichprobe,
die neu rechnet (Löser- und Subgradientenwerte als Band, weil die CI auf Linux läuft)."""

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import ust_baum as T  # noqa: E402
import ust_daten as D  # noqa: E402
import ust_evaluation as ev  # noqa: E402
import ust_instanz as I  # noqa: E402
import ust_loeser as L  # noqa: E402
import ust_readme_tabellen as TAB  # noqa: E402
import ust_schranken as R  # noqa: E402

README = (ROOT / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", list(TAB.BLOECKE))
def test_tabelle_steht_wortgleich_in_der_readme(name):
    assert TAB.BLOECKE[name]() in README, name


# ------------------------------------------------------------------------------------------------- Umfang
def test_umfang_der_messreihe():
    daten = D.laden()
    assert len(daten["serie"]) == 350
    for f in D.FAMILIEN:
        assert [len(D.alle_karten(f, n)) for n in D.SERIEN_N] == [20, 20, 20, 10]
    assert len(daten["torus"]) == 60 and len(daten["liste"]) == 100 and len(daten["budget30"]) == 100
    assert len(daten["abstimmung"]) == 40 and len(daten["lang"]) == 10


def test_bei_200_orten_sind_48_der_50_karten_vorgerechnet():
    assert (len(D.zelle(n=200)), len(D.alle_karten(n=200))) == (48, 50)
    assert "48 der 50 Karten der Messreihe vorgerechnet" in README


def test_abstimm_und_messkarten_sind_getrennt():
    daten = D.laden()
    assert {e["seed"] for e in daten["abstimmung"]} == {9000, 9001, 9002, 9003}
    assert min(z["seed"] for z in daten["serie"]) >= 100000


# ------------------------------------------------------------------------------------------------- Kriterien vor dem Lauf
def test_kriterium_1_jede_schranke_unter_dem_lp_und_das_lp_unter_dem_optimum():
    for z in D.laden()["serie"]:
        lp = z["subtour_lp"]
        werte = [z[s] for s in ("spannbaum", "einsbaum", "zuordnung", "grad_lp")]
        werte += [v for r in ("fallend", "polyak", "polyak_g") for v in z[r].values()]
        assert max(werte) <= lp * (1 + 1e-5) + 1e-3, (z["familie"], z["n"], z["seed"])
        assert lp <= z["beste_bekannt"] + 1e-3
        if z["bewiesen"]:
            assert z["optimum"] == z["beste_bekannt"] <= z["tour_lokal"] <= z["tour_nn"] * 1


def test_kriterium_2_die_held_karp_schranke_ist_in_jeder_zelle_im_mittel_hoechstens_ein_prozent_darunter():
    for f in D.FAMILIEN:
        for n in D.SERIEN_N:
            assert D.schranken_statistik(f, n)["werte"]["subtour_lp"][0] <= 1.0, (f, n)


def test_kriterium_3_der_spannbaum_ist_grob():
    s = D.schranken_statistik("gleich", 200, "zertifikat")["werte"]
    assert s["spannbaum"][0] >= 3 * s["subtour_lp"][0]


def test_kriterium_4_die_falle_gilt_nicht_fuer_die_voreinstellung_allein():
    """fallend liegt auf engen Haufen (n = 200) zwischen 0,5 und 2 % darunter oder tiefer: dann heißt es „hängt an Regel
    und Einstellung“, und beide Zahlen werden genannt."""
    fallend = D.regel_statistik("cluster_eng", 200, "fallend")["mittel"]
    polyak = D.regel_statistik("cluster_eng", 200, "polyak")["mittel"]
    assert fallend < 2 < polyak


def test_kriterium_5_die_voreinstellungs_karte_der_falle_zeigt_die_falle():
    k = D.falle_karte(1000)
    lp = k["subtour_lp"]
    assert 100 * (lp - k["ende"]["fallend"]) / lp < 0.5
    assert 100 * (lp - k["ende"]["polyak_g"]) / lp >= 2
    assert 100 * (k["ende"]["polyak_g"] - k["halb"]["polyak_g"]) / lp < 1


def test_kriterium_6_die_preise_schliessen_auf_der_startkarte_mehr_als_vier_fuenftel():
    k = I.karte("gleich", 50, 35)
    lp = L.subtour_lp(k.d).wert
    lauf = T.subgradient(k.d, 1000, merke=True)
    assert (lp - lauf.schranke) < 0.2 * (lp - lauf.schritte_wert[0])


def test_kriterium_7_die_nachbarliste_gibt_keine_schranke():
    assert sum(D.liste_statistik(f)["darueber"] for f in D.FAMILIEN) > 0


def test_kriterium_8_karten_ohne_beweis_sind_wenige():
    ohne = [z for z in D.laden()["serie"] if not z["bewiesen"]]
    assert len(ohne) <= 5
    assert all(e["bewiesen"] for e in D.laden()["torus"] + D.laden()["presets"])


# ------------------------------------------------------------------------------------------------- Stichprobe neu gerechnet
@pytest.mark.parametrize("familie,n,seed", [(f, n, 100003) for f in D.FAMILIEN for n in (20, 50)] + [("cluster_eng", 100, 100001)])
def test_stichprobe_neu_gerechnet(familie, n, seed):
    z = next(z for z in D.alle_karten(familie, n) if z["seed"] == seed)
    d = I.karte(familie, n, seed).d
    assert T.spannbaum(d)[0] == z["spannbaum"]
    assert T.einsbaum(d).schranke == z["einsbaum"]
    assert L.subtour_lp(d).wert == pytest.approx(z["subtour_lp"], rel=1e-5)
    assert T.subgradient(d, 300).schranke == pytest.approx(z["fallend"]["300"], rel=2e-3)
    if z["bewiesen"]:
        loesung = R.optimum(d, 120)
        if loesung.bewiesen:
            assert loesung.wert == z["optimum"]


def test_die_vorgerechnete_falle_karte_laesst_sich_nachrechnen():
    k = D.falle_karte(1000)
    d = I.karte(k["familie"], k["n"], k["seed"]).d
    obere = R.laenge(d, R.tour_lokal(d))
    lp = L.subtour_lp(d).wert
    assert lp == pytest.approx(k["subtour_lp"], rel=1e-5)
    for name in R.KURVEN:
        ende = R.kurve(d, name, 1000, obere).verlauf[-1]
        assert 100 * (ende - k["ende"][name]) / lp == pytest.approx(0, abs=0.5), name


def test_formel_liegt_auf_dem_torus_nah_und_im_quadrat_zu_tief():
    for n in (20, 50, 100):
        assert abs(D.schaetzung("gleich", n, "torus")["abweichung_mittel"]) < 2
        assert D.schaetzung("gleich", n, "quadrat")["abweichung_mittel"] < -5


def test_app_text_auf_gleichverteilten_orten_fehlt_weniger_als_ein_hundertstel_prozent():
    for regel in ("fallend", "polyak"):
        assert D.regel_statistik("gleich", 200, regel)["mittel"] < 0.01


def test_app_text_der_zwischenstand_eines_langen_laufs_ist_schlechter_als_ein_kurzer_lauf():
    assert D.lang_statistik("fallend")[0][0] > 10 * D.regel_statistik("cluster_eng", 200, "fallend")["mittel"]


def test_budget_30_hebt_die_schranke_auf_fast_keiner_karte():
    b = D.budget30()
    assert (sum(v[0] for v in b.values()), sum(v[1] for v in b.values())) == (99, 100)
    assert "99 von 100 Karten" in README


def test_kernsatz():
    s = D.schranken_statistik("gleich", 200, "zertifikat")
    w = s["werte"]
    assert s["m"] == 9
    assert (ev.zahl(w["spannbaum"][0], 0), ev.zahl(w["wahr"][0]), ev.zahl(w["subtour_lp"][0])) == ("17", "3,3", "4,1")
    assert "17 % / 3,3 % / 4,1 %" in README


def test_startkarte():
    k = I.karte("gleich", 200, 35)
    laenge = R.laenge(k.d, R.tour_lokal(k.d))
    opt = D.bekanntes_optimum("gleich", 200, 35)
    hk = R.zertifikat(laenge, L.subtour_lp(k.d).wert)
    wahr = 100 * (laenge - opt) / opt
    mst = R.zertifikat(laenge, T.spannbaum(k.d)[0])
    assert (ev.zahl(hk), ev.zahl(wahr), ev.zahl(mst)) == ("3,5", "2,9", "15,1")
    assert "3,5 % / 2,9 % / 15,1 %" in README


def test_beispielkarte_der_falle():
    k = D.falle_karte(1000)
    lp = k["subtour_lp"]
    abstand = {n: 100 * (lp - k["ende"][n]) / lp for n in R.KURVEN}
    assert k["seed"] == 100008 and D.laden()["falle_wahl"]["erfuellt_in_serie"] == 3
    assert (ev.zahl(abstand["polyak_g"]), ev.zahl(abstand["polyak"])) == ("13,6", "9,7") and abstand["fallend"] < 0.1
    assert "13,6 % / 9,7 %" in README


def test_schaetzung_zwei_masse():
    s = D.schaetzung("gleich", 20, "torus")
    assert (ev.zahl(abs(s["abweichung_mittel"]), 2), ev.zahl(s["abweichung_je_karte"])) == ("0,25", "5,4")
    assert s["abweichung_mittel"] < 0
    assert "0,25 % unter dem **Mittelwert**" in README and "5,4 % daneben" in README


def test_zweitpruefung_ohne_abweichung():
    ausgabe = (ROOT / "tools" / "ust_zweitpruefung_ausgabe.txt").read_text(encoding="utf-8", errors="replace")
    assert "GESAMT: 140" in ausgabe and "0 Fehler" in ausgabe.splitlines()[-1]
    assert "zusammen 140 ohne Abweichung" in README


def test_aufgerundetes_lp_nie_ueber_dem_optimum():
    for z in D.zelle():
        assert math.ceil(z["subtour_lp"] - 1e-6) <= z["optimum"]
