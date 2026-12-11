"""Erzeugt bzw. prüft rr_kern_eingefroren.json: feste Ergebnisse der gemeinsamen Module auf kleinen Karten.

Aufruf: rr_kern_eingefroren.py [--check]

Eine Demo prüft ihre Kopien so (diese Datei und die JSON mitkopieren, nur die Abschnitte der kopierten Module):

    import json, rr_kern_eingefroren as E
    soll = json.loads(E.DATEI.read_text(encoding="utf-8"))
    assert E.vergleiche(soll["suche"], E.abschnitt_suche(tbn_basis, tbn_suche)) == []

Ganze Zahlen und Listen müssen exakt stimmen; Kommazahlen mit relativer Toleranz 1e-4 (LP-Werte und Subgradient),
die Werte auf dem dünnen Graphen (hängen an der Gleichstandsregel von SciPy) mit 5e-3.
"""
import json
import math
import sys
from pathlib import Path

DATEI = Path(__file__).resolve().parent / "rr_kern_eingefroren.json"
FAMILIEN = ("gleich", "cluster", "cluster_eng", "gitter", "netz")


def _karte(basis, familie, n):
    return basis.abstaende(basis.punkte(familie, n, 35))


def abschnitt_suche(basis, suche) -> dict:
    """rr_suche: Nachbarlisten, Starttouren, Lokalsuche, ILS (alles ganzzahlig)."""
    aus = {}
    for familie in FAMILIEN:
        d = _karte(basis, familie, 60)
        nn = suche.naechster_nachbar(d, 0)
        gier = suche.greedy_tour(d)
        ab = suche.lokalsuche(d, nn)
        a = suche.ils(d, kicks=100, seed=1)
        b = suche.ils(d, zuege=20000, seed=2, start=gier, schwelle=0.001, segment_max=100)
        aus[familie] = {
            "nachbarn_0": suche.nachbarlisten(d, 5)[0],
            "naechster_nachbar": suche.laenge(d, nn),
            "greedy": suche.laenge(d, gier),
            "greedy_seed7": suche.laenge(d, suche.greedy_tour(d, 7)),
            "zufallstour": suche.laenge(d, suche.zufallstour(60, 3)),
            "lokalsuche": [ab.laenge, ab.bewertet, ab.zuege],
            "ils_kicks": [a.laenge, a.bewertet, a.kicks],
            "ils_zuege_schwelle": [b.laenge, b.bewertet, b.kicks],
            "ils_tour": suche.ils(_karte(basis, familie, 12), kicks=30, seed=4).tour,
        }
    return aus


def abschnitt_baum(basis, baum) -> dict:
    """rr_baum: Spannbaum, 1-Baum, Subgradient (dicht und dünn)."""
    aus = {}
    for familie in FAMILIEN:
        d = _karte(basis, familie, 40)
        mst = baum.spannbaum(d)[0]
        eins = baum.einsbaum(d)
        graph = baum.duenner_graph(d, 8)
        aus[familie] = {
            "spannbaum": int(mst),
            "einsbaum": int(eins.schranke),
            "einsbaum_grade": [int(g) for g in eins.grad],
            "fallend_300": float(baum.subgradient(d, 300).schranke),
            "polyak_300": float(baum.subgradient(d, 300, "polyak", obere=2 * mst).schranke),
            "duenn_kanten": len(graph),
            "duenn_300_band": float(baum.subgradient(d, 300, kanten=graph).schranke),
        }
    return aus


def abschnitt_zuordnung(basis, zuordnung) -> dict:
    """rr_zuordnung: symmetrische Karten und eine asymmetrische Matrix, mit und ohne Gleichstandsbrecher."""
    aus = {}
    for familie in FAMILIEN:
        d = _karte(basis, familie, 30)
        wert, kreise = zuordnung.zuordnung(d)
        mit = zuordnung.zuordnung(d, 7)
        aus[familie] = {"wert": wert, "kreise": kreise, "wert_brecher": mit[0], "kreise_brecher": mit[1]}
    wert, kreise = zuordnung.zuordnung(_schief(basis, 20))
    aus["asymmetrisch"] = {"wert": wert, "kreise": kreise}
    return aus


