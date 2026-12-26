"""Wie weit ist es höchstens noch? - interaktive Konzept-Demo: untere Schranken der Rundreise.
Sebastian Hanisch - Operations Research und Machine Learning

Eine untere Schranke ist eine Zahl, unter die keine Rundreise kommt. Die Demo rechnet sechs davon auf erfundenen Karten,
von der Zuordnung bis zur Held-Karp-Schranke, und zeigt, was jede über eine gefundene Tour sagen kann.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden

import numpy as np
import streamlit as st

import ust_baum as T
import ust_constants as C
import ust_daten as D
import ust_evaluation as ev
import ust_instanz as I
import ust_loeser as L
import ust_schaetzung as E
import ust_schranken as R
import ust_visualization as V
from ust_layout import dunkles_design, kopf_css
from ust_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wie weit ist es höchstens noch? – Sebastian Hanisch", layout="wide")


# --------------------------------------------------------------------------------------------------- Rechnungen (zwischengespeichert)
@st.cache_data(show_spinner=False, max_entries=30)
def _leiter(familie, n, seed):
    return R.leiter(I.karte(familie, n, seed).d)


@st.cache_data(show_spinner=False, max_entries=60)
def _tour(familie, n, seed, art):
    d = I.karte(familie, n, seed).d
    tour = R.tour_lokal(d) if art == "lokal" else R.tour_nn(d)
    return tour, R.laenge(d, tour)


@st.cache_data(show_spinner=False, max_entries=60)
def _optimum(familie, n, seed):
    """(Länge der kürzesten Tour oder None, Herkunft)."""
    if not I.ist_hand(familie):
        bekannt = D.bekanntes_optimum(familie, n, seed)
        if bekannt is not None:
            return bekannt, "vorgerechnet"
        if n > C.OPTIMUM_LIVE_BIS:
            return None, "zu_gross"
    loesung = R.optimum(I.karte(familie, n, seed).d)
    if loesung.bewiesen:
        return loesung.wert, "eben bewiesen"
    return None, "zeitlimit"


@st.cache_data(show_spinner=False, max_entries=30)
def _lp_wert(familie, n, seed):
    return float(L.subtour_lp(I.karte(familie, n, seed).d).wert)


@st.cache_data(show_spinner=False, max_entries=12)
def _preise(familie, n, seed, regel, budget):
    """Ein Lauf des Subgradienten mit allen Preisen je Schritt."""
    d = I.karte(familie, n, seed).d
    obere = _tour(familie, n, seed, "lokal")[1]
    lauf = T.subgradient(d, budget, regel, obere=obere, merke=True)
    pis = np.array(lauf.schritte_pi, dtype=np.float64)
    werte = np.array(lauf.schritte_wert, dtype=np.float64)
    return {
        "werte": werte, "pis": pis, "verlauf": np.array(lauf.verlauf, dtype=np.float64), "schranke": lauf.schranke,
        "bester_pi": lauf.pi, "tour": lauf.tour is not None, "baeume": lauf.benutzt, "lp": _lp_wert(familie, n, seed),
    }


@st.cache_data(show_spinner=False, max_entries=12)
def _falle_live(familie, n, seed, budget):
    d = I.karte(familie, n, seed).d
    lp = _lp_wert(familie, n, seed)
    obere = _tour(familie, n, seed, "lokal")[1]
    kurven, ende, halb = {}, {}, {}
    for name in R.KURVEN:
        v = R.kurve(d, name, budget, obere).verlauf
        kurven[name] = [[i + 1, float(v[i])] for i in range(len(v)) if i < 50 or i % 5 == 4 or i == len(v) - 1]
        ende[name] = float(v[-1])
        halb[name] = float(v[len(v) // 2 - 1])
    return {"subtour_lp": lp, "kurven": kurven, "ende": ende, "halb": halb}


# --------------------------------------------------------------------------------------------------- Kopf
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📏 Wie weit ist es höchstens noch?")

_g = D.schranken_statistik("gleich", 200, "zertifikat")
_zellen = [D.schranken_statistik(f, n)["werte"]["subtour_lp"] for f in D.FAMILIEN for n in D.SERIEN_N]
_eng_fallend = D.regel_statistik("cluster_eng", 200, "fallend")["mittel"]
_eng_polyak = D.regel_statistik("cluster_eng", 200, "polyak")["mittel"]

st.markdown(
    f"""
**Eine untere Schranke ist eine Zahl, unter die keine Rundreise kommt. Liegt die eigene Tour nur wenig darüber, weiß man, dass sie fast die kürzeste ist, ohne die kürzeste zu kennen.** Einfache Schranken sind dafür grob: Bei 200 gleichverteilten Orten sagt der Spannbaum nur „höchstens {ev.zahl(_g['werte']['spannbaum'][0], 0)} % zu lang“, in Wahrheit sind es {ev.prozent(_g['werte']['wahr'][0])}. Die **Held-Karp-Schranke** ist fast scharf: „höchstens {ev.prozent(_g['werte']['subtour_lp'][0])}“ (Mittel über {_g['m']} erfundene Karten, Hin- und Rückweg gleich lang).

