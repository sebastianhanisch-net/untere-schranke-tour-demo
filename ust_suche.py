"""Lokalsuche der Linie „Rundreise“: Nachbarlisten, Starttouren, 2-opt + Or-opt mit Nachbarliste, Iterated Local Search.

Nur für SYMMETRISCHE, ganzzahlige Abstände. Alles deterministisch (Zufall nur aus SplitMix64).

Zähleinheit „bewerteter Zug“: jede berechnete Längenänderung zählt 1 (2-opt: ein Partner c; Or-opt: ein Paar aus
Teilstück und Einfügekante, beide Richtungen des Teilstücks zusammen).

Zugmenge der Listensuche (wichtig für jede Aussage „lokales Optimum“):
* 2-opt: neue Kante (a, c) mit c in der Liste von a und d(a,c) < d(a,b), wobei (a,b) die entfernte Kante an a ist.
* Or-opt: Teilstück aus 1 bis 3 Orten an eine andere Stelle, wahlweise umgedreht; ein Ende e bekommt als neuen Nachbarn
  ein c aus seiner Liste mit d(e,c) < Gewinn des Herausnehmens.
Zu lange Kandidaten werden ÜBERSPRUNGEN, nicht abgebrochen: die Liste darf unsortiert sein (z. B. nach Alpha-Nähe).
"""

from collections import deque
from dataclasses import dataclass

import numpy as np

from ust_rng import SplitMix64


def als_liste(d) -> list:
    """Abstandsmatrix als Liste von Listen mit ganzen Zahlen (nimmt Liste oder numpy-Array, prüft Ganzzahligkeit)."""
    if isinstance(d, list) and len(d) > 1 and isinstance(d[0], list) and type(d[0][-1]) is int:
        return d
    a = np.asarray(d)
    if not np.issubdtype(a.dtype, np.integer):
        g = np.rint(a)
        if not np.array_equal(g, a):
            raise ValueError("Abstände müssen ganzzahlig sein")
        a = g
    return a.astype(np.int64).tolist()


def laenge(d, tour) -> int:
    """Länge der geschlossenen Tour."""
    return int(sum(d[tour[i - 1]][tour[i]] for i in range(len(tour))))


def nachbarlisten(d, k: int = 10) -> list:
    """Je Ort die k nächsten anderen Orte, aufsteigend nach Abstand (Gleichstand: kleinere Nummer zuerst)."""
    a = np.array(d, dtype=np.int64)
    n = len(a)
    np.fill_diagonal(a, np.iinfo(np.int64).max)
    return np.argsort(a, axis=1, kind="stable")[:, : max(0, min(k, n - 1))].tolist()


# ---------------------------------------------------------------- Starttouren
def naechster_nachbar(d, start: int = 0) -> list:
    """Tour „immer zum nächsten noch nicht besuchten Ort“ ab `start` (Gleichstand: kleinere Nummer)."""
    a = np.asarray(d, dtype=np.int64)
    n = len(a)
    frei = np.ones(n, dtype=bool)
    frei[start] = False
    tour = [int(start)]
    gross = np.iinfo(np.int64).max
    for _ in range(n - 1):
        v = int(np.where(frei, a[tour[-1]], gross).argmin())
        frei[v] = False
        tour.append(v)
    return tour


def greedy_tour(d, gleichstand_seed=None) -> list:
    """Gierige Kantenwahl: kürzeste Kante zuerst, Grad höchstens 2, kein vorzeitiger Kreis.

    Gleich lange Kanten: ohne `gleichstand_seed` in der Reihenfolge (i, j); mit Seed in zufälliger Reihenfolge."""
    a = np.asarray(d, dtype=np.int64)
    n = len(a)
    if n < 3:
        return list(range(n))
    oben_i, oben_j = np.triu_indices(n, 1)
    w = a[oben_i, oben_j]
    if gleichstand_seed is None:
        folge = np.argsort(w, kind="stable")
    else:
        rng = SplitMix64(gleichstand_seed)
        zusatz = np.array([rng.next_u64() for _ in range(len(w))], dtype=np.uint64)
        folge = np.lexsort((zusatz, w))
    eltern = list(range(n))
    grad = [0] * n
    adj = [[] for _ in range(n)]

    def wurzel(x):
        while eltern[x] != x:
            eltern[x] = eltern[eltern[x]]
            x = eltern[x]
        return x

    zahl = 0
    for i, j in zip(oben_i[folge].tolist(), oben_j[folge].tolist()):
        if grad[i] < 2 and grad[j] < 2:
            wi, wj = wurzel(i), wurzel(j)
            if wi != wj:
                eltern[wi] = wj
                grad[i] += 1
                grad[j] += 1
                adj[i].append(j)
                adj[j].append(i)
                zahl += 1
                if zahl == n - 1:
                    break
    e1, e2 = [i for i in range(n) if grad[i] == 1]
    adj[e1].append(e2)
    adj[e2].append(e1)
    tour, vorher = [0], -1
    while len(tour) < n:
        hier = tour[-1]
        weiter = adj[hier][0] if adj[hier][0] != vorher else adj[hier][1]
        vorher = hier
        tour.append(weiter)
    return tour


