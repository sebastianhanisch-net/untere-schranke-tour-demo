"""Zahlen formatieren und die Verdikte der App als reine Funktionen: jedes gibt (Art, Text) zurück.

Art ist der Name der Streamlit-Meldung („success“, „info“, „warning“). Alle Prozentwerte sind schon in Prozent."""

import ust_schranken as R

ERREICHT = 0.1                 # Prozent unter dem Subtour-LP: darunter gilt der Wert als erreicht
FERTIG_MINDEST = 1.0           # „sieht fertig aus“: mindestens so weit darunter ...
FERTIG_GEWINN = 1.0            # ... und in der zweiten Hälfte weniger als so viele Punkte dazugewonnen


def zahl(x: float, stellen: int = 1) -> str:
    """Deutsche Schreibweise mit Komma; vermeidet „-0,0“."""
    text = f"{x:.{stellen}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace(".", ",")


def prozent(x: float, stellen: int = 1) -> str:
    return f"{zahl(x, stellen)} %"


def fein(x: float) -> str:
    """Prozent mit zwei Stellen unter 1 %, sonst mit einer."""
    return prozent(x, 2 if abs(x) < 1 else 1)


def laenge_text(x: float) -> str:
    """Länge mit schmalem Leerzeichen als Tausendertrenner."""
    return f"{x:,.0f}".replace(",", " ")


def wert_text(x: float, kleine_karte: bool) -> str:
    """Wert einer Schranke: auf den kleinen Karten zum Nachrechnen mit einer Stelle, sonst ganzzahlig."""
    return zahl(x, 1) if kleine_karte else laenge_text(x)


# --------------------------------------------------------------------------------------------------- Hauptansicht
def verdict_zertifikat(tourlaenge: int, held_karp: float, spannbaum: float, optimum=None):
    """Wie weit ist diese Tour höchstens von der kürzesten entfernt?"""
    mst = fein(R.zertifikat(tourlaenge, spannbaum))
    if R.beweist(tourlaenge, held_karp):
        return ("success",
                "**Ohne das Optimum zu suchen: Diese Tour ist beweisbar die kürzeste.** Die Held-Karp-Schranke, auf die "
                f"nächste ganze Zahl aufgerundet, ist so groß wie die Tour. Mit dem Spannbaum allein hieße es nur: "
                f"höchstens {mst} zu lang.")
    text = (f"**Ohne das Optimum zu kennen: Diese Tour ist höchstens {fein(R.zertifikat(tourlaenge, held_karp))} zu lang** "
            f"(Held-Karp-Schranke). Mit dem Spannbaum allein hieße es: höchstens {mst}.")
    if optimum is None:
        return "info", text + " Die kürzeste Tour ist für diese Karte nicht gerechnet; die Aussage gilt trotzdem."
    if tourlaenge == optimum:
        return "info", text + " Die Tour ist tatsächlich die kürzeste; die Schranke allein beweist das nicht."
    return "info", text + f" In Wahrheit sind es {fein(100.0 * (tourlaenge - optimum) / optimum)}."


# --------------------------------------------------------------------------------------------------- Preise
def verdict_preise(tour_gefunden: bool, erster: float, bester: float, lp: float, nicht_grad_2: int, baeume: int):
    """Was haben die Preise erreicht? Der erste zutreffende Fall gewinnt."""
    abstand = 100.0 * (lp - bester) / lp
    if tour_gefunden:
        return "success", "**Der 1-Baum ist eine Rundreise: Das ist die kürzeste, und das ist damit bewiesen.**"
    if not bester > erster + 1e-6:
        return ("warning",
                f"**Die Preise haben die Schranke nicht gehoben.** Keiner der {baeume} 1-Bäume lag über dem ersten "
                f"(dem ohne Preise). Die Schranke bleibt {fein(abstand)} unter dem Subtour-LP.")
    if abstand < ERREICHT:
        return ("success",
                f"**Der Wert des Subtour-LP ist praktisch erreicht** (Abstand {fein(abstand)}); "
                f"im besten 1-Baum haben {nicht_grad_2} Orte noch nicht den Grad 2.")
    return "info", f"**Nach {baeume} 1-Bäumen liegt die beste Schranke noch {fein(abstand)} unter dem Subtour-LP.**"


