"""Tourlänge schätzen statt begrenzen: L ≈ 0,7124 · √(n · A).

Grenzwert für gleichverteilte Orte in der Fläche A, wenn n gegen unendlich geht (Beardwood, Halton, Hammersley 1959);
die Konstante 0,7124 stammt aus Simulationen und ist nicht bewiesen. Das ist eine Schätzung, keine Schranke.

Torus: Das Feld wird an den Rändern zusammengeklebt (wer rechts hinausläuft, kommt links wieder herein). So gibt es
keinen Rand."""

import math

import numpy as np

import ust_basis as B

BETA = 0.7124
FLAECHE = float(B.FELD) ** 2              # A = das ganze Feld 10000 x 10000


def formel(n: int) -> float:
    return BETA * math.sqrt(n * FLAECHE)


def torus_abstand(p, q) -> int:
    """Aufgerundeter Abstand auf dem Torus (je Richtung der kürzere Weg)."""
    dx = abs(p[0] - q[0])
    dy = abs(p[1] - q[1])
    dx = min(dx, B.FELD - dx)
    dy = min(dy, B.FELD - dy)
    d2 = dx * dx + dy * dy
    r = math.isqrt(d2)
    return r if r * r == d2 else r + 1


def torus_abstaende(orte) -> np.ndarray:
    n = len(orte)
    d = np.zeros((n, n), dtype=np.int64)
    for i in range(n):
        for j in range(i + 1, n):
            d[i, j] = d[j, i] = torus_abstand(orte[i], orte[j])
    return d