Ihr Wert lag in allen 20 Messzellen (5 Kartenformen mit 20, 50, 100 und 200 Orten) im Mittel höchstens {ev.fein(max(z[0] for z in _zellen))} unter der kürzesten Tour, im schlechtesten Einzelfall {ev.fein(max(z[1] for z in _zellen))}. Wie schnell man ihn mit sogenannten 1-Bäumen erreicht, hängt an der Schrittregel: Auf engen Haufen mit 200 Orten fehlen nach 1000 1-Bäumen im Mittel {ev.fein(_eng_fallend)} (fallende Schritte) oder {ev.fein(_eng_polyak)} (Polyak-Regel); auf gleichverteilten Orten fehlt bei beiden im Mittel weniger als 0,01 %.

Weiter unten: Experimente zu den **Preisen je Ort**, zur Frage, **welche Karte welche Schranke schwach macht**, und zu einer **Kurve, die fertig aussieht**; dazu der Reiter **📏 Tourlänge schätzen**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rundreise-untere-schranke-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Gesucht ist die kürzeste **Rundreise**: ein Weg, der jeden Ort besucht und zum Start zurückkehrt. Eine gute Tour findet man schnell, die kürzeste kennt man meistens nicht. Eine **untere Schranke** ist eine Zahl, unter die keine Rundreise kommt.

Liegt die eigene Tour nur knapp über der Schranke, ist sie höchstens so viel zu lang, ohne dass man die kürzeste kennt. Die Schranke entsteht aus einer leichteren Aufgabe, die nie mehr kostet als die Rundreise. Die Demo stellt sechs solche Aufgaben nebeneinander, von der Zuordnung bis zur feinen **Held-Karp-Schranke**.