def zufallstour(n: int, seed: int) -> list:
    """Zufällige Reihenfolge der Orte 0..n-1."""
    tour = list(range(n))
    SplitMix64(seed).shuffle(tour)
    return tour


# ---------------------------------------------------------------- Lokalsuche
class Suche:
    """Zustand der Listensuche: Tour, Positionen, Länge, Zähler und Protokoll zum Rückgängigmachen.

    Erster verbessernder Zug, Warteschlange über Orte mit geänderten Kanten („don't look bits“).
    Attribute: t (Tour), laenge, bewertet (bewertete Züge), zuege (ausgeführte Züge), bei_zug (optionaler Aufruf
    `bei_zug(suche)` nach jedem ausgeführten Zug, z. B. für eine Schritt-Anzeige)."""

    def __init__(self, d, nachbarn=None, k: int = 10):
        self.D = als_liste(d)
        self.n = len(self.D)
        self.nb = nachbarlisten(self.D, k) if nachbarn is None else nachbarn
        self.bewertet = 0
        self.zuege = 0
        self.bei_zug = None
        self.protokoll = []
        self.drin = [False] * self.n
        self.setze(range(self.n))

    def setze(self, tour) -> None:
        """Neue Tour laden (muss jeden Ort genau einmal enthalten)."""
        t = [int(v) for v in tour]
        if len(t) != self.n or len(set(t)) != self.n or min(t) != 0 or max(t) != self.n - 1:
            raise ValueError("keine Tour: jeder Ort muss genau einmal vorkommen")
        self.t = t
        self.pos = [0] * self.n
        for i, v in enumerate(t):
            self.pos[v] = i
        self.laenge = laenge(self.D, t)
        self.protokoll = []

    def _spiegeln(self, i: int, j: int) -> None:
        """Genau die Positionen i..j (vorwärts, zyklisch) umdrehen."""
        t, pos = self.t, self.pos
        if i <= j:
            stueck = t[i : j + 1]
            stueck.reverse()
            t[i : j + 1] = stueck
            for v in stueck:
                pos[v] = i
                i += 1
        else:
            n = self.n
            stueck = t[i:] + t[: j + 1]
            stueck.reverse()
            for v in stueck:
                t[i] = v
                pos[v] = i
                i += 1
                if i == n:
                    i = 0

    def drehe(self, i: int, j: int) -> None:
        """Positionen i..j umdrehen und für `zurueck` merken."""
        self._spiegeln(i, j)
        self.protokoll.append((i, j))

    def zurueck(self) -> None:
        """Alle Umkehrungen seit dem letzten Leeren des Protokolls rückgängig machen (die Länge setzt der Aufrufer)."""
        for i, j in reversed(self.protokoll):
            self._spiegeln(i, j)
        self.protokoll.clear()

    def zug_2opt(self, a: int):
        """Ersten verbessernden 2-opt-Zug am Ort a ausführen; Rückgabe: berührte Orte oder None."""
        D, t, pos, n = self.D, self.t, self.pos, self.n
        Da = D[a]
        for r in (1, -1):
            b = t[(pos[a] + r) % n]
            dab = Da[b]
            Db = D[b]
            for c in self.nb[a]:
                dac = Da[c]
                if dac >= dab:
                    continue  # zu lang: überspringen, NICHT abbrechen
                d = t[(pos[c] + r) % n]
                if c == b or d == a or c == a:
                    continue
                self.bewertet += 1
                delta = dac + Db[d] - dab - D[c][d]
                if delta < 0:
                    if r == 1:
                        i, j = pos[b], pos[c]
                    else:
                        i, j = pos[c], pos[b]
                    if 2 * ((j - i) % n + 1) > n:  # die kürzere Seite drehen
                        i, j = (j + 1) % n, (i - 1) % n
                    self.drehe(i, j)
                    self.laenge += delta
                    return (a, b, c, d)
        return None

    def zug_oropt(self, a: int):
        """Ersten verbessernden Or-opt-Zug mit einem Teilstück ausführen, das bei a beginnt oder endet."""
        D, t, pos, n = self.D, self.t, self.pos, self.n
        for lang in (1, 2, 3):
            if lang > n - 3:
                break
            for r in (1, -1) if lang > 1 else (1,):
                i = pos[a] if r == 1 else (pos[a] - lang + 1) % n
                s1 = t[i]
                s2 = t[(i + lang - 1) % n]
                p = t[(i - 1) % n]
                q = t[(i + lang) % n]
                gewinn = D[p][s1] + D[s2][q] - D[p][q]
                if gewinn <= 0:
                    continue
                for ende in (s1, s2) if lang > 1 else (s1,):
                    De = D[ende]
                    for c in self.nb[ende]:
                        if De[c] >= gewinn:
                            continue  # zu lang: überspringen, NICHT abbrechen
                        if (pos[c] - i) % n < lang:
                            continue  # c liegt im Teilstück
                        for r2 in (1, -1):
                            d = t[(pos[c] + r2) % n]
                            if (pos[d] - i) % n < lang:
                                continue
                            self.bewertet += 1
                            x, y = (c, d) if r2 == 1 else (d, c)
                            basis = D[x][y]
                            vorw = D[x][s1] + D[s2][y] - basis
                            rueck = D[x][s2] + D[s1][y] - basis
                            if (vorw if vorw < rueck else rueck) < gewinn:
                                umdrehen = rueck < vorw
                                self.verschiebe(i, lang, x, y, umdrehen)
                                self.laenge += (rueck if umdrehen else vorw) - gewinn
                                return (p, q, s1, s2, x, y)
        return None

    def verschiebe(self, i: int, lang: int, x: int, y: int, umdrehen: bool) -> None:
        """Teilstück auf den Positionen i..i+lang-1 zwischen x und y (y folgt x) setzen, als 2 oder 3 Umkehrungen."""
        n, pos = self.n, self.pos
        ende = (i + lang - 1) % n
        m = (pos[x] - ende) % n  # Länge des Stücks hinter dem Teilstück bis x
        if m <= n - lang - m:
            self.drehe(i, pos[x])
            self.drehe(i, (i + m - 1) % n)
            if not umdrehen:
                self.drehe((i + m) % n, (i + m + lang - 1) % n)
        else:
            py = pos[y]
            self.drehe(py, ende)
            self.drehe((py + lang) % n, ende)
            if not umdrehen:
                self.drehe(py, (py + lang - 1) % n)

    def optimiere(self, orte) -> int:
        """Warteschlange mit `orte` abarbeiten, bis sie leer ist; Rückgabe: Zahl der ausgeführten Züge."""
        warte = deque()
        drin = self.drin
        for v in orte:
            if not drin[v]:
                drin[v] = True
                warte.append(v)
        zahl = 0
        while warte:
            a = warte.popleft()
            drin[a] = False
            while True:
                z = self.zug_2opt(a) or self.zug_oropt(a)
                if z is None:
                    break
                zahl += 1
                self.zuege += 1
                if self.bei_zug is not None:
                    self.bei_zug(self)
                for v in z:
                    if v != a and not drin[v]:
                        drin[v] = True
                        warte.append(v)
        return zahl

    def bis_zum_stillstand(self) -> None:
        """Alle Orte abarbeiten, bis ein ganzer Durchgang keinen Zug mehr findet (echtes lokales Optimum der Zugmenge)."""
        while self.optimiere(list(self.t)):
            pass


