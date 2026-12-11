"""Subtour-LP und exakter Löser der Linie „Rundreise“ auf HiGHS (highspy 1.16.1), symmetrisch und gerichtet.

HiGHS kann während der Suche keine Bedingungen nachladen. Darum: MIP lösen, Teilkreise verbieten, MIP NEU starten, bis
die Lösung eine einzige Rundreise ist. Vorher (trennung="mincut") wird das LP mit Mindestschnitt-Trennung ausgereizt.

„bewiesen“ heißt: HiGHS meldet optimal (ein Thread, relative Lücke 0), die Lösung ist EIN Kreis, und ihre nachgerechnete
Länge stimmt mit dem Zielwert überein. Alles andere gibt ehrlich bewiesen=False zurück.
Abstände: ganzzahlig und nichtnegativ.
"""

import math
import time
from dataclasses import dataclass

import highspy
import numpy as np

from ust_trennung import kleine_seite, komponenten, trenne

SEED = 0


def _matrix(d, gerichtet: bool) -> np.ndarray:
    """Abstandsmatrix als int64, geprüft: quadratisch, ganzzahlig, nichtnegativ, ohne gerichtet auch symmetrisch."""
    a = np.asarray(d)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("Abstandsmatrix muss quadratisch sein")
    g = np.rint(a).astype(np.int64)
    if not np.array_equal(g, a):
        raise ValueError("Abstände müssen ganzzahlig sein")
    g = g.copy()
    np.fill_diagonal(g, 0)
    if (g < 0).any():
        raise ValueError("Abstände dürfen nicht negativ sein")
    if not gerichtet and not np.array_equal(g, g.T):
        raise ValueError("asymmetrische Matrix: loese_gerichtet bzw. gerichtet=True benutzen")
    if len(g) < (2 if gerichtet else 3):
        raise ValueError("zu wenige Orte")
    return g


