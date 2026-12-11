"""Gemeinsame Basis der Linie „Rundreise“: Instanzen, Abstände, Zufalls-Seeds.

Referenzfassung im Planungsordner. Jede Demo der Linie KOPIERT diese Datei als `<präfix>_basis.py` und `rr_rng.py` als `<präfix>_rng.py`
(kein Import über Ordnergrenzen) und prüft die Kopie mit einem Test gegen `rr_eingefroren.json`. Nicht je Demo ändern:
Wünsche an die Basis gehen in den Plan bzw. Baubericht.

Die Familien „gleich“, „cluster“, „gitter“, „netz“ erzeugen Punkte wie die Linie „Landschaften“ (`nbl_basis.rundtour_punkte`);
„cluster_eng“ ist neu (8 enge Haufen), weil die Vormessungen dort die größten Effekte fanden.

Koordinaten sind ganze Zahlen in 0..9999. Abstände sind AUFGERUNDETE ganze Zahlen (wie TSPLIB CEIL_2D): exakt auf jeder Plattform,
die Dreiecksungleichung bleibt erhalten (kaufmännisches Runden verletzt sie), exakte Löser rechnen ganzzahlig.
"""

import math

from ust_rng import SplitMix64

FAMILIEN = ("gleich", "cluster", "cluster_eng", "gitter", "netz")
FAMILIEN_TEXT = {
    "gleich": "gleichverteilt",
    "cluster": "geclustert",
    "cluster_eng": "enge Haufen",
    "gitter": "Gitter mit Rauschen",
    "netz": "Straßennetz (Orte entlang weniger Strecken)",
}
FELD = 10000
VOREINSTELLUNG_SEED = 35     # Zufalls-Seed, mit dem jede Demo startet
SERIEN_SEED_AB = 100000      # Messreihen der README
ABSTIMM_SEED_AB = 9000       # nur zum Abstimmen von Einstellungen, nie zum Messen


def instanz_seed(familie: str, n: int, seed: int) -> int:
    """Interner Seed des Generators je (Familie, n, Zufalls-Seed der Oberfläche)."""
    return 1_000_003 * (FAMILIEN.index(familie) + 1) + 7919 * n + 104_729 * seed + 12_345


def _klemme(v: float) -> int:
    return max(0, min(FELD - 1, int(round(v))))


def punkte(familie: str, n: int, seed: int = VOREINSTELLUNG_SEED) -> list:
    """n verschiedene Orte mit ganzzahligen Koordinaten."""
    if familie not in FAMILIEN:
        raise ValueError(f"unbekannte Familie: {familie}")
    rng = SplitMix64(instanz_seed(familie, n, seed))
    liste, gesehen = [], set()

    def nimm(x, y):
        p = (_klemme(x), _klemme(y))
        if p not in gesehen:
            gesehen.add(p)
            liste.append(p)

    if familie == "gleich":
        while len(liste) < n:
            nimm(rng.below(FELD), rng.below(FELD))
    elif familie in ("cluster", "cluster_eng"):
        eng = familie == "cluster_eng"
        zahl = 8 if eng else max(2, n // 10)
        streuung = 100.0 if eng else 400.0
        zentren = [(1000 + rng.below(8000), 1000 + rng.below(8000)) for _ in range(zahl)]
        while len(liste) < n:
            cx, cy = zentren[rng.below(zahl)]
            nimm(cx + streuung * rng.normal(), cy + streuung * rng.normal())
    elif familie == "gitter":
        seite = int(math.ceil(math.sqrt(n)))
        schritt = FELD // (seite + 1)
        zellen = [(i, j) for i in range(seite) for j in range(seite)]
        rng.shuffle(zellen)
        ruck = max(1, schritt // 4)
        for i, j in zellen:
            if len(liste) >= n:
                break
            nimm((i + 1) * schritt + rng.below(2 * ruck + 1) - ruck, (j + 1) * schritt + rng.below(2 * ruck + 1) - ruck)
        while len(liste) < n:  # nur falls Punkte zusammenfielen
            nimm(rng.below(FELD), rng.below(FELD))
    else:  # netz
        strecken = [((rng.below(FELD), rng.below(FELD)), (rng.below(FELD), rng.below(FELD))) for _ in range(5)]
        while len(liste) < n:
            (ax, ay), (bx, by) = strecken[rng.below(5)]
            t = rng.random()
            nimm(ax + t * (bx - ax) + 60.0 * rng.normal(), ay + t * (by - ay) + 60.0 * rng.normal())
    return liste


def abstand(p, q) -> int:
    """Euklidischer Abstand, aufgerundet (ganzzahlig gerechnet)."""
    d2 = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2
    r = math.isqrt(d2)
    return r if r * r == d2 else r + 1


def abstaende(orte: list) -> list:
    """Symmetrische Abstandsmatrix (Liste von Listen, int)."""
    n = len(orte)
    d = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d[i][j] = d[j][i] = abstand(orte[i], orte[j])
    return d


def tourlaenge(d: list, tour: list) -> int:
    """Länge der geschlossenen Tour."""
    return sum(d[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))
