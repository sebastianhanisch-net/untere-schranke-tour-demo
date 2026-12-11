"""Untere Schranken über Bäume: minimaler Spannbaum, 1-Baum, Knotenpreise per Subgradient. Nur SYMMETRISCH.

1-Baum: Spannbaum ohne den Sonderort `wurzel` plus dessen zwei billigste Kanten. Mit Knotenpreisen pi kostet die Kante
(i, j) d_ij + pi_i + pi_j; jede Rundreise wird dadurch um genau 2*Summe(pi) teurer. Also ist
L(pi) = billigster 1-Baum - 2*Summe(pi) für JEDES pi eine untere Schranke. Das Maximum über pi ist die Held-Karp-Schranke.

Auf einem dünnen Graphen (Parameter `kanten`) ist der 1-Baum-Wert KEINE Schranke (der wahre 1-Baum kann billiger sein).
SciPy wird nur dort gebraucht (Spannbaum auf dem dünnen Graphen).
"""

from dataclasses import dataclass

import numpy as np

# Schrittregeln und ihre Voreinstellungen (abgestimmt bis n = 200, siehe PLAN-02)
VOREINSTELLUNG = {"fallend": 5.0, "polyak": (2.0, 50), "fest": 1.0}
AUFFRISCHEN = (0.1, 0.25, 0.45, 0.7)  # Anteile des Budgets, an denen der dünne Graph ergänzt wird


def _prim(d, pi, knoten):
    """Prim auf `knoten` mit Kosten d_ij + pi_i + pi_j. Rückgabe: Wert, Reihenfolge, Vorgänger-Feld (-1 = keiner)."""
    n = len(d)
    start = int(knoten[0])
    offen = np.zeros(n, dtype=bool)
    offen[knoten] = True
    offen[start] = False
    best = np.where(offen, d[start] + pi[start] + pi, np.inf)
    von = np.full(n, start)
    eltern = np.full(n, -1)
    reihenfolge = [start]
    wert = 0.0
    for _ in range(len(knoten) - 1):
        j = int(best.argmin())
        wert += best[j]
        eltern[j] = von[j]
        reihenfolge.append(j)
        offen[j] = False
        best[j] = np.inf
        zeile = d[j] + pi[j] + pi
        neu = offen & (zeile < best)
        best[neu] = zeile[neu]
        von[neu] = j
    return float(wert), reihenfolge, eltern


def spannbaum(d, knoten=None):
    """Minimaler Spannbaum auf allen Orten (oder nur `knoten`). Rückgabe: (Wert, Kantenliste [(von, nach), ...])."""
    a = np.asarray(d, dtype=float)
    knoten = list(range(len(a))) if knoten is None else list(knoten)
    wert, reihenfolge, eltern = _prim(a, np.zeros(len(a)), knoten)
    return wert, [(int(eltern[v]), v) for v in reihenfolge[1:]]


@dataclass
class EinsBaum:
    """schranke: Kosten mit Preisen minus 2*Summe(pi). kanten: n Kanten, die letzten zwei hängen an der Wurzel.
    grad: Grad je Ort. eltern/reihenfolge: der Prim-Baum OHNE die Wurzel (eltern = -1 für dessen Start und die Wurzel)."""

    schranke: float
    kanten: list
    grad: np.ndarray
    eltern: np.ndarray
    reihenfolge: list


def einsbaum(d, pi=None, wurzel: int = 0) -> EinsBaum:
    """Billigster 1-Baum mit Knotenpreisen `pi` (None = alle 0). Gleichstände: kleinere Nummer."""
    a = np.asarray(d, dtype=float)
    n = len(a)
    if n < 3:
        raise ValueError("1-Baum braucht mindestens 3 Orte")
    pi = np.zeros(n) if pi is None else np.asarray(pi, dtype=float)
    rest = [v for v in range(n) if v != wurzel]
    wert, reihenfolge, eltern = _prim(a, pi, rest)
    zeile = a[wurzel] + pi[wurzel] + pi
    zeile[wurzel] = np.inf
    e1 = int(zeile.argmin())
    w1 = zeile[e1]
    zeile[e1] = np.inf
    e2 = int(zeile.argmin())
    wert += w1 + zeile[e2]
    kanten = [(int(eltern[v]), v) for v in reihenfolge[1:]] + [(wurzel, e1), (wurzel, e2)]
    grad = np.zeros(n, dtype=int)
    for i, j in kanten:
        grad[i] += 1
        grad[j] += 1
    return EinsBaum(float(wert - 2 * pi.sum()), kanten, grad, eltern, reihenfolge)


