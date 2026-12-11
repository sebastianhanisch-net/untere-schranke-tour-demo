"""Presets und Permalink: jedes Preset setzt jeden Regler und zeigt, was sein Name und sein Verdikt sagen."""

import pytest
import streamlit as st

import ust_constants as C
import ust_daten as D
import ust_evaluation as ev
import ust_instanz as I
import ust_presets as P
import ust_schranken as R


def ergebnis(name):
    """Die Zahlen der Hauptansicht für ein Preset, ohne die App: (Karte, Tourlänge, Leiter, Optimum oder None)."""
    werte = {key: C.PRESETS[name].get(key, P.SETTING_SPECS[state].default) for key, state in P.PRESET_KEYS.items()}
    karte = I.karte(werte["karte"], werte["n"], werte["seed"])
    tour = R.tour_lokal(karte.d) if werte["tour"] == "lokal" else R.tour_nn(karte.d)
    leiter = R.leiter(karte.d)
    opt = None
    if not I.ist_hand(karte.familie):
        opt = D.bekanntes_optimum(karte.familie, karte.n, karte.seed)
    if opt is None and karte.n <= C.OPTIMUM_LIVE_BIS:
        loesung = R.optimum(karte.d, 60)
        assert loesung.bewiesen
        opt = loesung.wert
    return karte, R.laenge(karte.d, tour), leiter, opt


def verdikt(name):
    _, laenge, leiter, opt = ergebnis(name)
    return ev.verdict_zertifikat(laenge, leiter.werte["subtour_lp"], leiter.werte["spannbaum"], opt)


def test_ein_preset_setzt_jeden_regler_auch_den_ohne_eintrag():
    for name, preset in C.PRESETS.items():
        for state_key, spec in P.SETTING_SPECS.items():
            st.session_state[state_key] = "alt"
        P.apply_preset(name)
        for key, state_key in P.PRESET_KEYS.items():
            assert st.session_state[state_key] == preset.get(key, P.SETTING_SPECS[state_key].default), (name, key)


def test_preset_keys_decken_alle_regler():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_jedes_preset_hat_eine_hilfe_und_erlaubte_werte():
    assert set(C.PRESET_HELP) == set(C.PRESETS)
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            assert P.uebernehmbar(spec, wert) == wert, (name, key)


def test_presets_sind_verschieden():
    voll = [tuple(p.get(k, P.SETTING_SPECS[s].default) for k, s in P.PRESET_KEYS.items()) for p in C.PRESETS.values()]
    assert len(set(voll)) == len(voll)


def test_standard_ist_das_erste_preset():
    erstes = next(iter(C.PRESETS.values()))
    for key, state_key in P.PRESET_KEYS.items():
        assert erstes.get(key, P.SETTING_SPECS[state_key].default) == P.SETTING_SPECS[state_key].default


# ---------------------------------------------------------------------------------------------------- was die Presets zeigen
def test_preset_200_orte_zertifikat_mit_wahrem_wert():
    name = "200 Orte: höchstens so weit"
    karte, laenge, leiter, opt = ergebnis(name)
    assert karte.n == 200 and opt is not None                       # das Optimum ist vorgerechnet
    art, text = verdikt(name)
    assert art == "info" and "höchstens" in text and "In Wahrheit sind es" in text
    hk = R.zertifikat(laenge, leiter.werte["subtour_lp"])
    mst = R.zertifikat(laenge, leiter.werte["spannbaum"])
    assert hk < 5 and mst > 3 * hk                                  # „höchstens so weit“ ist hier eine kleine Zahl


def test_preset_sieben_orte_ist_beweisbar():
    karte, laenge, _, opt = ergebnis("Von Hand: sieben Orte")
    assert karte.n == 7 and laenge == opt == 38
    assert verdikt("Von Hand: sieben Orte")[0] == "success"


def test_preset_die_schranke_beweist_die_tour():
    name = "Die Schranke beweist die Tour"
    _, laenge, leiter, opt = ergebnis(name)
    assert laenge == opt and R.beweist(laenge, leiter.werte["subtour_lp"])
    art, text = verdikt(name)
    assert art == "success" and "beweisbar die kürzeste" in text
    assert not R.beweist(laenge, leiter.werte["spannbaum"])


def test_preset_enge_haufen_grobe_schranken():
    karte, laenge, leiter, opt = ergebnis("Enge Haufen: grobe Schranken")
    assert karte.familie == "cluster_eng" and opt is not None
    assert R.luecke(leiter.werte["zuordnung"], opt) > 40 and R.luecke(leiter.werte["grad_lp"], opt) > 40
    assert R.luecke(leiter.werte["subtour_lp"], opt) < 1


def test_preset_eine_luecke_bleibt():
    name = "Eine Lücke bleibt: sechs Orte"
    _, laenge, leiter, opt = ergebnis(name)
    assert laenge == opt == 65 and leiter.werte["subtour_lp"] == pytest.approx(64, abs=1e-6)
    art, text = verdikt(name)
    assert art == "info" and "die Schranke allein beweist das nicht" in text


# ---------------------------------------------------------------------------------------------------- Adresszeile
@pytest.mark.parametrize("state_key,roh,erwartet", [
    ("ust_familie", "netz", "netz"), ("ust_familie", "mond", None),
    ("ust_n", "50", 50), ("ust_n", "1", 20), ("ust_n", "9999", 200), ("ust_n", "75", 50), ("ust_n", "abc", None),
    ("ust_seed", "-5", 0), ("ust_seed", "10000000", C.SEED_MAX), ("ust_seed", "x", None),
    ("ust_tour", "nn", "nn"), ("ust_tour", "beste", None),
])
def test_werte_aus_der_adresszeile(state_key, roh, erwartet):
    assert P.uebernehmbar(P.SETTING_SPECS[state_key], roh) == erwartet
