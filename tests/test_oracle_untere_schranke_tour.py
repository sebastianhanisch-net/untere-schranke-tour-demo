"""Orakel gegen die Definition: jede Schranke wird auf kleinen Karten unabhängig von den Modulen der Demo neu bestimmt.

* Spannbaum: Minimum über ALLE Kantenmengen mit n-1 Kanten, die zusammenhängen.
* 1-Baum: Minimum über alle Spannbäume ohne Ort 0, dazu alle Paare von Kanten an Ort 0.
* Zuordnung: Minimum über alle Permutationen ohne Fixpunkt.
* Grad-LP und Subtour-LP: eigenes LP mit scipy, beim Subtour-LP mit ALLEN Gruppen auf einmal (keine Trennung).
* Kürzeste Tour: dynamische Programmierung über Teilmengen.

Karten: erfundene Zufallskarten mit eigenem Zufall (random.Random), Abstände als aufgerundete Luftlinie."""

import itertools
import math
import random

import numpy as np
import pytest
from scipy.optimize import linprog

import ust_baum as T
import ust_loeser as L
import ust_schranken as R
import ust_zuordnung as Z


def karte(n, seed, feld=100):
    rng = random.Random(seed)
    orte = [(rng.randrange(feld), rng.randrange(feld)) for _ in range(n)]
    d = np.zeros((n, n), dtype=np.int64)
    for i in range(n):
        for j in range(n):
            q = (orte[i][0] - orte[j][0]) ** 2 + (orte[i][1] - orte[j][1]) ** 2
            r = math.isqrt(q)
            d[i, j] = r if r * r == q else r + 1
    return d


def _zusammen(knoten, kanten):
    erreicht = {knoten[0]}
    while True:
        neu = {b for a, b in kanten if a in erreicht} | {a for a, b in kanten if b in erreicht}
        if neu <= erreicht:
            return len(erreicht) == len(knoten)
        erreicht |= neu


def _spannbaeume(knoten):
    for menge in itertools.combinations(itertools.combinations(knoten, 2), len(knoten) - 1):
        if _zusammen(knoten, menge):
            yield menge


def spannbaum_def(d, knoten=None):
    knoten = list(range(len(d))) if knoten is None else knoten
    return min(sum(d[a][b] for a, b in m) for m in _spannbaeume(knoten))


def einsbaum_def(d, pi):
    n = len(d)

    def k(a, b):
        return d[a][b] + pi[a] + pi[b]

    ohne = min(sum(k(a, b) for a, b in m) for m in _spannbaeume(list(range(1, n))))
    zwei = min(k(0, a) + k(0, b) for a, b in itertools.combinations(range(1, n), 2))
    return ohne + zwei - 2 * sum(pi)


def zuordnung_def(d):
    n = len(d)
    return min(sum(d[i][p[i]] for i in range(n)) for p in itertools.permutations(range(n)) if all(p[i] != i for i in range(n)))


def lp_def(d, alle_gruppen=True, oben=1.0):
    n = len(d)
    kanten = list(itertools.combinations(range(n), 2))
    c = [d[i][j] for i, j in kanten]
    a_gleich = [[1.0 if v in e else 0.0 for e in kanten] for v in range(n)]
    a_ungl, b_ungl = [], []
    if alle_gruppen:
        for groesse in range(1, n - 2):
            for rest in itertools.combinations(range(1, n), groesse):
                s = {0, *rest}
                a_ungl.append([-1.0 if (i in s) != (j in s) else 0.0 for i, j in kanten])
                b_ungl.append(-2.0)
    r = linprog(c, A_ub=a_ungl or None, b_ub=b_ungl or None, A_eq=a_gleich, b_eq=[2.0] * n, bounds=(0, oben), method="highs")
    assert r.status == 0
    return float(r.fun)


def tour_def(d):
    """Dynamische Programmierung: kürzester Weg von Ort 0 durch die Menge `maske`, Ende bei j."""
    n = len(d)
    best = {(1 << (j - 1), j): int(d[0][j]) for j in range(1, n)}
    for groesse in range(2, n):
        for menge in itertools.combinations(range(1, n), groesse):
            maske = sum(1 << (j - 1) for j in menge)
            for j in menge:
                davor = maske ^ (1 << (j - 1))
                best[(maske, j)] = min(best[(davor, k)] + int(d[k][j]) for k in menge if k != j)
    voll = (1 << (n - 1)) - 1
    return min(best[(voll, j)] + int(d[j][0]) for j in range(1, n))


KLEIN = [(n, s) for n in (4, 5, 6) for s in range(8)] + [(7, 100), (7, 101)]