def tour_aus_kanten(n: int, kanten) -> list:
    """Reihenfolge der Orte aus n Kanten, in denen jeder Ort Grad 2 hat und die EINEN Kreis bilden (ab Ort 0)."""
    adj = [[] for _ in range(n)]
    for i, j in kanten:
        adj[i].append(j)
        adj[j].append(i)
    tour, vorher = [0], max(adj[0])
    while len(tour) < n:
        hier = tour[-1]
        weiter = adj[hier][0] if adj[hier][0] != vorher else adj[hier][1]
        vorher = hier
        tour.append(weiter)
    return tour


def duenner_graph(d, k: int = 10, zusatz=(), wurzel: int = 0) -> list:
    """Kantenmenge für den Subgradienten auf großen Karten: k nächste Nachbarn, ein Spannbaum ohne die Wurzel
    (sichert den Zusammenhang) und die Kanten aus `zusatz`. Rückgabe: sortierte Liste (i, j) mit i < j."""
    a = np.asarray(d, dtype=float)
    n = len(a)
    b = a.copy()
    np.fill_diagonal(b, np.inf)
    naechste = np.argsort(b, axis=1, kind="stable")[:, : min(k, n - 1)]
    menge = {(min(i, int(j)), max(i, int(j))) for i in range(n) for j in naechste[i]}
    _, baum = spannbaum(a, [v for v in range(n) if v != wurzel])
    menge |= {(min(i, j), max(i, j)) for i, j in baum}
    menge |= {(min(int(i), int(j)), max(int(i), int(j))) for i, j in zusatz if i != j}
    return sorted(menge)


