"""Zweite, unabhängige Prüfung der eingefrorenen kürzesten Touren (ust_daten.json) mit anderen Verfahren.

* n = 20 (Messreihe und Torus, alle Karten): dynamische Programmierung über Teilmengen (Held und Karp 1962).
* n = 50 und n = 100 (Stichprobe): CP-SAT aus OR-Tools mit Kreisbedingung, ein Faden. Nur bewiesene Ergebnisse zählen;
  läuft die Zeit ab, wird gezählt und gesagt, ob die gefundene Tour kürzer war als das eingefrorene Optimum (Fehler).

Nur ein Prüfwerkzeug: ortools gehört nicht zu den Abhängigkeiten der Demo.
Aufruf (aus dem Demo-Ordner): python tools/ust_zweitpruefung.py [--cpsat-je 2] [--zeit 60]"""

import argparse
import itertools
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import ust_basis as B  # noqa: E402
import ust_instanz as I  # noqa: E402
import ust_schaetzung as E  # noqa: E402


def dp(d: np.ndarray) -> int:
    """Kürzeste Rundreise, vektorisiert über alle Teilmengen der Orte 1..n-1 (bis etwa n = 20)."""
    n = len(d)
    m = n - 1
    gross = np.iinfo(np.int32).max // 2
    tab = np.full((1 << m, m), gross, dtype=np.int32)
    for j in range(m):
        tab[1 << j, j] = d[0, j + 1]
    masken = np.arange(1 << m, dtype=np.int64)
    anzahl = np.zeros(1 << m, dtype=np.int8)
    for j in range(m):
        anzahl += ((masken >> j) & 1).astype(np.int8)
    innen = np.asarray(d[1:, 1:], dtype=np.int32)
    for groesse in range(2, m + 1):
        schicht = masken[anzahl == groesse]
        for j in range(m):
            mit = schicht[(schicht >> j) & 1 == 1]
            davor = mit ^ (1 << j)
            tab[mit, j] = (tab[davor] + innen[:, j]).min(axis=1)
    return int((tab[-1] + np.asarray(d[1:, 0], dtype=np.int32)).min())


def cpsat(d: np.ndarray, zeit: float):
    """(bewiesen, Länge der besten gefundenen Tour oder None)."""
    from ortools.sat.python import cp_model

    n = len(d)
    modell = cp_model.CpModel()
    boegen, ziel = [], []
    for i, j in itertools.permutations(range(n), 2):
        x = modell.NewBoolVar(f"x{i}_{j}")
        boegen.append((i, j, x))
        ziel.append(int(d[i, j]) * x)
    modell.AddCircuit(boegen)
    modell.Minimize(sum(ziel))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = zeit
    s.parameters.linearization_level = 2
    status = s.Solve(modell)
    if status == cp_model.OPTIMAL:
        return True, int(round(s.ObjectiveValue()))
    if status == cp_model.FEASIBLE:
        return False, int(round(s.ObjectiveValue()))
    return False, None


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--cpsat-je", type=int, default=2, help="Karten je Kartenform und Größe für CP-SAT")
    p.add_argument("--zeit", type=float, default=60.0)
    a = p.parse_args()
    daten = json.loads((WURZEL / "ust_daten.json").read_text(encoding="utf-8"))
    pruefungen, fehler, offen = 0, 0, 0
    t0 = time.time()

    for z in daten["serie"]:
        if z["n"] != 20 or not z["bewiesen"]:
            continue
        w = dp(I.karte(z["familie"], 20, z["seed"]).d)
        pruefungen += 1
        if w != z["optimum"]:
            fehler += 1
            print("FEHLER dp", z["familie"], z["seed"], w, z["optimum"])
    print(f"DP Messreihe n = 20: {pruefungen} Karten, {fehler} Fehler, {time.time() - t0:.0f} s", flush=True)

    vorher = pruefungen
    for e in daten["torus"]:
        if e["n"] != 20 or not e["bewiesen"]:
            continue
        w = dp(E.torus_abstaende(B.punkte("gleich", 20, e["seed"])))
        pruefungen += 1
        if w != e["optimum"]:
            fehler += 1
            print("FEHLER dp torus", e["seed"], w, e["optimum"])
    print(f"DP Torus n = 20: {pruefungen - vorher} Karten, bisher {fehler} Fehler, {time.time() - t0:.0f} s", flush=True)

    for n in (50, 100):
        for familie in B.FAMILIEN:
            karten = [z for z in daten["serie"] if z["familie"] == familie and z["n"] == n and z["bewiesen"]][: a.cpsat_je]
            for z in karten:
                bewiesen, w = cpsat(I.karte(familie, n, z["seed"]).d, a.zeit)
                if bewiesen:
                    pruefungen += 1
                    if w != z["optimum"]:
                        fehler += 1
                        print("FEHLER cpsat", familie, n, z["seed"], w, z["optimum"])
                else:
                    offen += 1
                    if w is not None and w < z["optimum"]:
                        fehler += 1
                        print("FEHLER cpsat fand kürzer", familie, n, z["seed"], w, z["optimum"])
                print(f"CP-SAT {familie} n = {n} Seed {z['seed']}: bewiesen {bewiesen}, Wert {w}, eingefroren {z['optimum']}, "
                      f"{time.time() - t0:.0f} s", flush=True)

    print(f"Ohne Beweis im Zeitlimit (CP-SAT): {offen}")
    print(f"GESAMT: {pruefungen} Prüfungen, {fehler} Fehler")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