@dataclass
class Abstieg:
    """Ergebnis einer Lokalsuche bis zum Stillstand."""

    tour: list
    laenge: int
    bewertet: int  # bewertete Züge
    zuege: int  # ausgeführte Züge


def lokalsuche(d, tour, nachbarn=None, k: int = 10) -> Abstieg:
    """2-opt + Or-opt mit Nachbarliste, bis kein Zug der Zugmenge mehr verbessert."""
    s = Suche(d, nachbarn, k)
    s.setze(tour)
    s.bis_zum_stillstand()
    return Abstieg(list(s.t), s.laenge, s.bewertet, s.zuege)


# ---------------------------------------------------------------- Iterated Local Search
class Ils:
    """Iterated Local Search, Schritt für Schritt (`kick()`).

    Kick = Double Bridge auf zwei benachbarten kurzen Teilstücken: a B C e wird a C B e.
    schwelle = 0: nur eine echte Verbesserung wird behalten. schwelle > 0 (z. B. 0.001): behalten wird jede Tour bis
    (1 + schwelle) mal Bestwert; die beste Tour bleibt gespeichert.
    Attribute: beste (Länge), beste_tour, aktuell, kicks, bewertet, verlauf [(kicks, bewertet, beste), ...]."""

    def __init__(self, d, nachbarn=None, start=None, seed: int = 0, schwelle: float = 0.0, segment_max: int = 30,
                 k: int = 10):
        self.rng = SplitMix64(seed)
        s = Suche(d, nachbarn, k)
        if start is None:
            start = naechster_nachbar(s.D, self.rng.below(s.n))
        s.setze(start)
        s.bis_zum_stillstand()
        s.protokoll.clear()
        self.suche = s
        self.schwelle = schwelle
        self.segment = max(1, min(segment_max, (s.n - 2) // 2))
        self.aktuell = self.beste = s.laenge
        self.beste_tour = list(s.t)
        self.kicks = 0
        self.verlauf = [(0, s.bewertet, self.beste)]

    @property
    def bewertet(self) -> int:
        """Bisher bewertete Züge (einschließlich des ersten Abstiegs)."""
        return self.suche.bewertet

    def _tritt(self) -> list:
        """Zufälligen Double-Bridge-Kick ausführen; Rückgabe: die sechs Orte an den neuen Kanten."""
        s = self.suche
        D, t, n = s.D, s.t, s.n
        i = self.rng.below(n)
        l1 = 1 + self.rng.below(self.segment)
        l2 = 1 + self.rng.below(self.segment)
        a = t[i]
        b1, b2 = t[(i + 1) % n], t[(i + l1) % n]
        c1, c2 = t[(i + l1 + 1) % n], t[(i + l1 + l2) % n]
        e = t[(i + l1 + l2 + 1) % n]
        s.laenge += D[a][c1] + D[c2][b1] + D[b2][e] - D[a][b1] - D[b2][c1] - D[c2][e]
        von, bis = (i + 1) % n, (i + l1 + l2) % n
        s.drehe(von, bis)
        s.drehe(von, (von + l2 - 1) % n)
        s.drehe((von + l2) % n, bis)
        return [a, b1, b2, c1, c2, e]

    def kick(self) -> bool:
        """Ein Kick mit Reparatur; Rückgabe: wurde das Ergebnis behalten?"""
        s = self.suche
        self.kicks += 1
        if s.n < 4:
            return False
        s.optimiere(self._tritt())
        neu = s.laenge
        behalten = neu <= self.beste * (1 + self.schwelle) if self.schwelle > 0 else neu < self.aktuell
        if behalten:
            self.aktuell = neu
            s.protokoll.clear()
            if neu < self.beste:
                self.beste = neu
                self.beste_tour = list(s.t)
                self.verlauf.append((self.kicks, s.bewertet, neu))
        else:
            s.zurueck()
            s.laenge = self.aktuell
        return behalten


@dataclass
class IlsLauf:
    """Ergebnis eines ILS-Laufs. verlauf: (kicks, bewertete Züge, Länge) beim Start und bei jeder neuen Bestlänge."""

    tour: list
    laenge: int
    kicks: int
    bewertet: int
    verlauf: list


def ils(d, kicks=None, zuege=None, nachbarn=None, start=None, seed: int = 0, schwelle: float = 0.0,
        segment_max: int = 30, k: int = 10, bei_verbesserung=None) -> IlsLauf:
    """Iterated Local Search mit Budget in Kicks ODER in bewerteten Zügen (genau eines angeben).

    start=None: nächster Nachbar von einem zufälligen Ort. Bei Budget in Zügen darf der letzte Kick das Budget
    überschreiten. `bei_verbesserung(kicks, bewertet, laenge)` wird bei jeder neuen Bestlänge aufgerufen."""
    if (kicks is None) == (zuege is None):
        raise ValueError("genau eines von kicks und zuege angeben")  # lint-ok: ascii-umlaut (zuege = Name des Parameters)
    lauf = Ils(d, nachbarn, start, seed, schwelle, segment_max, k)
    if bei_verbesserung is not None:
        bei_verbesserung(*lauf.verlauf[0])
    while True:
        if kicks is not None:
            if lauf.kicks >= kicks:
                break
        elif lauf.bewertet >= zuege or lauf.kicks >= zuege:  # zweite Bedingung: nie endlos bei winzigen Karten
            break
        vorher = lauf.beste
        lauf.kick()
        if bei_verbesserung is not None and lauf.beste < vorher:
            bei_verbesserung(*lauf.verlauf[-1])
    return IlsLauf(list(lauf.beste_tour), lauf.beste, lauf.kicks, lauf.bewertet, list(lauf.verlauf))


def wert_bei(verlauf, kicks=None, zuege=None):
    """Beste Länge nach `kicks` Kicks bzw. `zuege` bewerteten Zügen aus einem Verlauf (None: noch kein Wert).

    Ein Kick zählt erst, wenn er ganz fertig ist."""
    spalte, grenze = (0, kicks) if kicks is not None else (1, zuege)
    wert = None
    for eintrag in verlauf:
        if eintrag[spalte] > grenze:
            break
        wert = eintrag[2]
    return wert
