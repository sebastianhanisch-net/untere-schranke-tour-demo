"""AppTest: Standard, jedes Preset, jede Ansicht, jeder Zweig der Regler. Kein Test hängt an der Laufzeit."""

import ast
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ust_constants as C
import ust_daten as D
import ust_instanz as I
import ust_schranken as R

ROOT = Path(__file__).resolve().parent.parent
APP_PATH = str(ROOT / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    return at


def _ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    return at


def _meldungen(at) -> list:
    return [m.value for art in (at.success, at.info, at.warning) for m in art]


def _metrik(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_start_zeigt_zertifikat_mit_wahrem_wert():
    at = _fresh_app()
    texte = _meldungen(at)
    assert any("höchstens" in t and "In Wahrheit sind es" in t for t in texte)
    assert _metrik(at, "In Wahrheit zu lang") != "nicht gerechnet"       # n = 200, Zufalls-Seed 35: vorgerechnet


def test_kernbotschaft_steht_oben():
    at = _fresh_app()
    oben = at.markdown[0].value
    assert "Eine untere Schranke ist eine Zahl, unter die keine Rundreise kommt" in oben
    assert "Held-Karp-Schranke" in oben


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _ok(at)
    assert any("Ohne das Optimum" in t for t in _meldungen(at))


@pytest.mark.parametrize("zeichnung", ("tour",) + R.SPROSSEN)
@pytest.mark.parametrize("karte", ["gleich", "hand7"])
def test_jede_zeichnung(zeichnung, karte):
    at = _fresh_app()
    at.sidebar.selectbox(key="ust_familie").set_value(karte)
    at.sidebar.select_slider(key="ust_n").set_value(20)
    at.run()
    at.radio(key="ust_zeichnung").set_value(zeichnung).run()
    _ok(at)


@pytest.mark.parametrize("familie", [f for f in C.KARTENFORMEN])
@pytest.mark.parametrize("n", [20, 100])
def test_jede_kartenform(familie, n):
    at = _fresh_app()
    at.sidebar.selectbox(key="ust_familie").set_value(familie)
    at.sidebar.select_slider(key="ust_n").set_value(n)
    at.run()
    _ok(at)


def test_200_orte_ohne_vorgerechnetes_optimum_sagt_es():
    at = _fresh_app()
    at.sidebar.number_input(key="ust_seed").set_value(123456).run()
    _ok(at)
    assert _metrik(at, "In Wahrheit zu lang") == "nicht gerechnet"
    assert any("nicht gerechnet" in t for t in _meldungen(at))


def test_tour_nur_naechster_nachbar_ist_laenger():
    at = _fresh_app()
    vorher = _metrik(at, "Länge der Tour")
    at.sidebar.radio(key="ust_tour").set_value("nn").run()
    _ok(at)
    zahl = lambda s: int(s.replace(" ", ""))
    assert zahl(_metrik(at, "Länge der Tour")) > zahl(vorher)


def test_kleine_karte_sperrt_die_regler_ohne_wirkung():
    at = _fresh_app()
    at.sidebar.selectbox(key="ust_familie").set_value("hand7").run()
    _ok(at)
    assert at.sidebar.select_slider(key="ust_n").disabled
    assert at.sidebar.number_input(key="ust_seed").disabled
    assert at.select_slider(key="ust_p_n").disabled


# ---------------------------------------------------------------------------------------------------- Preise
def test_preise_handbeispiel_vier_einsbaeume_bis_zur_tour():
    at = _fresh_app()
    at.sidebar.button(key="preset_Von Hand: sieben Orte").click().run()
    _ok(at)
    assert at.radio(key="ust_p_regel_hand").value == "fest"
    schritt = next(s for s in at.slider if s.label == "Welchen 1-Baum ansehen?")
    assert schritt.max == 4 and schritt.value == 4
    assert any("Der 1-Baum ist eine Rundreise" in t for t in _meldungen(at))
    for k, wert in enumerate(("33,0", "35,0", "37,0", "38,0"), start=1):
        next(s for s in at.slider if s.label == "Welchen 1-Baum ansehen?").set_value(k).run()
        _ok(at)
        assert _metrik(at, f"Wert des {k}. 1-Baums") == wert


@pytest.mark.parametrize("karte", ["hand6", "hand7"])
@pytest.mark.parametrize("regel", C.REGELN_HAND)
def test_preise_kleine_karten_jede_regel(karte, regel):
    at = _fresh_app()
    at.sidebar.selectbox(key="ust_familie").set_value(karte).run()
    at.radio(key="ust_p_regel_hand").set_value(regel).run()
    _ok(at)


@pytest.mark.parametrize("regel", C.REGELN)
@pytest.mark.parametrize("budget", [C.BUDGET_MIN, 30, C.BUDGET_MAX])
def test_preise_regel_und_budget(regel, budget):
    at = _fresh_app()
    at.radio(key="ust_p_regel").set_value(regel)
    at.slider(key="ust_p_budget").set_value(budget)
    at.run()
    _ok(at)
    assert any(t.startswith(("**Der 1-Baum ist eine Rundreise", "**Die Preise haben die Schranke nicht gehoben",
                             "**Der Wert des Subtour-LP ist praktisch erreicht", "**Nach ")) for t in _meldungen(at))


def test_preise_budget_30_fallend_verdikt_ist_wahr():
    """Der Fall aus der Aufgabe: Mit 30 1-Bäumen hebt „fallend“ die Schranke auf der Startkarte gar nicht."""
    import ust_baum as T

    k = I.karte(C.DEFAULT_FAMILIE, C.PREISE_N_DEFAULT, C.DEFAULT_SEED)
    lauf = T.subgradient(k.d, 30, merke=True)
    gehoben = lauf.schranke > lauf.schritte_wert[0] + 1e-6
    at = _fresh_app()
    at.slider(key="ust_p_budget").set_value(30).run()
    _ok(at)
    nicht = any("Die Preise haben die Schranke nicht gehoben" in t for t in _meldungen(at))
    assert nicht is (not gehoben)


@pytest.mark.parametrize("n", C.N_WAHL)
def test_preise_jede_groesse(n):
    at = _fresh_app()
    at.select_slider(key="ust_p_n").set_value(n).run()
    _ok(at)


def test_preise_jeder_schritt_am_rand():
    at = _fresh_app()
    for ende in ("min", "max"):
        s = next(s for s in at.slider if s.label == "Welchen 1-Baum ansehen?")
        s.set_value(int(getattr(s, ende))).run()
        _ok(at)


# ---------------------------------------------------------------------------------------------------- Welche Karte
@pytest.mark.parametrize("familie", D.FAMILIEN)
@pytest.mark.parametrize("mass", ["luecke", "zertifikat"])
def test_welche_karte_jede_zelle(familie, mass):
    at = _fresh_app()
    at.selectbox(key="ust_w_familie").set_value(familie)
    at.radio(key="ust_w_mass").set_value(mass)
    for n in D.SERIEN_N:
        at.select_slider(key="ust_w_n").set_value(n).run()
        _ok(at)
        name = I.KARTEN_TEXT[familie]
        assert any(f"{name[0].upper()}{name[1:]}, n = {n}" in t for t in _meldungen(at))


# ---------------------------------------------------------------------------------------------------- Falle
def test_falle_start_warnt_dass_die_kurve_fertig_aussieht():
    at = _fresh_app()
    assert any("sieht fertig aus und ist es nicht" in t for t in _meldungen(at))


def test_falle_5000_zeigt_die_vorgerechnete_karte_und_sperrt_den_rest():
    at = _fresh_app()
    at.radio(key="ust_f_budget").set_value(5000).run()
    _ok(at)
    assert at.selectbox(key="ust_f_familie").disabled
    assert at.number_input(key="ust_f_seed").disabled
    assert any("vorgerechnete Beispielkarte" in c.value for c in at.caption)


@pytest.mark.parametrize("familie,n", [("gleich", 100), ("netz", 100), ("cluster_eng", 100), ("gleich", 200)])
def test_falle_live(familie, n):
    at = _fresh_app()
    at.selectbox(key="ust_f_familie").set_value(familie)
    at.select_slider(key="ust_f_n").set_value(n)
    at.run()
    _ok(at)


# ---------------------------------------------------------------------------------------------------- Schätzen
@pytest.mark.parametrize("familie", D.FAMILIEN)
@pytest.mark.parametrize("n", C.SCHAETZ_N)
def test_schaetzen_jede_zelle(familie, n):
    at = _fresh_app()
    at.selectbox(key="ust_s_familie").set_value(familie)
    at.select_slider(key="ust_s_n").set_value(n)
    at.run()
    _ok(at)
    assert any("Die Formel liegt" in t for t in _meldungen(at))
    assert any(r.key == "ust_s_rand" for r in at.radio) is (familie == "gleich")


@pytest.mark.parametrize("rand", C.RAENDER)
def test_schaetzen_rand(rand):
    at = _fresh_app()
    at.radio(key="ust_s_rand").set_value(rand).run()
    _ok(at)


# ---------------------------------------------------------------------------------------------------- Rahmen
def test_permalink_wird_uebernommen_und_begrenzt():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["karte"] = "netz"
    at.query_params["n"] = "9999"
    at.query_params["seed"] = "-3"
    at.query_params["tour"] = "quatsch"
    at.run()
    _ok(at)
    assert at.sidebar.selectbox(key="ust_familie").value == "netz"
    assert at.sidebar.select_slider(key="ust_n").value == 200
    assert at.sidebar.number_input(key="ust_seed").value == 0
    assert at.sidebar.radio(key="ust_tour").value == C.DEFAULT_TOUR


def test_neue_karte_aendert_den_zufalls_seed():
    at = _fresh_app()
    vorher = at.sidebar.number_input(key="ust_seed").value
    next(b for b in at.sidebar.button if "Neue Karte" in b.label).click().run()
    _ok(at)
    assert at.sidebar.number_input(key="ust_seed").value != vorher


def test_app_ruft_modul_frisch_vor_und_nach_den_hilfsimporten():
    baum = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    aufrufe, hilfsimporte = [], []
    for k in baum.body:
        if isinstance(k, ast.Expr) and isinstance(k.value, ast.Call) and getattr(k.value.func, "attr", "") == "aktualisieren":
            aufrufe.append(k.lineno)
        if isinstance(k, (ast.Import, ast.ImportFrom)):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module]
            if any(n.startswith("ust_") for n in namen):
                hilfsimporte.append(k.lineno)
    assert len(aufrufe) == 2 and hilfsimporte
    assert aufrufe[0] < min(hilfsimporte) and aufrufe[1] > max(hilfsimporte)


def test_jede_abbildung_hat_einen_schluessel_und_jede_achse_ist_gesperrt():
    text = (ROOT / "app.py").read_text(encoding="utf-8")
    zeilen = [z for z in text.splitlines() if "st.plotly_chart(" in z]
    assert zeilen and all("key=" in z for z in zeilen)
    viz = (ROOT / "ust_visualization.py").read_text(encoding="utf-8")
    assert viz.count("fixedrange=True") >= 2 * viz.count("go.Figure(") - 2