class Modell:
    """Grad-Modell der Rundreise mit gesammelten Subtour-Bedingungen (auch Baustein für einen eigenen Suchbaum).

    kanten: m x 2-Array. Ungerichtet: Paare (i < j), jeder Ort Grad 2. Gerichtet: Bögen (von, nach), je Ort ein Ausgang
    und ein Eingang. mengen: die Subtour-Bedingungen x(E(S)) <= |S| - 1."""

    def __init__(self, d, kanten=None, gerichtet: bool = False):
        self.d = _matrix(d, gerichtet)
        self.n = n = len(self.d)
        self.gerichtet = gerichtet
        if kanten is None:
            if gerichtet:
                e = [(i, j) for i in range(n) for j in range(n) if i != j]
            else:
                e = [(i, j) for i in range(n) for j in range(i + 1, n)]
        else:
            paare = [(int(i), int(j)) for i, j in kanten]
            if any(i == j or not (0 <= i < n and 0 <= j < n) for i, j in paare):
                raise ValueError("ungültige Kante")
            if not gerichtet:
                paare = [(min(i, j), max(i, j)) for i, j in paare]
            e = sorted(set(paare))
        self.kanten = np.array(e, dtype=int).reshape(-1, 2)
        self.mengen = []
        self._bekannt = set()

    @property
    def kosten(self) -> np.ndarray:
        """Länge je Kante."""
        return self.d[self.kanten[:, 0], self.kanten[:, 1]].astype(float)

    def behalte(self, maske) -> None:
        """Nur die Kanten mit maske = True behalten."""
        self.kanten = self.kanten[np.asarray(maske, dtype=bool)]

    def merke(self, menge) -> bool:
        """Subtour-Bedingung vormerken; False, wenn schon bekannt."""
        s = tuple(sorted(menge))
        if s in self._bekannt:
            return False
        self._bekannt.add(s)
        self.mengen.append(s)
        return True

    def lege_schnitt(self, h, menge) -> None:
        """Zeile x(E(S)) <= |S| - 1 in ein HiGHS-Modell einfügen."""
        drin = np.zeros(self.n, dtype=bool)
        drin[list(menge)] = True
        idx = np.nonzero(drin[self.kanten[:, 0]] & drin[self.kanten[:, 1]])[0]
        h.addRow(-highspy.kHighsInf, len(menge) - 1, len(idx), idx.astype(np.int32), np.ones(len(idx)))

    def baue(self, ganzzahlig: bool):
        """Neues HiGHS-Modell: Gradzeilen und alle gemerkten Subtour-Bedingungen."""
        m = len(self.kanten)
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("threads", 1)
        h.setOptionValue("random_seed", SEED)
        h.addVars(m, np.zeros(m), np.ones(m))
        alle = np.arange(m, dtype=np.int32)
        h.changeColsCost(m, alle, self.kosten)
        von, nach = self.kanten[:, 0], self.kanten[:, 1]
        for v in range(self.n):
            if self.gerichtet:
                for spalte in (von, nach):
                    idx = np.nonzero(spalte == v)[0]
                    h.addRow(1, 1, len(idx), idx.astype(np.int32), np.ones(len(idx)))
            else:
                idx = np.nonzero((von == v) | (nach == v))[0]
                h.addRow(2, 2, len(idx), idx.astype(np.int32), np.ones(len(idx)))
        for s in self.mengen:
            self.lege_schnitt(h, s)
        if ganzzahlig:
            h.changeColsIntegrality(m, alle, np.array([highspy.HighsVarType.kInteger] * m))
            h.setOptionValue("mip_rel_gap", 0.0)
            h.setOptionValue("mip_abs_gap", 1e-6)
        return h

    def teilkreise(self, x) -> list:
        """Komponenten der gewählten Kanten (x > 0,5) einer ganzzahligen Lösung."""
        return komponenten(self.n, self.kanten[np.asarray(x) > 0.5].tolist())

    def tour_aus(self, x) -> list:
        """Tour ab Ort 0 aus einer ganzzahligen Lösung, die genau ein Kreis ist (gerichtet: in Fahrtrichtung)."""
        adj = [[] for _ in range(self.n)]
        for i, j in self.kanten[np.asarray(x) > 0.5].tolist():
            adj[i].append(j)
            if not self.gerichtet:
                adj[j].append(i)
        grad = 1 if self.gerichtet else 2
        if any(len(a) != grad for a in adj):
            raise RuntimeError("Lösung verletzt die Gradbedingung")
        tour, vorher = [0], None
        for _ in range(self.n - 1):
            hier = tour[-1]
            if self.gerichtet:
                weiter = adj[hier][0]
            elif vorher is None:
                weiter = min(adj[hier])
            else:
                weiter = adj[hier][0] if adj[hier][0] != vorher else adj[hier][1]
            tour.append(weiter)
            vorher = hier
        if len(set(tour)) != self.n:
            raise RuntimeError("Lösung ist kein einzelner Kreis")
        return tour


def _unzulaessig(status) -> bool:
    return status in (highspy.HighsModelStatus.kInfeasible, highspy.HighsModelStatus.kUnboundedOrInfeasible)


@dataclass
class SubtourLP:
    """wert: LP mit allen Subtour-Bedingungen. grad_wert: nur Gradbedingungen. kanten, x, reduzierte_kosten gleich lang.
    mengen: die nachgeladenen Bedingungen. lp_laeufe: Zahl der LP-Lösungen."""

    wert: float
    grad_wert: float
    kanten: np.ndarray
    x: np.ndarray
    reduzierte_kosten: np.ndarray
    mengen: list
    lp_laeufe: int


def _lp_ausreizen(modell: Modell, ende=None):
    """LP lösen und Subtour-Bedingungen nachladen, bis keine verletzt ist (oder die Uhr `ende` überschritten ist).

    Rückgabe: dict(status "fertig" | "zeit" | "keine_tour", wert, grad_wert, x, rk, laeufe)."""
    h = modell.baue(False)
    grad_wert, laeufe, wert = None, 0, 0.0
    while True:
        h.run()
        laeufe += 1
        status = h.getModelStatus()
        if _unzulaessig(status):
            return dict(status="keine_tour", wert=wert, grad_wert=grad_wert, x=None, rk=None, laeufe=laeufe)
        if status != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(f"LP nicht gelöst: {status}")
        loesung = h.getSolution()
        x = np.array(loesung.col_value)
        rk = np.array(loesung.col_dual)
        wert = h.getObjectiveValue()
        if grad_wert is None:
            grad_wert = wert
        neu = [s for s in trenne(modell.n, modell.kanten, x) if modell.merke(s)]
        if not neu:
            return dict(status="fertig", wert=wert, grad_wert=grad_wert, x=x, rk=rk, laeufe=laeufe)
        if ende is not None and time.perf_counter() > ende:
            return dict(status="zeit", wert=wert, grad_wert=grad_wert, x=x, rk=rk, laeufe=laeufe)
        for s in neu:
            modell.lege_schnitt(h, s)


