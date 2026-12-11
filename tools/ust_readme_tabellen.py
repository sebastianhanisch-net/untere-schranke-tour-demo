"""Die Zahlentabellen der README, erzeugt aus ust_daten.json. tests/test_claims.py prüft, dass jede genau so in der README steht.

Aufruf (aus dem Demo-Ordner): python tools/ust_readme_tabellen.py"""

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import ust_daten as D  # noqa: E402
import ust_evaluation as ev  # noqa: E402
import ust_instanz as I  # noqa: E402
import ust_schranken as R  # noqa: E402

REIHE = ("zuordnung", "spannbaum", "einsbaum", "grad_lp", "preise", "subtour_lp")
KURZ = {"zuordnung": "Zuordnung", "spannbaum": "Spannbaum", "einsbaum": "1-Baum", "grad_lp": "Grad-LP",
        "preise": "1-Baum mit Preisen", "subtour_lp": "Subtour-LP"}
REGEL_KURZ = {"polyak_g": "Polyak vorsichtig", "polyak": "Polyak abgestimmt", "fallend": "fallende Schritte"}
ZELLEN_REGELN = (("gleich", 100), ("gleich", 200), ("gitter", 200), ("cluster", 200), ("cluster_eng", 50),
                 ("cluster_eng", 100), ("cluster_eng", 200), ("netz", 200))


def tabelle(kopf, zeilen) -> str:
    aus = ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
    aus += ["| " + " | ".join(str(z) for z in zeile) + " |" for zeile in zeilen]
    return "\n".join(aus)


def leiter() -> str:
    stat = {f: D.schranken_statistik(f, 200) for f in D.FAMILIEN}
    zeilen = [[KURZ[s]] + [f"{ev.fein(stat[f]['werte'][s][0])} ({ev.fein(stat[f]['werte'][s][1])})" for f in D.FAMILIEN]
              for s in REIHE]
    zeilen.append(["Karten"] + [stat[f]["m"] for f in D.FAMILIEN])
    return tabelle(["Schranke"] + [I.KARTEN_TEXT[f] for f in D.FAMILIEN], zeilen)


def held_karp_je_zelle() -> str:
    zeilen = []
    for f in D.FAMILIEN:
        z = [I.KARTEN_TEXT[f]]
        for n in D.SERIEN_N:
            s = D.schranken_statistik(f, n)
            z.append(f"{ev.fein(s['werte']['subtour_lp'][0])} ({ev.fein(s['werte']['subtour_lp'][1])}; {s['m']})")
        zeilen.append(z)
    return tabelle(["Kartenform"] + [f"n = {n}" for n in D.SERIEN_N], zeilen)


def zertifikat() -> str:
    zeilen = []
    for f in D.FAMILIEN:
        s = D.schranken_statistik(f, 200, "zertifikat")["werte"]
        zeilen.append([I.KARTEN_TEXT[f]] + [ev.fein(s[k][0]) for k in ("wahr",) + REIHE])
    return tabelle(["Kartenform (n = 200)", "in Wahrheit"] + [KURZ[s] for s in REIHE], zeilen)


def staerker() -> str:
    zeilen = []
    for f in D.FAMILIEN:
        z = [I.KARTEN_TEXT[f]]
        for n in D.SERIEN_N:
            k, _, m = D.staerker(f, n)
            z.append(f"{k} von {m}")
        zeilen.append(z)
    return tabelle(["Spannbaum höher als Zuordnung"] + [f"n = {n}" for n in D.SERIEN_N], zeilen)


def beweis() -> str:
    zeilen = []
    for f in D.FAMILIEN:
        z = [I.KARTEN_TEXT[f]]
        for n in D.SERIEN_N:
            k, m = D.lp_beweist(f, n)
            z.append(f"{k} von {m}")
        zeilen.append(z)
    return tabelle(["Aufgerundetes Subtour-LP = kürzeste Tour"] + [f"n = {n}" for n in D.SERIEN_N], zeilen)


def regeln() -> str:
    zeilen = []
    for f, n in ZELLEN_REGELN:
        z = [f"{I.KARTEN_TEXT[f]}, n = {n}"]
        for r in R.KURVEN:
            s = D.regel_statistik(f, n, r)
            z.append(f"{ev.prozent(s['mittel'], 2)} ({ev.prozent(s['max'], 2)}; {s['erreicht']})")
        z.append(D.regel_statistik(f, n, "fallend")["m"])
        zeilen.append(z)
    return tabelle(["Karten"] + [REGEL_KURZ[r] for r in R.KURVEN] + ["Zahl der Karten"], zeilen)


def kurzes_budget() -> str:
    zeilen = []
    for f, n in (("gleich", 200), ("cluster_eng", 200)):
        z = [f"{I.KARTEN_TEXT[f]}, n = {n}"]
        for r in R.KURVEN:
            z.append(ev.prozent(D.regel_statistik(f, n, r, 300)["mittel"], 2))
        zeilen.append(z)
    return tabelle(["Karten, nach 300 1-Bäumen"] + [REGEL_KURZ[r] for r in R.KURVEN], zeilen)