def _einsbaum_duenn(a, pi, wurzel, felder):
    """1-Baum, dessen Spannbaum nur die Kanten `felder` = (I, J) benutzt. Rückgabe: Wert und Grade."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import minimum_spanning_tree

    n = len(a)
    i, j = felder
    werte = a[i, j] + pi[i] + pi[j]
    versatz = 1.0 - werte.min()  # SciPy liest eine 0 als „keine Kante“: alles auf >= 1 schieben
    baum = minimum_spanning_tree(csr_matrix((werte + versatz, (i, j)), shape=(n, n))).tocoo()
    if baum.nnz != n - 2:
        raise ValueError("dünner Graph ist ohne den Sonderort nicht zusammenhängend")
    zeile = a[wurzel] + pi[wurzel] + pi
    zeile[wurzel] = np.inf
    zwei = np.argsort(zeile, kind="stable")[:2]
    grad = np.bincount(baum.row, minlength=n) + np.bincount(baum.col, minlength=n)
    grad[wurzel] += 2
    grad[zwei] += 1
    wert = baum.data.sum() - versatz * (n - 2) + zeile[zwei].sum() - 2 * pi.sum()
    return float(wert), grad


@dataclass
class Lauf:
    """Ergebnis des Subgradienten.

    schranke: beste GÜLTIGE untere Schranke. pi: die zugehörigen Preise.
    verlauf: bester Wert nach jedem 1-Baum (Länge = schritte; dicht monoton). Auf dünnem Graphen sind das keine Schranken
    (und nach dem Auffrischen beginnt der Bestwert neu).
    tour: die Rundreise, falls ein 1-Baum eine war (dann ist sie die kürzeste); sonst None.
    duenn: nur bei `kanten`: bester Wert auf dem dünnen Graphen (KEINE Schranke); schranke ist dann der volle 1-Baum mit pi.
    benutzt: Zahl der berechneten 1-Bäume. schritte_pi / schritte_wert: nur bei merke=True, je Schritt Preise und Wert."""

    schranke: float
    pi: np.ndarray
    verlauf: list
    tour: list
    duenn: float
    benutzt: int
    schritte_pi: list
    schritte_wert: list


def subgradient(d, schritte: int, regel: str = "fallend", obere=None, par=None, wurzel: int = 0, pi0=None,
                kanten=None, auffrischen=AUFFRISCHEN, merke: bool = False) -> Lauf:
    """Knotenpreise suchen, die die 1-Baum-Schranke heben: pi_i += t * (Grad_i - 2).

    regel "fallend": t = par * (erster Wert / n) * (1 - k/schritte)^2 (par = Faktor, Voreinstellung 5). Hängt am Budget:
                     ein abgebrochener Lauf ist NICHT der kürzere Lauf.
    regel "polyak":  t = lam * (obere - L) / |g|^2; par = (lam, Geduld), Voreinstellung (2, 50); lam wird nach `Geduld`
                     Schritten ohne Gewinn halbiert; `obere` = Länge einer Tour.
    regel "fest":    t = par (Voreinstellung 1), ohne Glättung (für das Handbeispiel).
    Bei "fallend" und "polyak" ist die Richtung geglättet: 0,7 * g + 0,3 * g_alt.
    kanten: dünner Graph (z. B. aus `duenner_graph`), für große n; an den Anteilen `auffrischen` kommen die Kanten eines
    vollen Spannbaums mit den aktuellen Preisen dazu."""
    if regel not in VOREINSTELLUNG:
        raise ValueError(f"unbekannte Regel: {regel}")
    if regel == "polyak" and obere is None:
        raise ValueError("polyak braucht `obere` (Länge einer Tour)")
    if schritte < 1:
        raise ValueError("mindestens ein Schritt")
    a = np.asarray(d, dtype=float)
    n = len(a)
    par = VOREINSTELLUNG[regel] if par is None else par
    lam, geduld = par if regel == "polyak" else (None, None)
    pi = np.zeros(n) if pi0 is None else np.array(pi0, dtype=float)

    menge, felder, marken = None, None, set()

    def als_felder():
        arr = np.array(sorted(e for e in menge if wurzel not in e))
        return arr[:, 0], arr[:, 1]

    if kanten is not None:
        menge = {(min(int(i), int(j)), max(int(i), int(j))) for i, j in kanten if i != j}
        felder = als_felder()
        marken = {int(f * schritte) for f in auffrischen} - {0}

    best, best_pi, verlauf, tour = -np.inf, pi.copy(), [], None
    g_alt, einheit, ohne, benutzt = None, None, 0, 0
    schritte_pi, schritte_wert = ([], []) if merke else (None, None)
    for k in range(schritte):
        if kanten is None:
            baum = einsbaum(a, pi, wurzel)
            w, grad = baum.schranke, baum.grad
        else:
            if k in marken:
                _, _, eltern = _prim(a, pi, [v for v in range(n) if v != wurzel])
                menge |= {(min(v, int(p)), max(v, int(p))) for v, p in enumerate(eltern) if p >= 0}
                felder = als_felder()
                best, ohne = -np.inf, 0  # Werte auf dem alten Graphen sind nicht vergleichbar
            w, grad = _einsbaum_duenn(a, pi, wurzel, felder)
        benutzt += 1
        if merke:
            schritte_pi.append(pi.copy())
            schritte_wert.append(w)
        if einheit is None:
            einheit = w / n
        if w > best + 1e-9:
            best, best_pi, ohne = w, pi.copy(), 0
        else:
            ohne += 1
        g = grad - 2
        if not g.any():
            best, best_pi = max(best, w), pi.copy()
            if kanten is None:
                tour = tour_aus_kanten(n, baum.kanten)
            verlauf += [best] * (schritte - k)
            break
        verlauf.append(best)
        if regel == "fest":
            richtung = g
            t = par
        else:
            richtung = g if g_alt is None else 0.7 * g + 0.3 * g_alt
            if regel == "polyak":
                if ohne >= geduld:
                    lam *= 0.5
                    ohne = 0
                t = lam * max(obere - w, 0.0) / float((g * g).sum())
            else:
                t = par * einheit * (1 - k / schritte) ** 2
        g_alt = g
        pi = pi + t * richtung

    if kanten is None:
        return Lauf(float(best), best_pi, verlauf, tour, None, benutzt, schritte_pi, schritte_wert)
    voll = einsbaum(a, best_pi, wurzel).schranke
    return Lauf(voll, best_pi, verlauf, None, float(best), benutzt, schritte_pi, schritte_wert)