@pytest.mark.parametrize("n,seed", KLEIN)
def test_spannbaum_und_einsbaum_gegen_alle_baeume(n, seed):
    d = karte(n, seed)
    assert T.spannbaum(d)[0] == spannbaum_def(d)
    assert T.einsbaum(d).schranke == einsbaum_def(d, [0] * n)
    rng = random.Random(seed + 1000)
    pi = [rng.randrange(-20, 21) for _ in range(n)]
    assert T.einsbaum(d, pi).schranke == pytest.approx(einsbaum_def(d, pi), abs=1e-9)


@pytest.mark.parametrize("n,seed", [(n, s) for n in (4, 5, 6, 7) for s in range(8)])
def test_zuordnung_gegen_alle_permutationen(n, seed):
    d = karte(n, seed)
    assert Z.zuordnung(d)[0] == zuordnung_def(d)
    assert lp_def(d, alle_gruppen=False, oben=2.0) == pytest.approx(zuordnung_def(d), abs=1e-6)


@pytest.mark.parametrize("n,seed", [(n, s) for n in (5, 6, 7, 8, 9) for s in range(6)] + [(10, 1), (10, 2)])
def test_beide_lp_gegen_das_lp_mit_allen_gruppen(n, seed):
    d = karte(n, seed)
    assert R.grad_lp(d)[0] == pytest.approx(lp_def(d, alle_gruppen=False), abs=1e-5)
    assert L.subtour_lp(d).wert == pytest.approx(lp_def(d), abs=1e-5)


@pytest.mark.parametrize("n,seed", [(n, s) for n in (6, 8, 10) for s in range(5)] + [(11, 3), (12, 4), (12, 5)])
def test_kuerzeste_tour_gegen_dynamische_programmierung(n, seed):
    d = karte(n, seed)
    loesung = R.optimum(d)
    assert loesung.bewiesen and loesung.wert == tour_def(d)


@pytest.mark.parametrize("block", range(10))
def test_reihenfolge_der_schranken_und_zertifikat_auf_vielen_karten(block):
    """200 Karten: jede Schranke liegt unter der kürzesten Tour, die Leiter ist geordnet, das Zertifikat stimmt."""
    for i in range(20):
        n = 4 + (i % 6)
        d = karte(n, 5000 + 20 * block + i, feld=60)
        opt = tour_def(d)
        mst = T.spannbaum(d)[0]
        eins = T.einsbaum(d).schranke
        zu = Z.zuordnung(d)[0]
        grad = R.grad_lp(d)[0]
        sub = L.subtour_lp(d).wert
        assert mst <= eins + 1e-9
        assert eins <= sub + 1e-5
        assert zu <= grad + 1e-5
        assert grad <= sub + 1e-5
        assert sub <= opt + 1e-5
        tour = R.tour_lokal(d)
        laenge = R.laenge(d, tour)
        wahr = 100.0 * (laenge - opt) / opt
        for s in (mst, eins, zu, grad, sub):
            if s > 0:
                assert R.zertifikat(laenge, s) >= wahr - 1e-9
        if R.beweist(laenge, sub):
            assert laenge == opt


@pytest.mark.parametrize("block", range(10))
def test_jeder_preisvektor_gibt_eine_schranke(block):
    """200 Karten mit zufälligen Preisen: L(pi) <= kürzeste Tour."""
    rng = random.Random(77 + block)
    for i in range(20):
        n = 4 + (i % 5)
        d = karte(n, 9000 + 20 * block + i, feld=60)
        opt = tour_def(d)
        pi = [rng.uniform(-40, 40) for _ in range(n)]
        assert T.einsbaum(d, pi).schranke <= opt + 1e-6


@pytest.mark.parametrize("seed", range(5))
def test_jede_tour_wird_durch_preise_um_dasselbe_teurer(seed):
    n = 7
    d = karte(n, seed)
    rng = random.Random(seed)
    pi = [rng.randrange(-30, 31) for _ in range(n)]
    for p in itertools.permutations(range(1, n)):
        t = (0, *p)
        alt = sum(d[t[i - 1]][t[i]] for i in range(n))
        neu = sum(d[t[i - 1]][t[i]] + pi[t[i - 1]] + pi[t[i]] for i in range(n))
        assert neu == alt + 2 * sum(pi)


@pytest.mark.parametrize("regel", ["fallend", "polyak", "fest"])
@pytest.mark.parametrize("seed", range(6))
def test_subgradient_bleibt_unter_dem_subtour_lp_und_der_verlauf_faellt_nie(regel, seed):
    d = karte(9, seed)
    opt = tour_def(d)
    lauf = T.subgradient(d, 200, regel, obere=R.laenge(d, R.tour_lokal(d)))
    lp = lp_def(d)
    assert lauf.schranke <= lp + 1e-5 <= opt + 1e-4
    assert all(a <= b + 1e-9 for a, b in zip(lauf.verlauf, lauf.verlauf[1:]))
    if lauf.tour is not None:
        assert sum(d[lauf.tour[i - 1]][lauf.tour[i]] for i in range(9)) == opt