def lang() -> str:
    zeilen = [[REGEL_KURZ[r]] + [f"{ev.prozent(m, 2)} ({ev.prozent(g, 2)})" for m, g in D.lang_statistik(r)] for r in R.KURVEN]
    return tabelle(["Enge Haufen, n = 200, Budget 5000", "nach 1000", "nach 2000", "nach 5000"], zeilen)


def abstimmung() -> str:
    namen = list(D.laden()["abstimmung"][0]["rueckstand"])
    zeilen = [[e, ev.prozent(D.abstimm_mittel(e, 100), 2), ev.prozent(D.abstimm_mittel(e, 200), 2),
               ev.prozent(D.abstimm_mittel(e, 200, "gleich"), 2)] for e in namen]
    return tabelle(["Einstellung", "n = 100", "n = 200", "n = 200, nur gleichverteilt"], zeilen)


def liste() -> str:
    zeilen = []
    for f in D.FAMILIEN:
        s = D.liste_statistik(f)
        zeilen.append([I.KARTEN_TEXT[f], s["karten"], s["zerfaellt"], s["gerechnet"], s["darueber"],
                       ev.fein(s["max_darueber"]) if s["darueber"] else "–"])
    return tabelle(["Kartenform (n = 100)", "Karten", "Liste zerfällt", "gerechnet", "davon über der kürzesten Tour",
                    "höchstens darüber"], zeilen)


def schaetzung() -> str:
    zeilen = []
    for n in (20, 50, 100):
        for f, rand in [("gleich", "torus")] + [(f, "quadrat") for f in D.FAMILIEN]:
            s = D.schaetzung(f, n, rand)
            name = I.KARTEN_TEXT[f] + (", Torus" if rand == "torus" else "")
            zeilen.append([n, name, ev.zahl(s["normiert"], 3), f"{ev.zahl(s['abweichung_mittel'], 1)} %",
                           ev.fein(s["abweichung_je_karte"]), f"{s['darueber']} von {s['m']}"])
    return tabelle(["n", "Karten", "kürzeste Tour / √(n·A)", "Formel gegen Mittel", "je Karte daneben", "Formel darüber"], zeilen)


def budget30() -> str:
    zeilen = [[I.KARTEN_TEXT[f], f"{v[0]} von {v[1]}"] for f, v in D.budget30().items()]
    return tabelle(["Kartenform (n = 50, Budget 30)", "Schranke nicht gehoben"], zeilen)


def hk_satz() -> str:
    luecken = D.lp_luecken()
    schlimmste, z = max(luecken, key=lambda p: p[0])
    unter1 = sum(g < 1 for g, _ in luecken)
    unter2 = sum(g < 2 for g, _ in luecken)
    zellen = max(D.schranken_statistik(f, n)["werte"]["subtour_lp"][0] for f in D.FAMILIEN for n in D.SERIEN_N)
    ohne = len(D.alle_karten()) - len(luecken)
    return (f"In jeder der 20 Zellen liegt das Mittel höchstens {ev.fein(zellen)} unter der kürzesten Tour. Einzelne Karten "
            f"liegen weiter weg: Von {len(luecken)} Karten bleiben {unter1} unter 1 % und {unter2} unter 2 %; die schlechteste "
            f"liegt {ev.fein(schlimmste)} darunter ({I.KARTEN_TEXT[z['familie']]}, n = {z['n']}, Zufalls-Seed {z['seed']}). "
            f"Für {ohne} weitere Karten der Messreihe gelang der Beweis der kürzesten Tour nicht im Zeitlimit; sie fehlen in "
            "allen Zahlen.")


BLOECKE = {
    "hk_satz": hk_satz,
    "leiter": leiter, "held_karp_je_zelle": held_karp_je_zelle,"zertifikat": zertifikat, "mst-gegen-zuordnung": staerker,
    "beweis": beweis, "regeln": regeln, "kurzes_budget": kurzes_budget, "lang": lang, "abstimmung": abstimmung,
    "liste": liste, "faustformel": schaetzung, "budget30": budget30,
}


def einsetzen(text: str) -> str:
    """Jeden Block zwischen <!-- tabelle:name --> und <!-- /tabelle --> durch die neu erzeugte Tabelle ersetzen."""
    for name, f in BLOECKE.items():
        anfang = f"<!-- tabelle:{name} -->"
        a = text.index(anfang) + len(anfang)
        e = text.index("<!-- /tabelle -->", a)
        text = text[:a] + "\n" + f() + "\n" + text[e:]
    return text


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--einsetzen" in sys.argv:
        readme = WURZEL / "README.md"
        readme.write_text(einsetzen(readme.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        print(f"{len(BLOECKE)} Tabellen in README.md eingesetzt")
    else:
        for name, f in BLOECKE.items():
            print(f"\n===== {name} =====\n{f()}")
