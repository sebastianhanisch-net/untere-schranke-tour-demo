"""Jeder Zweig jedes Verdikts, und jeder Satz muss in seinem Zweig wahr sein."""

import pytest

import ust_evaluation as ev
import ust_schranken as R


# --------------------------------------------------------------------------------------------------- Formatierung
def test_zahlen_in_deutscher_schreibweise():
    assert ev.zahl(3.14159) == "3,1"
    assert ev.zahl(-0.001) == "0,0"
    assert ev.zahl(-2.5, 1) == "-2,5"
    assert ev.prozent(17.04) == "17,0 %"
    assert ev.fein(0.744) == "0,74 %"
    assert ev.fein(4.44) == "4,4 %"
    assert ev.laenge_text(1234567.4) == "1 234 567"


# --------------------------------------------------------------------------------------------------- Zertifikat
def test_zertifikat_beweist_die_tour():
    art, text = ev.verdict_zertifikat(100, 99.2, 80.0, 100)
    assert art == "success" and "beweisbar die kürzeste" in text and "25,0 %" in text


def test_zertifikat_mit_bekanntem_optimum():
    art, text = ev.verdict_zertifikat(105, 100.0, 80.0, 102)
    assert art == "info"
    assert "höchstens 5,0 % zu lang" in text and "höchstens 31,2 %" in text and "In Wahrheit sind es 2,9 %" in text


def test_zertifikat_tour_ist_optimal_aber_nicht_bewiesen():
    art, text = ev.verdict_zertifikat(65, 64.0, 50.0, 65)
    assert art == "info" and "die Schranke allein beweist das nicht" in text and "In Wahrheit" not in text


def test_zertifikat_ohne_optimum():
    art, text = ev.verdict_zertifikat(105, 100.0, 80.0, None)
    assert art == "info" and "nicht gerechnet" in text and "In Wahrheit" not in text


# --------------------------------------------------------------------------------------------------- Preise
def test_preise_tour_gefunden_geht_vor():
    art, text = ev.verdict_preise(True, 33, 38, 38, 0, 4)
    assert art == "success" and "Rundreise" in text and "bewiesen" in text


def test_preise_ohne_gewinn_sagt_nicht_gehoben():
    """Der Fall bei sehr kleinem Budget: kein einziger 1-Baum liegt über dem ersten."""
    art, text = ev.verdict_preise(False, 1000.0, 1000.0, 1120.0, 17, 30)
    assert art == "warning"
    assert "nicht gehoben" in text and "30 1-Bäume" in text and "10,7 % unter dem Subtour-LP" in text


def test_preise_ohne_gewinn_auch_wenn_der_erste_schon_am_lp_liegt():
    art, text = ev.verdict_preise(False, 100.0, 100.0, 100.0, 4, 30)
    assert art == "warning" and "nicht gehoben" in text


def test_preise_praktisch_erreicht():
    art, text = ev.verdict_preise(False, 90.0, 99.95, 100.0, 4, 1000)
    assert art == "success" and "praktisch erreicht" in text and "4 Orte" in text


def test_preise_noch_darunter():
    art, text = ev.verdict_preise(False, 90.0, 98.0, 100.0, 12, 100)
    assert art == "info" and "Nach 100 1-Bäumen" in text and "2,0 % unter dem Subtour-LP" in text


@pytest.mark.parametrize("bester,art", [(99.89, "info"), (99.91, "success")])
def test_preise_knapp_unter_und_ueber_der_schwelle(bester, art):
    assert ev.verdict_preise(False, 90.0, bester, 100.0, 4, 1000)[0] == art


# --------------------------------------------------------------------------------------------------- Welche Karte
@pytest.mark.parametrize("k,j,erwartet", [(9, 0, "Meist ist der Spannbaum"), (0, 9, "Meist ist die Zuordnung"),
                                          (4, 4, "unentschieden"), (5, 4, "Meist ist der Spannbaum"), (3, 4, "unentschieden")])
def test_karte_wer_ist_staerker(k, j, erwartet):
    m = 9 if k + j != 8 or k == 4 else 8
    _, text = ev.verdict_karte("gleichverteilt", 200, 20.0, 12.0, 0.7, k, j, m, "luecke")
    assert erwartet in text


def test_karte_text_haengt_am_mass():
    _, a = ev.verdict_karte("Gitter", 20, 7.0, 6.0, 0.2, 0, 20, 20, "luecke")
    _, b = ev.verdict_karte("Gitter", 20, 7.0, 6.0, 0.2, 0, 20, 20, "zertifikat")
    assert "Unter der kürzesten Tour" in a and "höchstens so viel zu lang" in b and "Unter der kürzesten Tour" not in b