Welche der einfachen Schranken genauer ist, hängt an der Karte; wie nah die Preise an die Held-Karp-Schranke kommen, an der Regel für ihre Schritte. Alle Karten sind erfunden, Hin- und Rückweg sind gleich lang; die Aussagen gelten nur dafür.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/rundreise-untere-schranke-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert eine untere Schranke", expanded=True):
    st.markdown(
        """
Gesucht ist die kürzeste **Rundreise**: Sie besucht jeden Ort genau einmal und kommt zum Start zurück. Eine gefundene Tour kennt man; die kürzeste meistens nicht. Der Trick: Man löst eine **leichtere Aufgabe**, deren Ergebnis nie länger sein kann als die kürzeste Rundreise. Das ist die untere Schranke. Ist die Tour 105 lang und die Schranke 100, dann ist die Tour **höchstens 5 % zu lang**. Dieser Satz heißt hier **Zertifikat**.

| Schranke | Die leichtere Aufgabe | Warum sie nie zu hoch ist |
|---|---|---|
| **Zuordnung** | Jeder Ort bekommt genau einen Nachfolger und ist selbst genau einmal Nachfolger. Es dürfen viele kleine Kreise entstehen, auch „hin und zurück“. | Jede Rundreise ist eine solche Zuordnung. |
| **Spannbaum** | Alle Orte mit möglichst wenig Strecke verbinden, ohne Kreis. | Eine Rundreise ohne eine ihrer Kanten ist ein Spannbaum. |
| **1-Baum** | Spannbaum ohne einen Sonderort, dazu dessen zwei kürzeste Kanten. | Jede Rundreise ist ein 1-Baum, in dem jeder Ort genau zwei Kanten hat (**Grad 2**). |
| **1-Baum mit Preisen** | Jeder Ort bekommt einen Preis, der auf alle seine Kanten kommt. Orte mit zu vielen Kanten werden teurer, Orte mit zu wenigen billiger. | Jede Rundreise wird um genau das Doppelte aller Preise teurer, das zieht man wieder ab. |
| **Grad-LP** | Jeder Ort braucht zwei Kanten; man darf auch halbe Kanten nehmen (LP = lineares Programm). | Jede Rundreise erfüllt diese Regel. |
| **Subtour-LP** | Zusätzlich: Jede Gruppe von Orten muss mindestens zweimal mit dem Rest verbunden sein. | Jede Rundreise erfüllt auch das. Der beste Wert über alle Preise ist nach der Literatur derselbe: die **Held-Karp-Schranke**. |

Die Tour zum Prüfen baut die Demo so: **nächster Nachbar** (immer zum nächsten noch nicht besuchten Ort), danach auf Wunsch **2-opt** (zwei Kanten tauschen, wenn das kürzer ist) und **Or-opt** (ein kurzes Stück an eine andere Stelle setzen).

„Held-Karp“ heißt in der Literatur zweierlei: diese Schranke (1970) und ein exaktes Verfahren mit dynamischer Programmierung (1962). Hier ist immer die Schranke gemeint.
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    familie = st.selectbox("Kartenform", C.KARTENFORMEN, key="ust_familie", format_func=I.KARTEN_TEXT.get,
                           help="Wie die Orte liegen. Die beiden kleinen Karten sind zum Nachrechnen von Hand.")
    hand = I.ist_hand(familie)
    n = st.select_slider("Zahl der Orte", options=list(C.N_WAHL), key="ust_n", disabled=hand,
                         help="Bei den kleinen Karten ist die Zahl fest.")
    seed = st.number_input("Zufalls-Seed der Karte", *bounds("ust_seed"), key="ust_seed", step=1, disabled=hand,
                           help="Gleicher Zufalls-Seed, gleiche Karte. Bei den kleinen Karten ohne Wirkung.")
    tourart = st.radio("Tour, die geprüft wird", C.TOUREN, key="ust_tour", format_func=C.TOUR_TEXT.get)
    st.button("🎲 Neue Karte generieren", width="stretch", on_click=randomize_seed, disabled=hand)

n, seed = int(n), int(seed)
sync_query_params({"ust_familie": familie, "ust_n": n, "ust_seed": seed, "ust_tour": tourart})

karte = I.karte(familie, n, seed)
karten_name = I.KARTEN_TEXT[familie] if hand else f"{I.KARTEN_TEXT[familie]}, {karte.n} Orte, Zufalls-Seed {seed}"

# --------------------------------------------------------------------------------------------------- Hauptansicht
st.markdown("## 🎯 Die Leiter der Schranken")
st.caption(f"Karte: {karten_name}. Alle Längen in Karteneinheiten, Abstände aufgerundete Luftlinie.")

with st.spinner("Schranken werden gerechnet (rund 1 s bei 200 Orten) ..."):
    leiter = _leiter(familie, n, seed)
    tour, tourlaenge = _tour(familie, n, seed, tourart)
with st.spinner("Kürzeste Tour wird bewiesen (Zeitgrenze des Lösers 5 s; bei 200 Orten nur vorgerechnet) ..."):
    optimum, herkunft = _optimum(familie, n, seed)

hk = leiter.werte["subtour_lp"]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Länge der Tour", ev.laenge_text(tourlaenge))
m2.metric("Held-Karp-Schranke", ev.wert_text(hk, hand))
m3.metric("Höchstens so viel zu lang", ev.fein(R.zertifikat(tourlaenge, hk)))
if optimum is None:
    m4.metric("In Wahrheit zu lang", "nicht gerechnet")
else:
    m4.metric("In Wahrheit zu lang", ev.fein(100.0 * (tourlaenge - optimum) / optimum))

if herkunft == "zu_gross":
    st.caption("Die kürzeste Tour wird nur bis 100 Orte beim Klick gesucht; für diese Karte ist sie nicht vorgerechnet. Das Zertifikat gilt trotzdem.")
elif herkunft == "zeitlimit":
    st.caption("Der Löser konnte die kürzeste Tour in seiner Zeitgrenze von 5 s nicht beweisen. Das Zertifikat gilt trotzdem.")

zeichnung = st.radio("Auf der Karte zeigen", ("tour",) + R.SPROSSEN, key="ust_zeichnung", horizontal=True,
                     format_func=lambda s: "nur die Tour" if s == "tour" else R.SPROSSEN_TEXT[s].replace(" (Held-Karp-Schranke)", ""))
links, rechts = st.columns([1, 1])
with links:
    st.plotly_chart(V.karte_figur(karte, tour, leiter, zeichnung), width="stretch", key="karte_chart")
    if zeichnung == "tour":
        st.caption(f"Die geprüfte Tour ({C.TOUR_TEXT[tourart]}).")
    elif zeichnung == "zuordnung":
        zweier = sum(len(k) == 2 for k in leiter.zuordnung_kreise)
        st.caption(f"Die billigste Zuordnung zerfällt hier in {len(leiter.zuordnung_kreise)} Kreise, davon {zweier} „hin und zurück“ (rot).")
    elif zeichnung == "spannbaum":
        st.caption(f"Der kürzeste Spannbaum: {karte.n - 1} Kanten, kein Kreis.")
    elif zeichnung in ("einsbaum", "preise"):
        baum = leiter.einsbaum if zeichnung == "einsbaum" else leiter.preise_baum
        falsch = int((baum.grad != 2).sum())
        wann = "ohne Preise" if zeichnung == "einsbaum" else "mit den besten gefundenen Preisen (1000 1-Bäume, fallende Schritte)"
        st.caption(f"Der 1-Baum {wann}: {falsch} Orte haben nicht den Grad 2." + (" Er ist eine Rundreise." if falsch == 0 else ""))
    else:
        kanten = leiter.grad_kanten if zeichnung == "grad_lp" else leiter.subtour_kanten
        teil = sum(v <= 0.999 for _, _, v in kanten)
        extra = "" if zeichnung == "grad_lp" else f" Dafür wurden {leiter.subtour_mengen} Gruppen-Bedingungen nachgeladen."
        st.caption(f"Die Lösung des LP benutzt {len(kanten) - teil} ganze und {teil} anteilige Kanten (rot gepunktet).{extra}")
with rechts:
    st.plotly_chart(V.leiter_figur(leiter.werte, tourlaenge, optimum), width="stretch", key="leiter_chart")
    zeilen = ["| Schranke | Wert | Tour höchstens zu lang | Schranke unter der kürzesten Tour |", "|---|---|---|---|"]
    for s in R.SPROSSEN:
        w = leiter.werte[s]
        unter = "unbekannt" if optimum is None else ev.fein(R.luecke(w, optimum))
        zeilen.append(f"| {R.SPROSSEN_TEXT[s]} | {ev.wert_text(w, hand)} | {ev.fein(R.zertifikat(tourlaenge, w))} | {unter} |")
    st.markdown("\n".join(zeilen))
    if optimum is not None:
        st.caption(f"Kürzeste Tour dieser Karte: {ev.laenge_text(optimum)} ({herkunft}).")

st.markdown("## ❓ Kernfrage: Wie weit ist diese Tour höchstens von der kürzesten entfernt?")
art, text = ev.verdict_zertifikat(tourlaenge, hk, leiter.werte["spannbaum"], optimum)
getattr(st, art)(text)

st.markdown("---")

tab_schranken, tab_schaetzen = st.tabs(["🔬 Schranken untersuchen", "📏 Tourlänge schätzen"])

with tab_schranken:
    # ----------------------------------------------------------------------------------------------- Experiment: Preise
    st.subheader("🔬 Experiment: Ein Preis je Ort")
    st.markdown(
        "Im 1-Baum haben manche Orte drei oder mehr Kanten, andere nur eine. Eine Rundreise braucht überall genau zwei. "
        "Darum bekommt jeder Ort einen **Preis**: zu viele Kanten machen ihn teurer, zu wenige billiger. Dann wird der 1-Baum neu "
        "gebaut, und so weiter. Jeder dieser 1-Bäume gibt eine gültige Schranke; gemerkt wird die höchste. Das Verfahren heißt "
        "**Subgradientenverfahren**. Wie groß die Preisänderung je Schritt ist, legt die **Schrittregel** fest."
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        p_n = st.select_slider("Orte in diesem Experiment", options=list(C.N_WAHL), value=C.PREISE_N_DEFAULT, key="ust_p_n",
                               disabled=hand, help="Kartenform und Zufalls-Seed wie in der Seitenleiste.")
    with c2:
        regeln = C.REGELN_HAND if hand else C.REGELN
        regel = st.radio("Schrittregel", regeln, key="ust_p_regel_hand" if hand else "ust_p_regel", format_func=C.REGEL_TEXT.get,
                         help="Fallende Schritte: groß am Anfang, gegen Ende winzig, abhängig von der Zahl der 1-Bäume. "
                              "Polyak: Schritt nach dem Abstand zur Länge einer bekannten Tour. Fester Schritt: immer genau 1.")
    with c3:
        budget = st.slider("Zahl der 1-Bäume (Budget)", C.BUDGET_MIN, C.BUDGET_MAX, C.BUDGET_DEFAULT, step=10, key="ust_p_budget")

    p_karte = I.karte(familie, int(p_n), seed)
    with st.spinner("Preise werden gerechnet (rund 1 s) ..."):
        p = _preise(familie, p_karte.n if hand else int(p_n), 0 if hand else seed, regel, int(budget))
    anzahl = int(p["baeume"])
    bester_schritt = int(np.argmax(p["werte"])) + 1
    if anzahl > 1:
        schritt = st.slider("Welchen 1-Baum ansehen?", 1, anzahl, bester_schritt,
                            key=f"ust_p_schritt_{familie}_{p_karte.n}_{p_karte.seed}_{regel}_{budget}",
                            help="1 = ohne Preise. Voreingestellt ist der 1-Baum mit der höchsten Schranke.")
    else:
        schritt = 1
    pi = p["pis"][schritt - 1]
    baum = T.einsbaum(p_karte.d, pi)
    bis_hier = float(np.max(p["werte"][:schritt]))
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"Wert des {schritt}. 1-Baums", ev.wert_text(baum.schranke, hand))
    k2.metric("Beste Schranke bis hier", ev.wert_text(bis_hier, hand))
    k3.metric("Orte ohne Grad 2", int((baum.grad != 2).sum()))
    k4.metric("Beste bis hier unter dem Subtour-LP", ev.fein(100.0 * (p["lp"] - bis_hier) / p["lp"]))
    li, re_ = st.columns([1, 1])
    with li:
        st.plotly_chart(V.preise_karte(p_karte, baum, pi), width="stretch", key="preise_karte_chart")
        st.caption("Blau: nur eine Kante. Grau: zwei Kanten, so soll es sein. Rot: drei oder mehr. Je größer der Punkt, desto höher der Preis des Ortes.")
    with re_:
        st.plotly_chart(V.preise_kurve(p["werte"], p["verlauf"], p["lp"], schritt), width="stretch", key="preise_kurve_chart")
    if hand:
        zeilen = ["| Ort | " + " | ".join(I.NAMEN[: p_karte.n]) + " |", "|---|" + "---|" * p_karte.n,
                  "| Preis | " + " | ".join(ev.zahl(float(v), 1) for v in pi) + " |",
                  "| Grad | " + " | ".join(str(int(g)) for g in baum.grad) + " |"]
        st.markdown("\n".join(zeilen))
    bester_baum = T.einsbaum(p_karte.d, p["bester_pi"])
    art, text = ev.verdict_preise(p["tour"], float(p["werte"][0]), float(p["schranke"]), p["lp"],
                                  int((bester_baum.grad != 2).sum()), anzahl)
    getattr(st, art)(text)
    b30 = D.budget30()
    st.caption(
        "Bei den fallenden Schritten hängt die Schrittweite am Budget: Ein kurzer Lauf ist nicht der Anfang eines langen. "
        f"Gemessen auf {sum(v[1] for v in b30.values())} Karten mit 50 Orten: Mit nur 30 1-Bäumen hob diese Regel die Schranke auf "
        f"{sum(v[0] for v in b30.values())} Karten gar nicht."
    )

    st.markdown("---")

    # ----------------------------------------------------------------------------------------------- Experiment: welche Karte
    st.subheader("🔬 Experiment: Welche Karte macht welche Schranke schwach?")
    st.caption("Vorgerechnet: je Kartenform und Größe 20 Karten (bei 200 Orten 10). Gezählt werden nur Karten, deren kürzeste Tour bewiesen ist.")
    c1, c2, c3 = st.columns(3)
    with c1:
        w_fam = st.selectbox("Kartenform", D.FAMILIEN, index=D.FAMILIEN.index(C.KARTE_FAMILIE_DEFAULT), key="ust_w_familie",
                             format_func=I.KARTEN_TEXT.get)
    with c2:
        w_n = st.select_slider("Orte", options=list(D.SERIEN_N), value=C.KARTE_N_DEFAULT, key="ust_w_n")
    with c3:
        mass = st.radio("Maß", ("luecke", "zertifikat"), key="ust_w_mass", format_func=C.MASS_TEXT.get,
                        help="Lücke: wie weit die Schranke unter der kürzesten Tour liegt. Zertifikat: was man damit über eine "
                             "Tour aus nächstem Nachbarn mit 2-opt und Or-opt sagen kann.")
    stat = D.schranken_statistik(w_fam, int(w_n), mass)
    st.plotly_chart(V.karten_balken(stat, mass), width="stretch", key="karten_chart")
    zeilen = ["| Schranke | Mittel | größter Wert |", "|---|---|---|"]
    for s in R.SPROSSEN:
        zeilen.append(f"| {R.SPROSSEN_TEXT[s]} | {ev.fein(stat['werte'][s][0])} | {ev.fein(stat['werte'][s][1])} |")
    if mass == "zertifikat":
        zeilen.append(f"| in Wahrheit (Tour gegen kürzeste Tour) | {ev.fein(stat['werte']['wahr'][0])} | {ev.fein(stat['werte']['wahr'][1])} |")
    st.markdown("\n".join(zeilen))
    st.caption(f"{stat['m']} Karten. „1-Baum mit Preisen“: fallende Schritte, 1000 1-Bäume.")
    k_mst, k_zu, m_w = D.staerker(w_fam, int(w_n))
    art, text = ev.verdict_karte(I.KARTEN_TEXT[w_fam], int(w_n), stat["werte"]["zuordnung"][0], stat["werte"]["spannbaum"][0],
                                 stat["werte"]["subtour_lp"][0], k_mst, k_zu, m_w, mass)
    getattr(st, art)(text)

    st.markdown("---")

    # ----------------------------------------------------------------------------------------------- Experiment: Falle
    st.subheader("🔬 Experiment: Die Kurve sieht fertig aus")
    st.markdown(
        "Drei Schrittregeln rechnen auf derselben Karte. Alle drei geben **gültige** Schranken, und für alle drei ist das Ziel "
        "derselbe Wert: der des Subtour-LP. Wie nah sie in ihrem Budget kommen, ist eine andere Frage. Eine Kurve, die kaum noch "
        "steigt, muss nicht am Ziel sein."
    )
    vorein = D.falle_seed()
    c1, c2, c3, c4 = st.columns(4)
    with c4:
        f_budget = st.radio("1-Bäume", C.FALLE_BUDGETS, key="ust_f_budget", horizontal=True,
                            help="5000 gibt es nur vorgerechnet, für die Beispielkarte.")
    lang = f_budget == 5000
    with c1:
        f_fam = st.selectbox("Kartenform", C.FALLE_FAMILIEN, key="ust_f_familie", format_func=I.KARTEN_TEXT.get, disabled=lang)
    with c2:
        f_n = st.select_slider("Orte", options=list(C.FALLE_N), value=200, key="ust_f_n", disabled=lang)
    with c3:
        f_seed = st.number_input("Zufalls-Seed", 0, C.SEED_MAX, vorein, step=1, key="ust_f_seed", disabled=lang)
    if lang:
        f_fam_z, f_n_z, f_seed_z = "cluster_eng", 200, vorein
        daten = D.falle_karte(5000)
        st.caption(f"Bei 5000 wird immer die vorgerechnete Beispielkarte gezeigt: enge Haufen, 200 Orte, Zufalls-Seed {vorein}.")
    else:
        f_fam_z, f_n_z, f_seed_z = f_fam, int(f_n), int(f_seed)
        if (f_fam_z, f_n_z, f_seed_z) == ("cluster_eng", 200, vorein):
            daten = D.falle_karte(1000)
            st.caption("Die Beispielkarte ist vorgerechnet.")
        else:
            with st.spinner("Drei Läufe mit je 1000 1-Bäumen (rund 3 s) ..."):
                daten = _falle_live(f_fam_z, f_n_z, f_seed_z, 1000)
    lp_f = daten["subtour_lp"]
    st.plotly_chart(V.falle_figur(daten["kurven"], lp_f), width="stretch", key="falle_chart")
    abst = {k: 100.0 * (lp_f - daten["ende"][k]) / lp_f for k in R.KURVEN}
    gew = {k: 100.0 * (daten["ende"][k] - daten["halb"][k]) / lp_f for k in R.KURVEN}
    art, text = ev.verdict_falle(abst, gew, R.KURVEN_TEXT)
    getattr(st, art)(text)

    zeilen = ["| Karten (nach 1000 1-Bäumen: Mittel unter dem Subtour-LP, in Klammern der größte Wert) | "
              + " | ".join(R.KURVEN_TEXT[k] for k in R.KURVEN) + " |", "|---|---|---|---|"]
    for fam, nn_ in (("gleich", 100), ("gleich", 200), ("gitter", 200), ("cluster_eng", 50), ("cluster_eng", 100),
                     ("cluster_eng", 200), ("netz", 200)):
        zellen = []
        for k in R.KURVEN:
            s = D.regel_statistik(fam, nn_, k)
            zellen.append(f"{ev.prozent(s['mittel'], 2)} ({ev.prozent(s['max'], 2)})")
        m_z = D.regel_statistik(fam, nn_, "fallend")["m"]
        zeilen.append(f"| {I.KARTEN_TEXT[fam]}, {nn_} Orte ({m_z} Karten) | " + " | ".join(zellen) + " |")
    st.markdown("\n".join(zeilen))
    st.markdown("**Mehr Schritte** (dieselben Karten mit engen Haufen und 200 Orten, Mittel unter dem Subtour-LP):")
    zeilen = ["| Schrittregel | nach 1000 | nach 2000 | nach 5000 |", "|---|---|---|---|"]
    for k in R.KURVEN:
        s = D.lang_statistik(k)
        zeilen.append(f"| {R.KURVEN_TEXT[k]} | " + " | ".join(ev.fein(v[0]) for v in s) + " |")
    st.markdown("\n".join(zeilen))
    st.caption("In dieser Tabelle laufen alle drei mit dem Budget 5000; die Spalten 1000 und 2000 sind Zwischenstände. "
               "Bei den fallenden Schritten ist der Zwischenstand deshalb schlechter als ein eigener kurzer Lauf. "
               "Warum die engen Haufen so schwer sind, wurde nicht untersucht.")

with tab_schaetzen:
    st.subheader("📏 Tourlänge schätzen")
    st.markdown(
        "Für gleichverteilte Orte gibt es eine Faustformel: **Länge ≈ 0,7124 · √(Zahl der Orte · Fläche)**. Sie ist der Grenzwert "
        "für sehr viele Orte; die Zahl 0,7124 stammt aus Simulationen und ist nicht bewiesen. **Eine Schätzung ist keine Schranke:** "
        "Sie darf auch über der kürzesten Tour liegen. Auf dem **Torus** klebt man die Ränder des Feldes zusammen: Wer rechts "
        "hinausläuft, kommt links wieder herein. So gibt es keinen Rand."
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        s_n = st.select_slider("Orte", options=list(C.SCHAETZ_N), value=C.SCHAETZ_N_DEFAULT, key="ust_s_n")
    with c2:
        s_fam = st.selectbox("Kartenform", D.FAMILIEN, key="ust_s_familie", format_func=I.KARTEN_TEXT.get)
    with c3:
        if s_fam == "gleich":
            rand = st.radio("Rand", C.RAENDER, key="ust_s_rand", format_func=C.RAND_TEXT.get, horizontal=True)
        else:
            rand = "quadrat"
            st.caption("Den Torus gibt es nur für gleichverteilte Orte.")
    sch = D.schaetzung(s_fam, int(s_n), rand)
    st.plotly_chart(V.schaetzung_figur(sch["paare"], sch["formel"], int(s_n)), width="stretch", key="schaetz_chart")
    st.caption(f"Ein Punkt je Karte: die bewiesene kürzeste Tour. Linie: die Formel ({ev.laenge_text(sch['formel'])}), für die Fläche des ganzen Feldes. "
               "Rot: Dort liegt die Formel über der kürzesten Tour. Vorgerechnet.")
    art, text = ev.verdict_schaetzung(sch["abweichung_mittel"], sch["abweichung_je_karte"], sch["darueber"], sch["m"])
    getattr(st, art)(text)
    if s_fam != "gleich":
        st.caption("Die Formel gilt für gleichverteilte Orte. Hier sind die Orte anders verteilt; die Fläche ist trotzdem das ganze Feld.")

st.markdown("---")

# --------------------------------------------------------------------------------------------------- Grenzen
st.subheader("🚧 Wo die Annahmen enden")
st.markdown("**1. Der 1-Baum muss über alle Kanten gerechnet werden.** Wer aus Zeitgründen nur die Kanten zu den 5 nächsten Orten "
            "erlaubt, bekommt eine Zahl, die **über** der kürzesten Tour liegen kann. Das ist dann keine Schranke. Gemessen bei 100 Orten, "
            "fallende Schritte, 300 1-Bäume:")
zeilen = ["| Kartenform (je 20 Karten) | Liste zerfällt, kein 1-Baum möglich | gerechnet | davon über der kürzesten Tour | höchstens darüber |",
          "|---|---|---|---|---|"]
for fam in D.FAMILIEN:
    s = D.liste_statistik(fam)
    drueber = ev.fein(s["max_darueber"]) if s["darueber"] else "–"
    zeilen.append(f"| {I.KARTEN_TEXT[fam]} | {s['zerfaellt']} | {s['gerechnet']} | {s['darueber']} | {drueber} |")
st.markdown("\n".join(zeilen))
st.markdown("Wie weit darüber, hängt auch an den Schritten; die Zahlen gelten für diese Einstellung.")

_h6 = I.karte("hand6", 6, 0)
_h6_lp = _lp_wert("hand6", 6, 0)
_h6_opt = _optimum("hand6", 6, 0)[0]
_beweis = [D.lp_beweist("gleich", m) for m in D.SERIEN_N]
st.markdown(
    f"**2. Die Schranke lässt eine Lücke.** Auf der Karte mit sechs Orten (Preset „Eine Lücke bleibt“) ist der Wert des Subtour-LP "
    f"{ev.zahl(_h6_lp, 0)}, die kürzeste Tour {_h6_opt}. Kein Preis kommt darüber. Bei gleichverteilten Orten war das aufgerundete "
    f"Subtour-LP so groß wie die kürzeste Tour bei 20 Orten auf {_beweis[0][0]} von {_beweis[0][1]} Karten, bei 50 auf "
    f"{_beweis[1][0]} von {_beweis[1][1]}, bei 100 auf {_beweis[2][0]} von {_beweis[2][1]}, bei 200 auf {_beweis[3][0]} von "
    f"{_beweis[3][1]}. Wo die Lücke bleibt, braucht ein Beweis mehr als diese Schranke; darum geht es im Stück „Das Optimum beweisen“."
)
st.markdown(
    "**3. Hin- und Rückweg sind hier gleich lang.** Spannbaum und 1-Baum setzen das voraus. Was bei Einbahnstraßen anders ist, "
    "behandelt das Stück „Einbahnstraßen“ derselben Reihe."
)
st.markdown(
    "Verwandte Demos: Fehlende Ungleichungen über die Gruppen-Bedingungen hinaus zeigt "
    "[Rundreise-Polytop](https://sebastianhanisch-rundreise-polytop-demo.streamlit.app/); Zuordnung gegen Rundreise als Frage der "
    "Rechenzeit zeigt [Zuordnung gegen Rundreise](https://sebastianhanisch-zuordnung-vs-rundreise-demo.streamlit.app/); wie man den "
    "kürzesten Spannbaum baut, zeigt [Kruskal](https://sebastianhanisch-kruskal-demo.streamlit.app/)."
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen**

* Erfundene Karten, Abstände als aufgerundete Luftlinie (ganze Zahlen), Hin- und Rückweg gleich lang.
* Der Wert „1-Baum mit allen Preisen am besten gewählt“ ist gleich dem Wert des Subtour-LP (Satz von Held und Karp, Quelle unter „📐 Mathematische Formulierung“); nachgemessen ist, dass kein Lauf darüber kam und viele ihn erreichten.

**Grenzen**

* Gemessen bis 200 Orte; bei 200 Orten je Kartenform höchstens 10 Karten.
* Die Schrittregeln sind mit 1000 1-Bäumen auf eigenen Karten abgestimmt, nur für 100 und 200 Orte. Andere Regeln aus der Literatur sind nicht gebaut.
* Die Prozentzahlen gelten für diese Kartenformen. Auf anderen Instanzen können alle Schranken weiter daneben liegen.

**Bekannte Probleme und Unsicherheiten**

* Die kürzeste Tour wird nur bis 100 Orte beim Klick gesucht; der Löser bricht nach 5 s ab (die Suche nach einer Starttour davor zählt nicht mit). Ob der Beweis rechtzeitig gelingt, hängt am Rechner.
* Die exakten Werte kommen von HiGHS (ein gemischt-ganzzahliger Löser). Mit einem zweiten Verfahren nachgerechnet sind alle vorgerechneten Karten mit 20 Orten und eine Stichprobe mit 50 und 100 Orten, keine mit 200.
* HiGHS kann während der Suche keine Bedingungen aufnehmen: Nach jeder Runde neuer Gruppen-Bedingungen beginnt die Suche von vorn.
* Nur an erfundenen Beispielen geprüft. Keine Beratung.

Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wurde mit automatischen Tests und in Stichproben.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rundreise-untere-schranke-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $n$ Orte und Abstände $d_{ij} = d_{ji} \ge 0$. Gesucht ist die Länge $L^*$ der kürzesten Rundreise; jede Methode liefert eine Zahl, die höchstens so groß ist wie $L^*$ (eine untere Schranke). Das lineare Programm darf jeder Kante einen Anteil zwischen 0 und 1 geben.

| Symbol | Bedeutung |
|---|---|
| $d_{ij}$ | Abstand zwischen Ort $i$ und Ort $j$ (aufgerundete Luftlinie) |
| $L^*$ | Länge der kürzesten Rundreise |
| $S$ | bei $\delta(S)$ eine Gruppe von Orten; im Satz zum Zertifikat dagegen der Wert einer Schranke |
| $V$ | Menge aller Orte |
| $x_{ij}$, $x_e$ | Anteil, mit dem die Kante $e = \{i,j\}$ zwischen $i$ und $j$ benutzt wird (1 = benutzt, 0 = nicht benutzt) |
| $\delta(i)$, $\delta(S)$ | Kanten am Ort $i$ bzw. Kanten, die die Gruppe $S$ verlassen |
| $\pi_i$ | Preis des Ortes $i$ |
| $T$, $\deg_T(i)$ | ein 1-Baum bzw. die Zahl seiner Kanten am Ort $i$ |
| $L(\pi)$ | Wert des billigsten 1-Baums mit den Preisen $\pi$, abzüglich $2\sum_i \pi_i$ (eine untere Schranke) |
| $g_i$, $\bar g$ | Abweichung des Grades vom Sollwert 2 bzw. die geglättete Richtung des Schritts |
| $t_k$, $K$ | Schrittweite im $k$-ten Schritt bzw. Zahl der 1-Bäume (Budget) |
| $w_0$, $U$, $\lambda$ | Wert des 1-Baums ohne Preise; Länge einer bekannten Tour; Faktor der Polyak-Regel |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/rundreise-untere-schranke-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Subtour-LP** (Dantzig-Fulkerson-Johnson ohne Ganzzahligkeit):
"""
    )
    st.markdown(r"$$\min \sum_{i<j} d_{ij}\,x_{ij}$$")
    st.markdown(r"$$\sum_{e \in \delta(i)} x_e = 2 \quad \text{für jeden Ort } i$$")
    st.markdown(r"$$\sum_{e \in \delta(S)} x_e \ge 2 \quad \text{für jede Gruppe } S \text{ mit } \emptyset \ne S \ne V$$")
    st.markdown(r"$$0 \le x_e \le 1$$")
    st.markdown(
        r"""
Das **Grad-LP** lässt die zweite Zeile (Gruppen) weg. Die **Zuordnung** ist hier dasselbe wie das Grad-LP mit $0 \le x_e \le 2$. Die Gruppen-Bedingungen werden nachgeladen: Das LP lösen, eine verletzte Gruppe mit einem kleinsten Schnitt (Stoer-Wagner) suchen, wiederholen.

**1-Baum mit Preisen.** Ein 1-Baum ist ein Spannbaum auf allen Orten außer einem Sonderort, dazu zwei Kanten am Sonderort. Mit den Kantenkosten $d_{ij} + \pi_i + \pi_j$ kostet jede Rundreise genau $2\sum_i \pi_i$ mehr. Darum gilt für jedes $\pi$:
"""
    )
    st.markdown(r"$$L(\pi) = \min_{T \text{ 1-Baum}} \sum_{ij \in T} \left(d_{ij} + \pi_i + \pi_j\right) - 2 \sum_i \pi_i \;\le\; L^*$$")
    st.markdown(r"Die **Held-Karp-Schranke** ist $\max_\pi L(\pi)$. Das **Subgradientenverfahren** setzt in jedem Schritt")
    st.markdown(r"$$\pi_i \leftarrow \pi_i + t_k \,\bar g_i, \qquad g_i = \deg_T(i) - 2, \qquad \bar g = 0{,}7\,g + 0{,}3\,g_{\text{alt}}$$")
    st.markdown(r"Fallende Schritte, mit $w_0$ = Wert ohne Preise und $K$ = Budget:")
    st.markdown(r"$$t_k = 5 \cdot \frac{w_0}{n} \cdot \left(1 - \frac{k}{K}\right)^2$$")
    st.markdown(r"Polyak-Regel, mit $U$ = Länge einer bekannten Tour; $\lambda$ wird halbiert, wenn der Wert eine Zeit lang (Geduld) nicht steigt:")
    st.markdown(r"$$t_k = \lambda \cdot \frac{U - L(\pi)}{\sum_i g_i^2}$$")
    st.markdown(
        r"""
Der feste Schritt (nur auf den kleinen Karten) nimmt $t_k = 1$ ohne Glättung.

**Zertifikat** einer Tour der Länge $L$ mit Schranke $S > 0$: Sie ist höchstens $(L - S)/S$ länger als die kürzeste, weil $L^* \ge S$.

**Literatur.** M. Held und R. M. Karp, *The traveling-salesman problem and minimum spanning trees*, Operations Research 18 (1970), und Teil II, Mathematical Programming 1 (1971): die Schranke aus 1-Bäumen mit Preisen und ihre Gleichwertigkeit mit dem Subtour-LP, zitiert nach M. X. Goemans und D. J. Bertsimas, *Survivable networks, linear programming relaxations and the parsimonious property*, Mathematical Programming 60 (1993), Abschnitte 3 und 4. Das exakte Held-Karp-Verfahren (dynamische Programmierung, 1962) nach G. J. Woeginger, *Exact algorithms for NP-hard problems*, Optima 68 (2002). D. S. Johnson und L. A. McGeoch, *Experimental Analysis of Heuristics for the STSP* (Buchkapitel 2002, gelesen als fast endgültiger Entwurf), Abschnitt 2.3: Auf den Testinstanzen mit mindestens 1.000 Städten und bekanntem Optimum lag die kürzeste Tour typisch weniger als 1 % über der Held-Karp-Schranke, höchstens 1,74 % (ein Erfahrungswert, kein Satz). Die Polyak-Regel hier ist an die Polyak-Schrittweite angelehnt (S. Boyd, *Subgradient Methods*, Abschnitt 4): Statt des Optimalwerts steht die Länge $U$ einer Tour im Zähler, und $\lambda$ wird halbiert. J. Beardwood, J. H. Halton und J. M. Hammersley, 1959: Es gibt den Grenzwert der Tourlänge für zufällige Punkte (zitiert nach S. Steinerberger, arXiv:1311.6338); die Zahl 0,7124 stammt aus Simulationen (so N. J. Cerf u. a., arXiv:cond-mat/9607080). Die Originale von Held und Karp sowie von Beardwood, Halton und Hammersley sind nicht selbst gelesen.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html)."
)