def _schief(basis, n):
    """Asymmetrische Matrix: Abstand der Karte plus ein richtungsabhängiger Zuschlag."""
    d = _karte(basis, "gleich", n)
    return [[0 if i == j else d[i][j] + (37 * i + 101 * j) % 1999 for j in range(n)] for i in range(n)]


def abschnitt_trennung(trennung) -> dict:
    """rr_trennung: zwei Dreiecke ohne Verbindung, dieselben mit schwacher Brücke, und eine zulässige Lösung."""
    kanten = [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (0, 3), (1, 4)]
    return {
        "zwei_kreise": [list(s) for s in trennung.trenne(6, kanten, [1, 1, 1, 1, 1, 1, 0, 0])],
        "schmale_bruecke": [list(s) for s in trennung.trenne(6, kanten, [0.7, 1, 0.7, 0.7, 1, 0.7, 0.6, 0.6])],
        "zulaessig": [list(s) for s in trennung.trenne(6, kanten, [0, 1, 1, 0, 1, 1, 1, 1])],
    }


def abschnitt_loeser(basis, loeser) -> dict:
    """rr_loeser: Subtour-LP, Optimum, Optimum auf einer Kantenmenge, gerichtetes Optimum."""
    aus = {}
    for familie in FAMILIEN:
        d = _karte(basis, familie, 30)
        lp = loeser.subtour_lp(d)
        alle = list(range(30))
        # feste Kantenmenge: je Ort die 4 nächsten, dazu die Tour in Reihenfolge der Nummern (damit es eine gibt)
        menge = {(i, j) for i in alle for j in sorted((v for v in alle if v != i), key=lambda v: (d[i][v], v))[:4]}
        menge |= {(i, (i + 1) % 30) for i in alle}
        r = loeser.loese(d)
        e = loeser.loese(d, kanten=menge)
        assert r.bewiesen and e.bewiesen
        aus[familie] = {"grad_lp": float(lp.grad_wert), "subtour_lp": float(lp.wert), "optimum": r.wert,
                        "optimum_kantenmenge": e.wert}
    g = loeser.loese_gerichtet(_schief(basis, 20))
    assert g.bewiesen
    aus["gerichtet"] = {"optimum": g.wert}
    return aus


def vergleiche(soll, ist, pfad="") -> list:
    """Abweichungen zwischen eingefrorenen und neu gerechneten Werten als Liste von Texten (leer = gleich)."""
    if isinstance(soll, dict):
        if not isinstance(ist, dict) or set(soll) != set(ist):
            return [f"{pfad}: andere Schlüssel"]
        return [f for k in soll for f in vergleiche(soll[k], ist[k], f"{pfad}/{k}")]
    if isinstance(soll, float):
        tol = 5e-3 if pfad.endswith("_band") else 1e-4
        return [] if math.isclose(soll, ist, rel_tol=tol) else [f"{pfad}: {soll} gegen {ist}"]
    return [] if soll == ist else [f"{pfad}: {soll} gegen {ist}"]


def berechne() -> dict:
    """Alle Abschnitte mit den Modulen dieses Ordners."""
    import rr_basis
    import rr_baum
    import rr_loeser
    import rr_suche
    import rr_trennung
    import rr_zuordnung

    return {
        "suche": abschnitt_suche(rr_basis, rr_suche),
        "baum": abschnitt_baum(rr_basis, rr_baum),
        "zuordnung": abschnitt_zuordnung(rr_basis, rr_zuordnung),
        "trennung": abschnitt_trennung(rr_trennung),
        "loeser": abschnitt_loeser(rr_basis, rr_loeser),
    }


if __name__ == "__main__":
    sys.path.insert(0, str(DATEI.parent))
    neu = json.loads(json.dumps(berechne()))
    if "--check" in sys.argv:
        funde = vergleiche(json.loads(DATEI.read_text(encoding="utf-8")), neu)
        for f in funde:
            print(f)
        print(f"GESAMT: {len(neu)} Abschnitte, {len(funde)} Fehler")
        sys.exit(1 if funde else 0)
    DATEI.write_text(json.dumps(neu, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {DATEI.name}")