def subtour_lp(d, kanten=None, gerichtet: bool = False) -> SubtourLP:
    """Subtour-LP (jeder Ort Grad 2 bzw. 1 rein / 1 raus, 0 <= x <= 1, alle Subtour-Bedingungen).

    Der Wert ist eine untere Schranke (mit `kanten` nur für Touren auf diesen Kanten). ValueError, wenn unlösbar."""
    modell = Modell(d, kanten, gerichtet)
    r = _lp_ausreizen(modell)
    if r["status"] == "keine_tour":
        raise ValueError("das LP hat auf diesen Kanten keine Lösung")
    return SubtourLP(r["wert"], r["grad_wert"], modell.kanten, r["x"], r["rk"], list(modell.mengen), r["laeufe"])


@dataclass
class Loesung:
    """bewiesen: wert/tour sind optimal (mit `kanten`: optimal unter den Touren NUR auf diesen Kanten).
    wert, tour: beste bekannte Tour (ohne Beweis z. B. die Starttour; None, wenn keine bekannt).
    unten: untere Schranke. status: "optimal" | "zeitlimit" | "keine_tour" (bewiesen: auf diesen Kanten gibt es keine)
    | "widerspruch" (Löserergebnis schlechter als die Starttour, nicht als Beweis gewertet).
    wurzel: Wert des Subtour-LP (None bei trennung="ganz" oder Abbruch davor). knoten: MIP-Knoten von HiGHS.
    kanten_behalten: Kanten im MIP nach dem Streichen."""

    bewiesen: bool
    wert: int
    tour: list
    unten: float
    mip_laeufe: int
    schnitte: int
    lp_laeufe: int
    knoten: int
    wurzel: float
    kanten_behalten: int
    status: str


def _tourkanten(tour, gerichtet: bool) -> set:
    paare = zip(tour, tour[1:] + tour[:1])
    return {(a, b) if gerichtet or a < b else (b, a) for a, b in paare}


