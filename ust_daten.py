"""Die eingefrorenen Messreihen (ust_daten.json, erzeugt von tools/ust_make_tables.py) und ihre Kennzahlen.

Hier wird nur gelesen und zusammengefasst, nichts neu gemessen. Gerechnet wird mit Karten, deren kürzeste Tour
bewiesen ist; die anderen werden gezählt, aber aus allen Lücken ausgeschlossen."""

import json
import math
from functools import lru_cache
from pathlib import Path

import ust_basis as B
import ust_schaetzung as E

DATEI = Path(__file__).resolve().parent / "ust_daten.json"
FAMILIEN = B.FAMILIEN
SERIEN_N = (20, 50, 100, 200)
SCHRANKEN = ("zuordnung", "spannbaum", "einsbaum", "preise", "grad_lp", "subtour_lp")
ERREICHT = 0.1                                       # Prozent: darunter gilt der LP-Wert als erreicht


@lru_cache(maxsize=1)
def laden() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def mittel(werte) -> float:
    werte = list(werte)
    return sum(werte) / len(werte)


def alle_karten(familie=None, n=None) -> list:
    """Alle Karten der Messreihe, auch die ohne Beweis."""
    return [z for z in laden()["serie"] if (familie is None or z["familie"] == familie) and (n is None or z["n"] == n)]


def zelle(familie=None, n=None) -> list:
    """Die Karten einer Zelle mit bewiesener kürzester Tour."""
    return [z for z in alle_karten(familie, n) if z["bewiesen"]]


def wert(z, schranke: str) -> float:
    """Wert einer Schranke auf einer Karte; „preise“ = 1-Baum mit Preisen, fallende Schritte, 1000 1-Bäume."""
    return z["fallend"]["1000"] if schranke == "preise" else z[schranke]


def lueck(z, schranke: str) -> float:
    return 100.0 * (z["optimum"] - wert(z, schranke)) / z["optimum"]


def zert(z, schranke: str) -> float:
    return 100.0 * (z["tour_lokal"] - wert(z, schranke)) / wert(z, schranke)


def wahr(z) -> float:
    """Um wie viel Prozent die Vergleichstour wirklich länger ist als die kürzeste."""
    return 100.0 * (z["tour_lokal"] - z["optimum"]) / z["optimum"]


def schranken_statistik(familie: str, n: int, mass: str = "luecke") -> dict:
    """Je Schranke (Mittel, größter Wert) in Prozent, dazu m = Zahl der Karten. mass: „luecke“ oder „zertifikat“."""
    karten = zelle(familie, n)
    f = lueck if mass == "luecke" else zert
    aus = {s: (mittel(f(z, s) for z in karten), max(f(z, s) for z in karten)) for s in SCHRANKEN}
    if mass == "zertifikat":
        aus["wahr"] = (mittel(wahr(z) for z in karten), max(wahr(z) for z in karten))
    return {"werte": aus, "m": len(karten)}


def staerker(familie: str, n: int) -> tuple:
    """(Karten, auf denen der Spannbaum höher liegt; Karten, auf denen die Zuordnung höher liegt; Karten insgesamt)."""
    karten = zelle(familie, n)
    k = sum(z["spannbaum"] > z["zuordnung"] for z in karten)
    j = sum(z["zuordnung"] > z["spannbaum"] for z in karten)
    return k, j, len(karten)


def lp_luecken() -> list:
    """(Lücke des Subtour-LP, Karte) über alle Karten mit bewiesenem Optimum."""
    return [(lueck(z, "subtour_lp"), z) for z in zelle()]


def lp_beweist(familie: str, n: int) -> tuple:
    """(Karten, auf denen das aufgerundete Subtour-LP gleich dem Optimum ist; Karten insgesamt)."""
    karten = zelle(familie, n)
    return sum(math.ceil(z["subtour_lp"] - 1e-6) == z["optimum"] for z in karten), len(karten)


def rueckstand(z, regel: str, m: int = 1000) -> float:
    """Prozent unter dem Subtour-LP nach m 1-Bäumen (bei „fallend“: Lauf mit Budget m)."""
    return 100.0 * (z["subtour_lp"] - z[regel][str(m)]) / z["subtour_lp"]


def regel_statistik(familie: str, n: int, regel: str, m: int = 1000) -> dict:
    karten = zelle(familie, n)
    x = [rueckstand(z, regel, m) for z in karten]
    return {"mittel": mittel(x), "max": max(x), "erreicht": sum(v < ERREICHT for v in x), "m": len(x)}


