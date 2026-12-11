"""Die beiden kleinen Karten: jede Zahl, die man an ihnen von Hand nachrechnen kann."""

import numpy as np
import pytest

import ust_baum as T
import ust_instanz as I
import ust_loeser as L
import ust_schranken as R

A, B, C, D, E, F, G = range(7)


def kanten(liste):
    return {frozenset(e) for e in liste}


def tourkanten(tour):
    return kanten(zip(tour, tour[1:] + tour[:1]))


def test_leiter_der_sieben_orte(hand7):
    leiter = R.leiter(hand7.d)
    w = leiter.werte
    assert w["spannbaum"] == 26
    assert w["zuordnung"] == 29
    assert w["einsbaum"] == 33
    assert w["grad_lp"] == pytest.approx(37, abs=1e-6)
    assert w["subtour_lp"] == pytest.approx(38, abs=1e-6)
    assert w["preise"] == pytest.approx(38, abs=1e-6)          # die Preise finden die Tour selbst
    assert kanten(leiter.spannbaum_kanten) == kanten([(A, F), (B, E), (B, F), (C, D), (D, G), (E, G)])
    assert sorted(sorted(k) for k in leiter.zuordnung_kreise) == [[A, F], [B, E], [C, D, G]]
    assert list(leiter.einsbaum.grad) == [2, 3, 1, 2, 2, 2, 2]


def test_luecke_des_spannbaums_auf_den_sieben_orten(hand7):
    assert R.luecke(26, 38) == pytest.approx(31.6, abs=0.05)


def test_kuerzeste_tour_der_sieben_orte(hand7):
    loesung = R.optimum(hand7.d)
    assert loesung.bewiesen and loesung.wert == 38
    assert tourkanten(list(loesung.tour)) == tourkanten([A, C, D, G, E, B, F])


def test_preise_mit_festem_schritt_33_35_37_38(hand7):
    lauf = T.subgradient(hand7.d, 1000, "fest", merke=True)
    assert [float(v) for v in lauf.schritte_wert] == [33, 35, 37, 38]
    assert lauf.benutzt == 4
    assert [float(v) for v in lauf.pi] == [0, 3, -3, 0, 0, 0, 0]
    assert lauf.tour is not None and tourkanten(lauf.tour) == tourkanten([A, C, D, G, E, B, F])
    vierter = T.einsbaum(hand7.d, lauf.pi)
    assert frozenset((A, C)) in kanten(vierter.kanten) and frozenset((A, B)) not in kanten(vierter.kanten)


def test_tour_vom_naechsten_nachbarn_ab_a_ist_beweisbar_die_kuerzeste(hand7):
    for tour in (R.tour_nn(hand7.d), R.tour_lokal(hand7.d)):
        assert R.laenge(hand7.d, tour) == 38
    assert R.beweist(38, 38.0) and R.beweist(38, 37.2) and not R.beweist(38, 36.9999)


def test_zertifikat_einer_schlechten_tour(hand7):
    """Nächster Nachbar ab G: Länge 50. Was jede Schranke darüber sagt."""
    import ust_suche as S

    laenge = R.laenge(hand7.d, S.naechster_nachbar(hand7.d, G))
    assert laenge == 50
    assert R.zertifikat(laenge, 26) == pytest.approx(92.3, abs=0.05)
    assert R.zertifikat(laenge, 33) == pytest.approx(51.5, abs=0.05)
    assert R.zertifikat(laenge, 38) == pytest.approx(31.6, abs=0.05)


def test_sechs_orte_die_luecke_bleibt(hand6):
    leiter = R.leiter(hand6.d)
    assert leiter.werte["grad_lp"] == pytest.approx(64, abs=1e-6)
    assert leiter.werte["subtour_lp"] == pytest.approx(64, abs=1e-6)
    assert L.subtour_lp(hand6.d).wert == pytest.approx(64, abs=1e-6)
    loesung = R.optimum(hand6.d)
    assert loesung.bewiesen and loesung.wert == 65
    assert not R.beweist(65, leiter.werte["subtour_lp"])
    for tour in (R.tour_nn(hand6.d), R.tour_lokal(hand6.d)):
        assert R.laenge(hand6.d, tour) >= 65


@pytest.mark.parametrize("regel", ["fest", "fallend", "polyak"])
def test_auf_den_sechs_orten_kommt_kein_preis_ueber_64(hand6, regel):
    lauf = T.subgradient(hand6.d, 1000, regel, obere=65)
    assert lauf.schranke <= 64 + 1e-6 and lauf.tour is None


def test_zufaellige_preise_bleiben_auf_den_sechs_orten_unter_64(hand6):
    rng = np.random.default_rng(6)
    assert max(T.einsbaum(hand6.d, rng.uniform(-15, 15, 6)).schranke for _ in range(2000)) <= 64 + 1e-9


def test_namen_der_kleinen_karten(hand7):
    assert [I.ortsname(hand7, i) for i in range(7)] == list("ABCDEFG")
    k = I.karte("gleich", 20, 1)
    assert I.ortsname(k, 3) == "Ort 3"


def test_kleine_karten_ignorieren_n_und_seed():
    a, b = I.karte("hand7", 200, 35), I.karte("hand7", 20, 1)
    assert a.orte == b.orte and a.n == 7 and a.seed == 0
