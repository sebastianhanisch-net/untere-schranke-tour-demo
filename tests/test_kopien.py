"""Die kopierten Module der Linie „Rundreise“ liefern dieselben Zahlen wie die Referenzfassung.

`rr_eingefroren.json` (Karten und Zufallsfolgen) und `rr_kern_eingefroren.json` (Verfahren) sind mit der Referenz
gerechnet und hier mitkopiert, damit die CI sie sieht."""

import json
from pathlib import Path

import rr_kern_eingefroren as E

import ust_basis
import ust_baum
import ust_loeser
import ust_suche
import ust_trennung
import ust_zuordnung

HIER = Path(__file__).resolve().parent
SOLL = json.loads(E.DATEI.read_text(encoding="utf-8"))


def _gleich(abschnitt, ist):
    assert E.vergleiche(SOLL[abschnitt], json.loads(json.dumps(ist))) == []


def test_karten_stimmen_mit_der_referenz():
    daten = json.loads((HIER / "rr_eingefroren.json").read_text(encoding="utf-8"))
    for familie in ust_basis.FAMILIEN:
        orte = ust_basis.punkte(familie, 12)
        assert [list(p) for p in orte] == daten[familie]["orte"]
        assert ust_basis.tourlaenge(ust_basis.abstaende(orte), list(range(12))) == daten[familie]["laenge_in_reihenfolge"]


def test_lokalsuche():
    _gleich("suche", E.abschnitt_suche(ust_basis, ust_suche))


def test_baum_und_subgradient():
    _gleich("baum", E.abschnitt_baum(ust_basis, ust_baum))


def test_zuordnung():
    _gleich("zuordnung", E.abschnitt_zuordnung(ust_basis, ust_zuordnung))


def test_trennung():
    _gleich("trennung", E.abschnitt_trennung(ust_trennung))


def test_loeser():
    _gleich("loeser", E.abschnitt_loeser(ust_basis, ust_loeser))
