"""Die Leiter der unteren Schranken für eine Karte, die Vergleichstouren und das Zertifikat.

Eine untere Schranke S ist eine Zahl mit S <= kürzeste Rundreise. Für eine Tour der Länge L heißt das:
sie ist höchstens (L - S) / S länger als die kürzeste (Zertifikat). Die Lücke der Schranke ist
(kürzeste - S) / kürzeste. Alle Verfahren hier setzen symmetrische, ganzzahlige Abstände voraus."""

import math
from dataclasses import dataclass

import numpy as np

import ust_baum as T
import ust_loeser as L
import ust_suche as S
import ust_zuordnung as Z

BUDGET_LEITER = 1000                     # 1-Bäume für die Sprosse „1-Baum mit Preisen“
LIVE_ZEITLIMIT = 5.0                     # Sekunden für den Beweis des Optimums in der App (n <= 100)

SPROSSEN = ("zuordnung", "spannbaum", "einsbaum", "preise", "grad_lp", "subtour_lp")
SPROSSEN_TEXT = {
    "zuordnung": "Zuordnung",
    "spannbaum": "Spannbaum",
    "einsbaum": "1-Baum",
    "preise": "1-Baum mit Preisen",
    "grad_lp": "Grad-LP",
    "subtour_lp": "Subtour-LP (Held-Karp-Schranke)",
}

# Drei Schrittregeln für den Vergleich (Experiment „sieht fertig aus“): Schlüssel -> (Regel, Parameter)
KURVEN = {
    "polyak_g": ("polyak", (1.0, 20)),    # auf gleichverteilten Karten sieht diese Einstellung gut aus
    "polyak": ("polyak", (2.0, 50)),      # abgestimmt auf alle fünf Kartenformen
    "fallend": ("fallend", 5.0),          # Voreinstellung, ebenfalls auf alle fünf abgestimmt
}
KURVEN_TEXT = {
    "polyak_g": "Polyak, vorsichtig (λ = 1, Geduld 20)",
    "polyak": "Polyak, abgestimmt (λ = 2, Geduld 50)",
    "fallend": "fallende Schritte (Faktor 5, abgestimmt)",
}


def tour_nn(d) -> list:
    """Nächster Nachbar ab Ort 0."""
    return S.naechster_nachbar(d, 0)


def tour_lokal(d) -> list:
    """Nächster Nachbar ab Ort 0, dann 2-opt und Or-opt mit der Liste der 10 nächsten Orte."""
    return S.lokalsuche(d, tour_nn(d)).tour


def laenge(d, tour) -> int:
    return S.laenge(d, tour)


def zertifikat(tourlaenge: float, schranke: float) -> float:
    """„Höchstens so viel Prozent länger als die kürzeste“: (L - S) / S."""
    return 100.0 * (tourlaenge - schranke) / schranke


def luecke(schranke: float, optimum: float) -> float:
    """Wie weit die Schranke unter der kürzesten Tour liegt, in Prozent der kürzesten."""
    return 100.0 * (optimum - schranke) / optimum


def beweist(tourlaenge: int, schranke: float) -> bool:
    """Tourlängen sind ganze Zahlen: ist die aufgerundete Schranke so groß wie die Tour, ist die Tour die kürzeste."""
    return math.ceil(schranke - 1e-6) >= tourlaenge


def grad_lp(d):
    """Nur die Gradbedingungen: (Wert, Kanten m x 2, x)."""
    modell = L.Modell(d)
    h = modell.baue(False)
    h.run()
    return float(h.getObjectiveValue()), modell.kanten, np.array(h.getSolution().col_value)


def stuetzkanten(kanten, x) -> list:
    """Kanten mit x > 0 als Liste (i, j, x)."""
    return [(int(i), int(j), float(v)) for (i, j), v in zip(kanten, x) if v > 1e-6]


@dataclass
class Leiter:
    """werte: Schranke je Sprosse. Dazu die Zeichnungen: Spannbaum-Kanten, Kreise der Zuordnung, 1-Baum ohne und mit
    Preisen, die LP-Lösungen als (i, j, x), der Lauf der Preise."""

    werte: dict
    spannbaum_kanten: list
    zuordnung_kreise: list
    einsbaum: object
    preise_lauf: object
    preise_baum: object
    grad_kanten: list
    subtour_kanten: list
    subtour_mengen: int


def leiter(d, budget: int = BUDGET_LEITER) -> Leiter:
    """Alle sechs Schranken. Die Sprosse „Preise“ benutzt die Regel „fallend“ mit `budget` 1-Bäumen."""
    mst_wert, mst_kanten = T.spannbaum(d)
    z_wert, kreise = Z.zuordnung(d)
    eins = T.einsbaum(d)
    lauf = T.subgradient(d, budget)
    mit_preisen = T.einsbaum(d, lauf.pi)
    g_wert, g_kanten, g_x = grad_lp(d)
    lp = L.subtour_lp(d)
    werte = {
        "zuordnung": float(z_wert),
        "spannbaum": float(mst_wert),
        "einsbaum": float(eins.schranke),
        "preise": float(lauf.schranke),
        "grad_lp": g_wert,
        "subtour_lp": float(lp.wert),
    }
    return Leiter(werte, mst_kanten, kreise, eins, lauf, mit_preisen, stuetzkanten(g_kanten, g_x),
                  stuetzkanten(lp.kanten, lp.x), len(lp.mengen))


def optimum(d, zeitlimit: float = LIVE_ZEITLIMIT):
    """Kürzeste Tour exakt: Starttour aus Iterated Local Search (8 n Kicks), dann HiGHS. Rückgabe `Loesung`."""
    n = len(d)
    start = S.ils(d, kicks=8 * n, seed=0)
    return L.loese(d, start=(start.laenge, start.tour), zeitlimit=zeitlimit)


def kurve(d, name: str, budget: int, obere: int):
    """Ein Lauf des Subgradienten mit der Regel `name` aus KURVEN; Rückgabe: Lauf."""
    regel, par = KURVEN[name]
    return T.subgradient(d, budget, regel, obere=obere, par=par)
