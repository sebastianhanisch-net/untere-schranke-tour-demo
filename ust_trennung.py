"""Verletzte Subtour-Bedingungen suchen (Trennen): erst Zusammenhangskomponenten, sonst Mindestschnitt (Stoer-Wagner).

Subtour-Bedingung für eine echte, nichtleere Teilmenge S: x(delta(S)) >= 2, gleichwertig bei Knotengrad 2:
x(E(S)) <= |S| - 1. Funktioniert auch für gerichtete Lösungen (je Ort ein Ausgang und ein Eingang): hin und zurück
werden addiert. Vorausgesetzt ist, dass x die Gradbedingungen erfüllt.
"""

import numpy as np

SCHWELLE = 2 - 1e-5


def komponenten(n: int, paare) -> list:
    """Zusammenhangskomponenten (sortierte Listen) des Graphen mit den Kanten `paare`."""
    eltern = list(range(n))

    def finde(v):
        while eltern[v] != v:
            eltern[v] = eltern[eltern[v]]
            v = eltern[v]
        return v

    for i, j in paare:
        wi, wj = finde(int(i)), finde(int(j))
        if wi != wj:
            eltern[wi] = wj
    gruppen = {}
    for v in range(n):
        gruppen.setdefault(finde(v), []).append(v)
    return list(gruppen.values())


def kleine_seite(n: int, menge) -> tuple:
    """Die Menge oder ihr Komplement, je nachdem, was kleiner ist (bei Gleichstand die Menge), als sortiertes Tupel."""
    s = sorted(int(v) for v in menge)
    if 2 * len(s) > n:
        drin = set(s)
        s = [v for v in range(n) if v not in drin]
    return tuple(s)


def _phasen(w: np.ndarray, gruppen: list):
    """Stoer-Wagner: liefert je Phase (Schnittwert, Orte einer Seite). Verändert w und gruppen."""
    aktiv = list(range(len(w)))
    while len(aktiv) > 1:
        bindung = np.full(len(w), -np.inf)
        bindung[aktiv] = 0.0
        erster = aktiv[0]
        bindung[erster] = -np.inf
        bindung += w[erster]
        vorletzter, letzter, wert = erster, erster, 0.0
        for _ in range(len(aktiv) - 1):
            v = int(bindung.argmax())
            vorletzter, letzter, wert = letzter, v, bindung[v]
            bindung[v] = -np.inf
            bindung += w[v]
        yield float(wert), list(gruppen[letzter])
        w[vorletzter] += w[letzter]
        w[:, vorletzter] += w[:, letzter]
        w[vorletzter, vorletzter] = 0.0
        w[letzter] = 0.0
        w[:, letzter] = 0.0
        gruppen[vorletzter] = gruppen[vorletzter] + gruppen[letzter]
        aktiv.remove(letzter)


def mindestschnitt(gewichte):
    """Globaler Mindestschnitt einer symmetrischen, nichtnegativen Gewichtsmatrix. Rückgabe: (Wert, eine Seite)."""
    w = np.array(gewichte, dtype=float)
    np.fill_diagonal(w, 0.0)
    n = len(w)
    if n < 2:
        raise ValueError("mindestens 2 Orte")
    wert, seite = min(_phasen(w, [[v] for v in range(n)]), key=lambda p: p[0])
    return wert, kleine_seite(n, seite)


def schnittwert(kanten, x, menge) -> float:
    """x(delta(S)): Summe der Werte aller Kanten mit genau einem Ende in der Menge."""
    drin = set(menge)
    return float(sum(v for (i, j), v in zip(kanten, x) if (int(i) in drin) != (int(j) in drin)))


def trenne(n: int, kanten, x, eps: float = 1e-6) -> list:
    """Verletzte Subtour-Bedingungen der Lösung x auf `kanten` (Paare, auch gerichtet).

    Rückgabe: sortierte Liste von Mengen (je die kleinere Seite als Tupel); leer = keine Bedingung verletzt.
    Nicht zusammenhängend: alle Komponenten. Sonst: Kanten mit x >= 1 zusammenziehen (das erhält die Existenz eines
    verletzten Schnitts) und alle verletzten Phasenschnitte von Stoer-Wagner sammeln."""
    e = np.asarray(kanten, dtype=int).reshape(-1, 2)
    x = np.asarray(x, dtype=float)
    positiv = x > eps
    teile = komponenten(n, e[positiv].tolist())
    if len(teile) > 1:
        return sorted({kleine_seite(n, t) for t in teile})
    w = np.zeros((n, n))
    np.add.at(w, (e[positiv, 0], e[positiv, 1]), x[positiv])
    w = w + w.T
    gruppen = [[v] for v in range(n)]
    lebt = np.ones(n, dtype=bool)
    weiter = True
    while weiter and lebt.sum() > 2:
        weiter = False
        zeilen, spalten = np.nonzero(np.triu(w, 1) >= 1 - 1e-7)
        for a, b in zip(zeilen.tolist(), spalten.tolist()):
            if lebt.sum() <= 2:
                break
            if lebt[a] and lebt[b] and w[a, b] >= 1 - 1e-7:
                w[a] += w[b]
                w[:, a] += w[:, b]
                w[a, a] = 0.0
                w[b] = 0.0
                w[:, b] = 0.0
                gruppen[a] += gruppen[b]
                lebt[b] = False
                weiter = True
    rest = np.nonzero(lebt)[0]
    gefunden = set()
    for wert, seite in _phasen(w[np.ix_(rest, rest)].copy(), [gruppen[i] for i in rest]):
        if wert < SCHWELLE and 1 < len(seite) < n - 1:
            gefunden.add(kleine_seite(n, seite))
    return sorted(gefunden)
