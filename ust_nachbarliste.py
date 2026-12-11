"""Gegenprobe zur Gültigkeit: 1-Bäume nur auf den Kanten einer Nachbarliste.

Wer den 1-Baum nur über Kanten zu den k nächsten Orten rechnet, bekommt eine Zahl, die über der kürzesten Tour liegen
kann: der billigste 1-Baum auf allen Kanten kann billiger sein als der auf der Liste. Das ist dann keine Schranke."""

import numpy as np

import ust_baum as T
from ust_trennung import komponenten

LISTE_K = 5
LISTE_SCHRITTE = 300
SPERRE = 10 ** 9                          # Preis einer Kante, die nicht in der Liste steht


def listenmaske(d, k: int = LISTE_K) -> np.ndarray:
    """True, wenn einer der beiden Orte unter den k nächsten des anderen ist."""
    a = np.asarray(d, dtype=float).copy()
    n = len(a)
    np.fill_diagonal(a, np.inf)
    naechste = np.argsort(a, axis=1, kind="stable")[:, : min(k, n - 1)]
    maske = np.zeros((n, n), dtype=bool)
    for i in range(n):
        maske[i, naechste[i]] = True
    return maske | maske.T


def zerfaellt(maske) -> bool:
    """Gibt es auf der Liste keinen 1-Baum (ohne den Sonderort 0 nicht zusammenhängend oder dort weniger als 2 Kanten)?"""
    n = len(maske)
    paare = [(i, j) for i in range(1, n) for j in range(i + 1, n) if maske[i, j]]
    return len(komponenten(n, paare)) > 2 or int(maske[0].sum()) < 2


def listenwert(d, k: int = LISTE_K, schritte: int = LISTE_SCHRITTE):
    """Bester Wert des Subgradienten („fallend“), wenn nur Listenkanten erlaubt sind. None, wenn der Listengraph zerfällt."""
    maske = listenmaske(d, k)
    if zerfaellt(maske):
        return None
    kosten = np.where(maske, np.asarray(d, dtype=float), float(SPERRE))
    return float(T.subgradient(kosten, schritte).schranke)
