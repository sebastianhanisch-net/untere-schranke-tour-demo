"""Erzeugt bzw. prüft ust_daten.json: alle eingefrorenen Messreihen der Demo, gerechnet mit den Modulen der Demo.

Aufruf (aus dem Demo-Ordner):
    python tools/ust_make_tables.py                      fehlende Rechnungen nachholen (fortsetzbar), dann die JSON schreiben
    python tools/ust_make_tables.py --budget 600         nach 600 s aufhören (später weiter)
    python tools/ust_make_tables.py --check              alle Werte neu rechnen und mit der JSON vergleichen
    python tools/ust_make_tables.py --check --jede 10    nur jeden zehnten Eintrag je Abschnitt

Karten: `ust_basis`, Zufall nur SplitMix64. Messreihe: Zufalls-Seeds ab 100000. Abstimmen: Zufalls-Seeds 9000 bis 9003
(nie zum Messen). Zähleinheit beim Subgradienten: ein 1-Baum je Schritt.

VOR dem Lauf festgelegt, was welches Ergebnis bedeutet:
 1. Kontrolle: jede Schranke <= Subtour-LP * (1 + 1e-5) und Subtour-LP <= Optimum + 1e-6. Sonst Fehler im Kern.
 2. „Die Held-Karp-Schranke ist fast scharf“ darf stehen, wenn ihr Mittel in jeder der 20 Zellen (5 Kartenformen x
    n = 20, 50, 100, 200) höchstens 1 % unter dem Optimum liegt. Jede Zelle darüber wird sonst benannt. Der größte
    Einzelwert steht immer dabei.
 3. „Einfache Schranken sind grob“ (Spannbaum) darf stehen, wenn bei n = 200 gleichverteilt das Zertifikat mit dem
    Spannbaum im Mittel mindestens dreimal so groß ist wie das mit dem Subtour-LP.
 4. Die Falle „sieht fertig aus“: Liegt auf engen Haufen mit n = 200 die Voreinstellung (fallend) nach 1000 1-Bäumen im
    Mittel >= 2 % unter dem Subtour-LP, gilt sie für jede Regel. Zwischen 0,5 und 2 % heißt es „hängt an Regel und
    Einstellung“ mit beiden Zahlen. Unter 0,5 % bleibt die Falle nur für die anderen Einstellungen.
 5. Voreinstellungs-Karte der Falle (enge Haufen, n = 200): Zufalls-Seed 35, wenn dort fallend unter 0,5 % kommt,
    „Polyak vorsichtig“ >= 2 % darunter bleibt und in der zweiten Hälfte des Budgets weniger als 1 Punkt gewinnt.
    Sonst die Serienkarte, die das erfüllt und beim Rückstand dieser Kurve dem Median der Serie am nächsten liegt.
 6. Voreinstellung des Preis-Experiments (gleichverteilt, n = 50, Seed 35): die Preise müssen den Rückstand von π = 0
    auf weniger als ein Fünftel drücken; sonst anderer Seed nach derselben Median-Regel.
 7. Nachbarliste: Liegt der Wert auf irgendeiner Karte über dem Optimum, heißt es „keine Schranke“ (mit Zählung).
    Sonst nur „nicht garantiert“.
 8. Ein Optimum ohne Beweis im Zeitlimit wird gezählt und aus allen Lücken ausgeschlossen.
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import ust_basis as B  # noqa: E402
import ust_baum as T  # noqa: E402
import ust_instanz as I  # noqa: E402
import ust_loeser as L  # noqa: E402
import ust_nachbarliste as N  # noqa: E402
import ust_schaetzung as E  # noqa: E402
import ust_schranken as R  # noqa: E402
import ust_suche as S  # noqa: E402
import ust_zuordnung as Z  # noqa: E402

DATEI = WURZEL / "ust_daten.json"
ZWISCHEN = Path(__file__).resolve().parent / "_zwischen"

FAMILIEN = B.FAMILIEN
SERIEN_N = (20, 50, 100, 200)
JE_N = {20: 20, 50: 20, 100: 20, 200: 10}
ZEITLIMIT_SERIE = 90.0
ZEITLIMIT_PRESET = 400.0
ABSTIMM_SEEDS = (9000, 9001, 9002, 9003)
ABSTIMM_N = (100, 200)
GITTER = [("fallend", f) for f in (1.0, 2.0, 3.0, 5.0, 8.0, 10.0, 15.0)] + [
    ("polyak", (l, g)) for l in (1.0, 2.0) for g in (20, 50, 100)
]
# Karten der Presets mit eingefrorenem Optimum (n = 200 ist in der App zu langsam für einen Beweis).
PRESET_KARTEN = (("gleich", 200, 35), ("cluster_eng", 200, 35))


def einstellung_name(regel, par) -> str:
    return f"{regel} {par[0]:g}/{par[1]}" if regel == "polyak" else f"{regel} {par:g}"


def r4(x):
    return round(float(x), 4)


# ------------------------------------------------------------------------------------------------- die einzelnen Rechnungen
def eine_serie(familie, n, seed, zeitlimit=ZEITLIMIT_SERIE):
    d = I.karte(familie, n, seed).d
    nn = R.tour_nn(d)
    lokal = S.lokalsuche(d, nn).tour
    z_wert, kreise = Z.zuordnung(d)
    lp = L.subtour_lp(d)
    obere = R.laenge(d, lokal)
    z = {
        "familie": familie, "n": n, "seed": seed,
        "tour_nn": R.laenge(d, nn), "tour_lokal": obere,
        "spannbaum": int(T.spannbaum(d)[0]), "einsbaum": int(T.einsbaum(d).schranke),
        "zuordnung": z_wert, "kreise": len(kreise), "zweierkreise": sum(len(k) == 2 for k in kreise),
        "grad_lp": r4(lp.grad_wert), "subtour_lp": r4(lp.wert),
    }
    z["fallend"] = {}
    for m in (100, 300, 1000):
        lauf = T.subgradient(d, m)
        z["fallend"][str(m)] = r4(lauf.schranke)
    z["fallend_tour"] = lauf.tour is not None
    for name in ("polyak", "polyak_g"):
        lauf = R.kurve(d, name, 1000, obere)
        z[name] = {str(m): r4(lauf.verlauf[m - 1]) for m in (300, 500, 1000)}
    o = R.optimum(d, zeitlimit)
    z["bewiesen"] = bool(o.bewiesen)
    z["optimum"] = int(o.wert) if o.bewiesen else None
    z["beste_bekannt"] = int(o.wert)
    return z


def eine_abstimmung(familie, n, seed):
    d = I.karte(familie, n, seed).d
    lp = L.subtour_lp(d).wert
    obere = R.laenge(d, R.tour_lokal(d))
    rueck = {}
    for regel, par in GITTER:
        lauf = T.subgradient(d, 1000, regel, obere=obere, par=par)
        rueck[einstellung_name(regel, par)] = r4(100 * (lp - lauf.schranke) / lp)
    return {"familie": familie, "n": n, "seed": seed, "rueckstand": rueck}


def eine_lang(seed):
    d = I.karte("cluster_eng", 200, seed).d
    lp = L.subtour_lp(d).wert
    obere = R.laenge(d, R.tour_lokal(d))
    z = {"seed": seed, "subtour_lp": r4(lp)}
    for name in R.KURVEN:
        v = R.kurve(d, name, 5000, obere).verlauf
        z[name] = [r4(v[999]), r4(v[1999]), r4(v[4999])]
    return z


def ein_torus(n, seed):
    d = E.torus_abstaende(B.punkte("gleich", n, seed))
    o = R.optimum(d, ZEITLIMIT_SERIE)
    return {"n": n, "seed": seed, "bewiesen": bool(o.bewiesen), "optimum": int(o.wert) if o.bewiesen else None}


def eine_liste(familie, seed):
    d = I.karte(familie, 100, seed).d
    w = N.listenwert(d)
    return {"familie": familie, "seed": seed, "wert": None if w is None else r4(w)}


def ein_budget30(familie, seed):
    d = I.karte(familie, 50, seed).d
    lauf = T.subgradient(d, 30)
    return {"familie": familie, "seed": seed, "ohne_preise": r4(lauf.verlauf[0]), "mit_budget_30": r4(lauf.schranke)}


def ausduennen(verlauf) -> list:
    """Kurve für die Anzeige: alle ersten 50 Schritte, dann jeden fünften (bei 5000 jeden 20.), dazu den letzten."""
    n = len(verlauf)
    schritt = 5 if n <= 1000 else 20
    idx = sorted(set(range(min(50, n))) | set(range(49, n, schritt)) | {n // 2 - 1, n - 1})
    return [[i + 1, round(float(verlauf[i]), 1)] for i in idx]


def eine_falle_karte(familie, n, seed, budget):
    d = I.karte(familie, n, seed).d
    lp = L.subtour_lp(d).wert
    obere = R.laenge(d, R.tour_lokal(d))
    z = {"familie": familie, "n": n, "seed": seed, "budget": budget, "subtour_lp": r4(lp), "kurven": {}, "ende": {}, "halb": {}}
    for name in R.KURVEN:
        v = R.kurve(d, name, budget, obere).verlauf
        z["kurven"][name] = ausduennen(v)
        z["ende"][name] = r4(v[-1])
        z["halb"][name] = r4(v[budget // 2 - 1])
    return z


def ein_preset(familie, n, seed):
    d = I.karte(familie, n, seed).d
    o = R.optimum(d, ZEITLIMIT_PRESET)
    return {"familie": familie, "n": n, "seed": seed, "bewiesen": bool(o.bewiesen), "optimum": int(o.wert) if o.bewiesen else None}


def falle_seed(serie) -> dict:
    """Regel 5 aus dem Kopf: Welche Karte zeigt die Falle als Voreinstellung?"""
    def rueck(z, name, m="1000"):
        return 100 * (z["subtour_lp"] - z[name][m]) / z["subtour_lp"]

    def erfuellt(fall, g, gewinn):
        return fall < 0.5 and g >= 2 and gewinn < 1

    karten = [z for z in serie if z["familie"] == "cluster_eng" and z["n"] == 200]
    passend = [z for z in karten
               if erfuellt(rueck(z, "fallend"), rueck(z, "polyak_g"), rueck(z, "polyak_g", "500") - rueck(z, "polyak_g"))]
    k35 = eine_falle_karte("cluster_eng", 200, 35, 1000)
    lp = k35["subtour_lp"]
    fall = 100 * (lp - k35["ende"]["fallend"]) / lp
    g = 100 * (lp - k35["ende"]["polyak_g"]) / lp
    gewinn = 100 * (k35["ende"]["polyak_g"] - k35["halb"]["polyak_g"]) / lp
    info = {"seed35": {"fallend": r4(fall), "polyak_g": r4(g), "gewinn_zweite_haelfte": r4(gewinn)},
            "erfuellt_in_serie": len(passend), "karten_in_serie": len(karten)}
    if erfuellt(fall, g, gewinn):
        info["seed"] = 35
    else:
        werte = sorted(rueck(z, "polyak_g") for z in karten)
        m = len(werte)
        median = (werte[(m - 1) // 2] + werte[m // 2]) / 2
        info["median_polyak_g"] = r4(median)
        info["seed"] = min(passend, key=lambda z: abs(rueck(z, "polyak_g") - median))["seed"] if passend else 35
    return info


# ------------------------------------------------------------------------------------------------- Aufgabenlisten
def aufgaben() -> dict:
    serie = [(f, n, s) for n in SERIEN_N for s in range(100000, 100000 + JE_N[n]) for f in FAMILIEN]
    return {
        "serie": (eine_serie, serie),
        "torus": (ein_torus, [(n, s) for n in (20, 50, 100) for s in range(100000, 100020)]),
        "liste": (eine_liste, [(f, s) for f in FAMILIEN for s in range(100000, 100020)]),
        "budget30": (ein_budget30, [(f, s) for f in FAMILIEN for s in range(100000, 100020)]),
        "abstimmung": (eine_abstimmung, [(f, n, s) for n in ABSTIMM_N for s in ABSTIMM_SEEDS for f in FAMILIEN]),
        "lang": (eine_lang, [(s,) for s in range(100000, 100010)]),
        "presets": (ein_preset, list(PRESET_KARTEN)),
    }


def lies_zwischen(name) -> dict:
    datei = ZWISCHEN / f"{name}.jsonl"
    aus = {}
    if datei.exists():
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            e = json.loads(zeile)
            aus[tuple(e["schluessel"])] = e["wert"]
    return aus


def rechnen(budget: float) -> bool:
    ZWISCHEN.mkdir(exist_ok=True)
    t0 = time.time()
    for name, (funktion, schluessel) in aufgaben().items():
        fertig = lies_zwischen(name)
        offen = [k for k in schluessel if k not in fertig]
        print(f"{name}: {len(fertig)} vorhanden, {len(offen)} offen", flush=True)
        with open(ZWISCHEN / f"{name}.jsonl", "a", encoding="utf-8", newline="\n") as f:
            for i, k in enumerate(offen):
                if time.time() - t0 > budget:
                    print(f"Zeitbudget erreicht nach {time.time() - t0:.0f} s", flush=True)
                    return False
                t1 = time.time()
                wert = funktion(*k)
                f.write(json.dumps({"schluessel": list(k), "wert": wert}, ensure_ascii=False) + "\n")
                f.flush()
                if time.time() - t1 > 20 or (i + 1) % 25 == 0:
                    print(f"  {name} {i + 1}/{len(offen)} {k} {time.time() - t1:.1f} s, gesamt {time.time() - t0:.0f} s", flush=True)
    return True


def schreiben() -> None:
    daten = {}
    for name, (_, schluessel) in aufgaben().items():
        fertig = lies_zwischen(name)
        daten[name] = [fertig[k] for k in schluessel]
    info = falle_seed(daten["serie"])
    daten["falle_wahl"] = info
    seed = info["seed"]
    daten["falle_karten"] = [eine_falle_karte("cluster_eng", 200, seed, b) for b in (1000, 5000)]
    text = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    for name in daten:
        text = text.replace(f',"{name}":', f',\n"{name}":')
    text = text.replace("},{", "},\n{")
    DATEI.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {DATEI.name} ({DATEI.stat().st_size // 1024} KB); Falle: {info}")


# ------------------------------------------------------------------------------------------------- Prüfen
def vergleiche(soll, ist, pfad="") -> list:
    if isinstance(soll, dict):
        if not isinstance(ist, dict) or set(soll) != set(ist):
            return [f"{pfad}: andere Schlüssel"]
        return [f for k in soll for f in vergleiche(soll[k], ist[k], f"{pfad}/{k}")]
    if isinstance(soll, list):
        if not isinstance(ist, list) or len(soll) != len(ist):
            return [f"{pfad}: andere Länge"]
        return [f for i, (a, b) in enumerate(zip(soll, ist)) for f in vergleiche(a, b, f"{pfad}/{i}")]
    if isinstance(soll, float) and isinstance(ist, (int, float)):
        return [] if math.isclose(soll, ist, rel_tol=1e-4, abs_tol=2e-3) else [f"{pfad}: {soll} gegen {ist}"]
    return [] if soll == ist else [f"{pfad}: {soll} gegen {ist}"]


def pruefen(jede: int, nur=None) -> int:
    daten = json.loads(DATEI.read_text(encoding="utf-8"))
    zahl, fehler = 0, []
    t0 = time.time()
    for name, (funktion, schluessel) in aufgaben().items():
        if nur and name != nur:
            continue
        for i, k in enumerate(schluessel):
            if i % jede:
                continue
            soll, ist = daten[name][i], json.loads(json.dumps(funktion(*k)))
            if name == "serie" and not (soll["bewiesen"] and ist["bewiesen"]):
                # ob ein Beweis im Zeitlimit gelingt, hängt am Rechner: dann nur die Schranken vergleichen
                for e in (soll, ist):
                    for feld in ("bewiesen", "optimum", "beste_bekannt"):
                        e.pop(feld, None)
            zahl += 1
            funde = vergleiche(soll, ist, f"{name}{list(k)}")
            fehler += funde
            for f in funde:
                print(f, flush=True)
        print(f"{name}: geprüft, bisher {zahl} Einträge, {len(fehler)} Fehler, {time.time() - t0:.0f} s", flush=True)
    if not nur:
        for k in daten["falle_karten"]:
            zahl += 1
            fehler += vergleiche(k, json.loads(json.dumps(eine_falle_karte(k["familie"], k["n"], k["seed"], k["budget"]))), "falle_karten")
        zahl += 1
        fehler += vergleiche(daten["falle_wahl"], json.loads(json.dumps(falle_seed(daten["serie"]))), "falle_wahl")
    print(f"GESAMT: {zahl} Einträge geprüft, {len(fehler)} Fehler")
    return 1 if fehler else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--jede", type=int, default=1)
    p.add_argument("--abschnitt", default=None)
    p.add_argument("--budget", type=float, default=1e9)
    a = p.parse_args()
    if a.check:
        sys.exit(pruefen(a.jede, a.abschnitt))
    if rechnen(a.budget):
        schreiben()