def tour_gefunden(n: int) -> tuple:
    """(Karten, auf denen der Subgradient „fallend“ selbst eine Tour fand; Karten insgesamt)."""
    karten = zelle(n=n)
    return sum(z["fallend_tour"] for z in karten), len(karten)


def lang_statistik(regel: str) -> list:
    """Enge Haufen, n = 200: Rückstand nach 1000, 2000, 5000 1-Bäumen als [(Mittel, größter), ...] bei Budget 5000."""
    karten = {z["seed"] for z in zelle("cluster_eng", 200)}
    zeilen = [e for e in laden()["lang"] if e["seed"] in karten]
    aus = []
    for i in range(3):
        x = [100.0 * (e["subtour_lp"] - e[regel][i]) / e["subtour_lp"] for e in zeilen]
        aus.append((mittel(x), max(x)))
    return aus


def abstimm_mittel(einstellung: str, n: int, familie=None) -> float:
    """Mittlerer Rückstand auf den Abstimm-Karten (Zufalls-Seeds 9000 bis 9003) nach 1000 1-Bäumen."""
    return mittel(e["rueckstand"][einstellung] for e in laden()["abstimmung"]
                  if e["n"] == n and (familie is None or e["familie"] == familie))


def budget30() -> dict:
    """Je Familie (Karten ohne Gewinn, Karten insgesamt) bei n = 50 und Budget 30."""
    aus = {}
    for f in FAMILIEN:
        zeilen = [e for e in laden()["budget30"] if e["familie"] == f]
        aus[f] = (sum(e["mit_budget_30"] <= e["ohne_preise"] + 1e-6 for e in zeilen), len(zeilen))
    return aus


def liste_statistik(familie: str) -> dict:
    """Nachbarliste mit 5 Nächsten, n = 100: wie oft zerfällt sie, wie oft liegt der Wert über dem Optimum?"""
    zeilen = [e for e in laden()["liste"] if e["familie"] == familie]
    opt = {z["seed"]: z["optimum"] for z in zelle(familie, 100)}
    heil = [e for e in zeilen if e["wert"] is not None and e["seed"] in opt]
    drueber = [100.0 * (e["wert"] - opt[e["seed"]]) / opt[e["seed"]] for e in heil if e["wert"] > opt[e["seed"]] + 0.5]
    return {
        "karten": len(zeilen),
        "zerfaellt": sum(e["wert"] is None for e in zeilen),
        "gerechnet": len(heil),
        "darueber": len(drueber),
        "max_darueber": max(drueber) if drueber else 0.0,
    }


def schaetzung(familie: str, n: int, rand: str = "quadrat") -> dict:
    """Formel gegen kürzeste Tour auf den Karten einer Zelle. rand = „torus“ gibt es nur für gleichverteilte Orte."""
    if rand == "torus":
        if familie != "gleich":
            raise ValueError("Torus nur für gleichverteilte Orte gerechnet")
        paare = [(e["seed"], e["optimum"]) for e in laden()["torus"] if e["n"] == n and e["bewiesen"]]
    else:
        paare = [(z["seed"], z["optimum"]) for z in zelle(familie, n)]
    f = E.formel(n)
    optima = [o for _, o in paare]
    m_opt = mittel(optima)
    return {
        "paare": paare,
        "formel": f,
        "m": len(paare),
        "mittel_optimum": m_opt,
        "abweichung_mittel": 100.0 * (f - m_opt) / m_opt,
        "abweichung_je_karte": mittel(100.0 * abs(f - o) / o for o in optima),
        "darueber": sum(f > o for o in optima),
        "normiert": m_opt / (B.FELD * math.sqrt(n)),
    }


def bekanntes_optimum(familie: str, n: int, seed: int):
    """Eingefrorene kürzeste Tour dieser Karte, wenn es eine gibt (Preset-Karten und Messreihe), sonst None."""
    daten = laden()
    for e in daten["presets"] + daten["serie"]:
        if e["familie"] == familie and e["n"] == n and e["seed"] == seed and e["bewiesen"]:
            return e["optimum"]
    return None


def falle_seed() -> int:
    return laden()["falle_wahl"]["seed"]


def falle_karte(budget: int) -> dict:
    return next(k for k in laden()["falle_karten"] if k["budget"] == budget)