# --------------------------------------------------------------------------------------------------- Sieht fertig aus
N = {"a": "Regel A", "b": "Regel B", "c": "Regel C"}


def test_falle_alle_erreichen():
    art, text = ev.verdict_falle({"a": 0.0, "b": 0.05, "c": 0.09}, {"a": 0, "b": 0, "c": 0}, N)
    assert art == "success" and "Alle drei erreichen" in text and "sieht fertig aus" not in text


def test_falle_alle_gleich_weit():
    art, text = ev.verdict_falle({"a": 2.00, "b": 2.05, "c": 2.08}, {"a": 3, "b": 3, "c": 3}, N)
    assert art == "info" and "gleich weit" in text and "sieht fertig aus" not in text


def test_falle_eine_erreicht():
    art, text = ev.verdict_falle({"a": 14.7, "b": 9.5, "c": 0.0}, {"a": 0.2, "b": 3.0, "c": 5.0}, N)
    assert art == "warning" and "Nur die Regel „Regel C“ erreicht den Wert" in text
    assert "„Regel A“ bleibt 14,7 % darunter" in text and "„Regel B“ bleibt 9,5 % darunter" in text
    assert "„Regel A“ sieht fertig aus" in text and "„Regel B“ sieht fertig aus" not in text


def test_falle_zwei_erreichen_grammatik():
    _, text = ev.verdict_falle({"a": 5.0, "b": 0.0, "c": 0.0}, {"a": 5.0, "b": 0, "c": 0}, N)
    assert "Die Regeln „Regel B“ und „Regel C“ erreichen den Wert, die dritte nicht" in text


def test_falle_keine_erreicht():
    art, text = ev.verdict_falle({"a": 14.7, "b": 9.5, "c": 4.2}, {"a": 2.0, "b": 2.0, "c": 5.0}, N)
    assert art == "warning" and "Keine der drei Regeln" in text and "am nächsten kommt „Regel C“" in text and "4,2 %" in text


@pytest.mark.parametrize("abstand,gewinn,fertig", [(1.0, 0.99, True), (0.99, 0.0, False), (5.0, 1.0, False), (5.0, 0.0, True)])
def test_sieht_fertig_aus_grenzen(abstand, gewinn, fertig):
    assert ev.sieht_fertig_aus(abstand, gewinn) is fertig


def test_falle_negativer_gewinn_wird_nicht_negativ_gedruckt():
    _, text = ev.verdict_falle({"a": 5.0, "b": 0.0, "c": 0.0}, {"a": -1e-9, "b": 0, "c": 0}, N)
    assert "nur 0,00 Prozentpunkte" in text


# --------------------------------------------------------------------------------------------------- Schätzen
def test_schaetzung_teils_darueber():
    art, text = ev.verdict_schaetzung(-0.3, 5.1, 9, 20)
    assert art == "warning" and "0,30 % unter dem Mittelwert" in text and "9 von 20" in text and "keine Schranke" in text


def test_schaetzung_immer_darueber():
    art, text = ev.verdict_schaetzung(230.0, 230.0, 20, 20)
    assert art == "warning" and "allen 20 Karten" in text and "unbrauchbar" in text and "über dem Mittelwert" in text


def test_schaetzung_nie_darueber():
    art, text = ev.verdict_schaetzung(-17.2, 17.2, 0, 20)
    assert art == "info" and "keiner der 20 Karten" in text and "nicht" in text


def test_texte_ohne_dezimalpunkt():
    import re

    texte = [
        ev.verdict_zertifikat(105, 100.5, 80.0, 102)[1],
        ev.verdict_preise(False, 90.0, 98.4, 100.0, 12, 100)[1],
        ev.verdict_karte("x", 20, 7.5, 6.5, 0.25, 1, 2, 3, "luecke")[1],
        ev.verdict_falle({"a": 14.7, "b": 9.5, "c": 0.0}, {"a": 0.2, "b": 3.0, "c": 5.0}, N)[1],
        ev.verdict_schaetzung(-0.3, 5.1, 9, 20)[1],
    ]
    for t in texte:
        assert not re.search(r"\d\.\d", t), t


def test_beweist_rundet_auf():
    assert R.beweist(101, 100.000002) and not R.beweist(101, 100.0000001)