# --------------------------------------------------------------------------------------------------- Welche Karte?
def verdict_karte(kartentext: str, n: int, zuordnung: float, spannbaum: float, subtour: float,
                  spannbaum_hoeher: int, zuordnung_hoeher: int, m: int, mass: str):
    kartentext = kartentext[0].upper() + kartentext[1:]
    if mass == "zertifikat":
        kopf = (f"{kartentext}, n = {n}, im Mittel über {m} Karten: „höchstens so viel zu lang“ heißt es mit der Zuordnung "
                f"{fein(zuordnung)}, mit dem Spannbaum {fein(spannbaum)}, mit dem Subtour-LP {fein(subtour)}.")
    else:
        kopf = (f"{kartentext}, n = {n}, im Mittel über {m} Karten: Unter der kürzesten Tour liegen die Zuordnung "
                f"{fein(zuordnung)}, der Spannbaum {fein(spannbaum)}, das Subtour-LP {fein(subtour)}.")
    if 2 * spannbaum_hoeher > m:
        zusatz = f"Meist ist der Spannbaum die stärkere der beiden einfachen Schranken (auf {spannbaum_hoeher} von {m} Karten)."
    elif 2 * zuordnung_hoeher > m:
        zusatz = f"Meist ist die Zuordnung die stärkere der beiden einfachen Schranken (auf {zuordnung_hoeher} von {m} Karten)."
    else:
        zusatz = (f"Zwischen Spannbaum und Zuordnung steht es unentschieden: Der Spannbaum liegt auf {spannbaum_hoeher}, "
                  f"die Zuordnung auf {zuordnung_hoeher} von {m} Karten höher.")
    return "info", f"**{kopf}** {zusatz}"


# --------------------------------------------------------------------------------------------------- Sieht fertig aus
def sieht_fertig_aus(abstand: float, gewinn: float) -> bool:
    return abstand >= FERTIG_MINDEST and gewinn < FERTIG_GEWINN


def verdict_falle(abstaende: dict, gewinne: dict, namen: dict):
    """abstaende: Prozent unter dem Subtour-LP am Ende je Kurve; gewinne: Punkte, die in der zweiten Hälfte dazukamen."""
    schluessel = list(abstaende)
    erreicht = [k for k in schluessel if abstaende[k] < ERREICHT]
    if len(erreicht) == len(schluessel):
        art = "success"
        text = ("**Alle drei erreichen den Wert des Subtour-LP** (Abstand unter 0,1 %); auf dieser Karte ist die Regel "
                "bei diesem Budget egal.")
    elif max(abstaende.values()) - min(abstaende.values()) <= ERREICHT:
        art = "info"
        text = f"**Alle drei bleiben gleich weit darunter** (rund {fein(min(abstaende.values()))})."
    elif erreicht:
        art = "warning"
        rest = "; ".join(f"„{namen[k]}“ bleibt {fein(abstaende[k])} darunter" for k in schluessel if k not in erreicht)
        if len(erreicht) == 1:
            text = f"**Nur die Regel „{namen[erreicht[0]]}“ erreicht den Wert.** {rest[0].upper() + rest[1:]}."
        else:
            beide = " und ".join(f"„{namen[k]}“" for k in erreicht)
            text = f"**Die Regeln {beide} erreichen den Wert, die dritte nicht.** {rest[0].upper() + rest[1:]}."
    else:
        art = "warning"
        beste = min(schluessel, key=lambda k: abstaende[k])
        text = (f"**Keine der drei Regeln erreicht den Wert; am nächsten kommt „{namen[beste]}“** "
                f"({fein(abstaende[beste])} darunter).")
    flach = [k for k in schluessel if sieht_fertig_aus(abstaende[k], gewinne[k])]
    for k in flach:
        text += (f" Die Kurve „{namen[k]}“ sieht fertig aus und ist es nicht: In der zweiten Hälfte kamen nur "
                 f"{zahl(max(gewinne[k], 0.0), 2)} Prozentpunkte dazu, es fehlen noch {fein(abstaende[k])}.")
    return art, text


# --------------------------------------------------------------------------------------------------- Schätzen
def verdict_schaetzung(abweichung_mittel: float, abweichung_je_karte: float, darueber: int, m: int):
    richtung = "unter" if abweichung_mittel < 0 else "über"
    kopf = (f"**Die Formel liegt {fein(abs(abweichung_mittel))} {richtung} dem Mittelwert der {m} kürzesten Touren.** "
            f"Auf der einzelnen Karte liegt sie im Schnitt {fein(abweichung_je_karte)} daneben.")
    if darueber == m:
        return "warning", kopf + f" Sie liegt auf allen {m} Karten **über** der kürzesten Tour: als Schranke unbrauchbar."
    if darueber == 0:
        return "info", kopf + f" Auf keiner der {m} Karten liegt sie darüber; garantiert ist das nicht."
    return "warning", kopf + f" Auf {darueber} von {m} Karten liegt sie **über** der kürzesten Tour: eine Schätzung, keine Schranke."
