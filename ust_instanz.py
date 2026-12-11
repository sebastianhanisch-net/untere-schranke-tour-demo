"""Die Karten der Demo: die fünf erzeugten Kartenformen der Linie und zwei kleine Karten zum Nachrechnen.

Eine Karte ist eine Liste von Orten mit ganzzahligen Koordinaten; die Abstände sind aufgerundete Luftlinien (`ust_basis`).
Alles erfunden, keine echten Orte."""

from dataclasses import dataclass

import numpy as np

import ust_basis as B

NAMEN = "ABCDEFG"

# Handbeispiel: sieben Orte A..G, an denen jede Schranke von Hand nachzurechnen ist (tests/test_handbeispiel.py).
HAND7 = ((13, 6), (8, 2), (2, 10), (1, 6), (3, 1), (13, 5), (0, 4))
# Gegenfall: zwei ineinander liegende Dreiecke; hier bleibt auch die Held-Karp-Schranke 1 unter der kürzesten Tour.
HAND6 = ((0, 0), (20, 0), (10, 17), (8, 4), (12, 4), (10, 7))
HANDKARTEN = {"hand7": HAND7, "hand6": HAND6}

KARTENFORMEN = B.FAMILIEN + tuple(HANDKARTEN)
KARTEN_TEXT = {
    "gleich": "gleichverteilt",
    "cluster": "geclustert",
    "cluster_eng": "enge Haufen",
    "gitter": "Gitter mit Rauschen",
    "netz": "Straßennetz",
    "hand7": "Handbeispiel (7 Orte)",
    "hand6": "Gegenfall (6 Orte)",
}


@dataclass
class Karte:
    """familie, n, seed, die Orte und die Abstandsmatrix (int)."""

    familie: str
    n: int
    seed: int
    orte: list
    d: np.ndarray


def ist_hand(familie: str) -> bool:
    return familie in HANDKARTEN


def karte(familie: str, n: int, seed: int) -> Karte:
    """Karte erzeugen. Bei den beiden kleinen Karten zählen n und Zufalls-Seed nicht."""
    if ist_hand(familie):
        orte = list(HANDKARTEN[familie])
        return Karte(familie, len(orte), 0, orte, np.array(B.abstaende(orte), dtype=np.int64))
    orte = B.punkte(familie, n, seed)
    return Karte(familie, n, seed, orte, np.array(B.abstaende(orte), dtype=np.int64))


def ortsname(karte_: Karte, i: int) -> str:
    """Buchstabe bei den kleinen Karten, sonst die Nummer."""
    return NAMEN[i] if ist_hand(karte_.familie) else f"Ort {i}"