def loese(d, kanten=None, start=None, zeitlimit: float = 60.0, trennung: str = "mincut", gerichtet: bool = False,
          zweierkreise: int = 0) -> Loesung:
    """Kürzeste Rundreise exakt.

    kanten: nur diese Kanten dürfen benutzt werden. start: (Länge, Tour) als erste Lösung; mit trennung="mincut" werden
    dann Kanten gestrichen, die laut reduzierten Kosten in keiner so kurzen Tour vorkommen.
    zeitlimit in Sekunden (0: sofort zurück, nicht bewiesen). trennung: "mincut" (erst LP mit Mindestschnitt, dann
    MIP-Schleife) oder "ganz" (nur an ganzzahligen Lösungen trennen; dann kein Streichen).
    zweierkreise (nur gerichtet): Hin-und-zurück zwischen jedem Ort und so vielen nächsten Orten vorab verbieten."""
    if trennung not in ("mincut", "ganz"):
        raise ValueError(f"unbekannte Trennung: {trennung}")
    t0 = time.perf_counter()
    ende = t0 + zeitlimit
    modell = Modell(d, kanten, gerichtet)
    n, dist = modell.n, modell.d

    beste, beste_tour, start_kanten = None, None, set()
    if start is not None:
        beste, beste_tour = int(start[0]), [int(v) for v in start[1]]
        if sorted(beste_tour) != list(range(n)):
            raise ValueError("Starttour ist keine Tour")
        if sum(int(dist[beste_tour[i - 1], beste_tour[i]]) for i in range(n)) != beste:
            raise ValueError("Länge der Starttour stimmt nicht")
        start_kanten = _tourkanten(beste_tour, gerichtet)
        if not start_kanten <= {(a, b) for a, b in modell.kanten.tolist()}:
            raise ValueError("Starttour benutzt Kanten außerhalb der Kantenmenge")

    unten, mip, lp, knoten, wurzel = 0.0, 0, 0, 0, None

    def ergebnis(status, bewiesen=False):
        schranke = float(beste) if bewiesen else (unten if beste is None else min(unten, float(beste)))
        return Loesung(bewiesen, beste, beste_tour, schranke, mip, len(modell.mengen), lp, knoten, wurzel,
                       len(modell.kanten), status)

    if zeitlimit <= 0:
        return ergebnis("zeitlimit")

    if gerichtet and zweierkreise and n > 2:
        paar = (dist + dist.T).astype(float)
        np.fill_diagonal(paar, np.inf)
        for i in range(n):
            for j in np.argsort(paar[i], kind="stable")[: min(zweierkreise, n - 1)].tolist():
                modell.merke(tuple(sorted((i, j))))

    if trennung == "mincut":
        r = _lp_ausreizen(modell, ende)
        lp = r["laeufe"]
        if r["status"] == "keine_tour":
            if beste is not None:
                raise RuntimeError("LP unlösbar trotz Starttour")
            return ergebnis("keine_tour")
        unten = r["wert"]
        if r["status"] == "zeit":
            return ergebnis("zeitlimit")
        wurzel = r["wert"]
        if beste is not None:
            # Eine Tour mit einer Kante e (x_e = 0) kostet mindestens LP + reduzierte Kosten von e.
            maske = (r["rk"] <= beste - wurzel + 0.5) | (r["x"] > 1e-6)
            maske |= np.array([(a, b) in start_kanten for a, b in modell.kanten.tolist()])
            modell.behalte(maske)

    while True:
        rest = ende - time.perf_counter()
        if rest <= 0:
            return ergebnis("zeitlimit")
        h = modell.baue(True)
        h.setOptionValue("time_limit", float(rest))
        if beste_tour is not None:
            warm = _tourkanten(beste_tour, gerichtet)
            vorgabe = highspy.HighsSolution()
            vorgabe.col_value = [1.0 if (a, b) in warm else 0.0 for a, b in modell.kanten.tolist()]
            vorgabe.value_valid = True
            h.setSolution(vorgabe)
        h.run()
        mip += 1
        info = h.getInfo()
        knoten += max(0, int(info.mip_node_count))
        status = h.getModelStatus()
        if _unzulaessig(status):
            if beste is not None:
                raise RuntimeError("MIP unlösbar trotz bekannter Tour")
            return ergebnis("keine_tour")
        if status != highspy.HighsModelStatus.kOptimal:
            if math.isfinite(info.mip_dual_bound):
                unten = max(unten, info.mip_dual_bound)
            werte = np.array(h.getSolution().col_value)
            if len(werte) == len(modell.kanten) and np.all(np.abs(werte - np.rint(werte)) < 1e-6):
                try:  # vielleicht hat der abgebrochene Lauf schon eine echte, kürzere Tour
                    tour = modell.tour_aus(werte)
                except RuntimeError:
                    tour = None
                if tour is not None:
                    wert = int(sum(int(dist[tour[i], tour[(i + 1) % n]]) for i in range(n)))
                    if beste is None or wert < beste:
                        beste, beste_tour = wert, tour
            return ergebnis("zeitlimit")
        x = np.array(h.getSolution().col_value)
        ziel = h.getObjectiveValue()
        teile = modell.teilkreise(x)
        if len(teile) == 1:
            tour = modell.tour_aus(x)
            wert = int(sum(int(dist[tour[i], tour[(i + 1) % n]]) for i in range(n)))
            if abs(wert - ziel) > 0.5:
                raise RuntimeError(f"Zielwert {ziel} passt nicht zur Tourlänge {wert}")
            if (beste is not None and wert > beste) or wert < unten - 0.5:
                return ergebnis("widerspruch")
            beste, beste_tour = wert, tour
            return ergebnis("optimal", bewiesen=True)
        unten = max(unten, ziel if beste is None else min(ziel, beste))
        neu = [modell.merke(kleine_seite(n, t)) for t in teile]
        if not any(neu):
            raise RuntimeError("Teilkreis trotz vorhandener Bedingung")


def loese_gerichtet(d, start=None, zeitlimit: float = 60.0, kanten=None, zweierkreise: int = 10) -> Loesung:
    """Kürzeste Rundreise bei asymmetrischen Abständen; die Tour ist in Fahrtrichtung. `kanten` = erlaubte Bögen."""
    return loese(d, kanten=kanten, start=start, zeitlimit=zeitlimit, gerichtet=True, zweierkreise=zweierkreise)
