"""Billigste Zuordnung: jeder Ort bekommt genau einen Nachfolger (nie sich selbst) und ist genau einmal Nachfolger.

Untere Schranke für die Rundreise, symmetrisch und asymmetrisch. Symmetrisch sind „hin und zurück“-Paare erlaubt.
Eigenes ungarisches Verfahren (kürzeste vermehrende Wege) in ganzen Zahlen: exakt, ohne SciPy, auf jeder Plattform
dieselbe Zuordnung.

Gleichstände: Mit `brecher_seed` wird auf Kosten * 100000 + Zusatz gerechnet, Zusatz zeilenweise (alle n*n Felder) aus
SplitMix64(brecher_seed).below(100000 // n); die Zusatzsumme bleibt unter 100000, das Ergebnis ist also weiter billigst.
"""

import numpy as np

from ust_rng import SplitMix64

FAKTOR = 100_000


def _ungarisch(c: np.ndarray) -> list:
    """Billigste vollständige Zuordnung der ganzzahligen Matrix c; Rückgabe: Spalte je Zeile."""
    n = len(c)
    unendlich = np.iinfo(np.int64).max // 4
    u = np.zeros(n + 1, dtype=np.int64)
    v = np.zeros(n + 1, dtype=np.int64)
    zeile_von = np.zeros(n + 1, dtype=np.int64)  # Zeile (ab 1) je Spalte (ab 1); Spalte 0 hält die neue Zeile
    weg = np.zeros(n + 1, dtype=np.int64)
    for i in range(1, n + 1):
        zeile_von[0] = i
        j0 = 0
        kleinst = np.full(n + 1, unendlich, dtype=np.int64)
        benutzt = np.zeros(n + 1, dtype=bool)
        while True:
            benutzt[j0] = True
            i0 = zeile_von[j0]
            reduziert = c[i0 - 1] - u[i0] - v[1:]
            frei = ~benutzt[1:]
            besser = frei & (reduziert < kleinst[1:])
            kleinst[1:][besser] = reduziert[besser]
            weg[1:][besser] = j0
            kandidaten = np.where(frei, kleinst[1:], unendlich)
            j1 = int(kandidaten.argmin()) + 1
            delta = kandidaten[j1 - 1]
            u[zeile_von[benutzt]] += delta
            v[benutzt] -= delta
            kleinst[~benutzt] -= delta
            j0 = j1
            if zeile_von[j0] == 0:
                break
        while j0:
            j1 = weg[j0]
            zeile_von[j0] = zeile_von[j1]
            j0 = j1
    spalte = [0] * n
    for j in range(1, n + 1):
        spalte[int(zeile_von[j]) - 1] = j - 1
    return spalte


def kreise_aus(nachfolger) -> list:
    """Teilkreise einer Nachfolgerliste; jeder beginnt beim kleinsten Ort, sortiert nach diesem."""
    gesehen = [False] * len(nachfolger)
    kreise = []
    for start in range(len(nachfolger)):
        if not gesehen[start]:
            kreis, v = [], start
            while not gesehen[v]:
                gesehen[v] = True
                kreis.append(v)
                v = nachfolger[v]
            kreise.append(kreis)
    return kreise


def nachfolger_aus(kreise) -> list:
    """Nachfolgerliste zu einer Liste von Kreisen."""
    nachfolger = [0] * sum(len(k) for k in kreise)
    for kreis in kreise:
        for i, v in enumerate(kreis):
            nachfolger[v] = kreis[(i + 1) % len(kreis)]
    return nachfolger


def zuordnung(d, brecher_seed=None):
    """Billigste Zuordnung. Rückgabe: (Wert in den echten Abständen, Liste der Teilkreise in Fahrtrichtung)."""
    a = np.asarray(d)
    n = len(a)
    if n < 2:
        raise ValueError("mindestens 2 Orte")
    ganz = np.rint(a).astype(np.int64)
    if not np.array_equal(ganz, a):
        raise ValueError("Abstände müssen ganzzahlig sein")
    c = ganz.copy()
    if brecher_seed is not None:
        rng = SplitMix64(brecher_seed)
        grenze = FAKTOR // n
        zusatz = np.array([rng.below(grenze) for _ in range(n * n)], dtype=np.int64).reshape(n, n)
        c = c * FAKTOR + zusatz
    np.fill_diagonal(c, 0)
    np.fill_diagonal(c, (int(np.abs(c).max()) + 1) * (2 * n + 1))  # teurer als jede erlaubte Zuordnung
    nachfolger = _ungarisch(c)
    wert = int(sum(int(ganz[i, nachfolger[i]]) for i in range(n)))
    return wert, kreise_aus(nachfolger)
