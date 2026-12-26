# Wie weit ist es höchstens noch? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-untere-schranke-tour-demo.streamlit.app/)**

Eine Demo der „Konzepte“-Reihe zur Rundreise (Handlungsreisendenproblem, englisch Traveling Salesman Problem) für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Es geht um **untere Schranken**: Zahlen, unter die keine Rundreise kommt. Sechs davon stehen als Leiter nebeneinander: Zuordnung, Spannbaum, 1-Baum, 1-Baum mit Preisen (Held und Karp), Grad-LP und Subtour-LP.

Die Karten sind erfunden: Punkte in einem Quadrat in fünf Formen (gleichverteilt, geclustert, enge Haufen, Gitter mit Rauschen, Straßennetz), dazu zwei winzige Karten zum Nachrechnen von Hand. Hin- und Rückweg sind gleich lang. Verwandt, aber eigenständig sind die Stücke „Das Optimum beweisen“ und „Einbahnstraßen“ derselben Reihe.

## Warum dieses Problem

Eine gute Tour findet man schnell. Ob sie gut **ist**, weiß man damit noch nicht, denn die kürzeste kennt man nicht. Eine untere Schranke schließt diese Lücke: Ist die Tour 105 lang und die Schranke 100, ist die Tour höchstens 5 % länger als die kürzeste. Die Frage der Demo: **Wie weit ist diese Tour höchstens von der kürzesten entfernt, und welche Schranke sagt das am genauesten?**

## Modell

* Orte mit ganzzahligen Koordinaten, Abstand = aufgerundete Luftlinie, also ganzzahlig und symmetrisch.
* **Zertifikat** einer Tour der Länge L mit Schranke S: höchstens (L − S) / S länger als die kürzeste. **Lücke** der Schranke: (kürzeste Tour − S) / kürzeste Tour.
* **Zuordnung:** jeder Ort bekommt genau einen Nachfolger und ist selbst genau einmal Nachfolger, kleine Kreise sind erlaubt. **Spannbaum:** alles verbinden ohne Kreis. **1-Baum:** Spannbaum ohne den Ort Nummer 0, dazu dessen zwei kürzeste Kanten.
* **1-Baum mit Preisen:** Kantenkosten d(i,j) + π(i) + π(j), davon 2·Σπ abgezogen. Für jedes π eine Schranke; der beste Wert ist die **Held-Karp-Schranke** (1970). Nicht zu verwechseln mit dem exakten Held-Karp-Verfahren (dynamische Programmierung, 1962).
* **Grad-LP:** jeder Ort Grad 2, Kanten zwischen 0 und 1. **Subtour-LP:** zusätzlich muss jede Gruppe von Orten mindestens zweimal mit dem Rest verbunden sein. Sein Wert ist gleich der Held-Karp-Schranke (Satz von Held und Karp, zitiert nach Goemans und Bertsimas 1993, Abschnitte 3 und 4; Angaben unter „Ehrliche Grenzen“).

Formeln im 📐-Expander der App.

## Methodik

| Verfahren | So gerechnet |
|---|---|
| Tour | nächster Nachbar ab Ort 0; „lokal“: danach 2-opt und Or-opt über die 10 nächsten Orte |
| Spannbaum, 1-Baum | Prim, eigene Implementierung (`ust_baum.py`) |
| Zuordnung | ungarische Methode, eigene Implementierung (`ust_zuordnung.py`) |
| Grad-LP, Subtour-LP | HiGHS; verletzte Gruppen werden mit einem kleinsten Schnitt (Stoer-Wagner) gesucht und nachgeladen |
| Preise | Subgradientenverfahren, drei Einstellungen: fallende Schritte (Faktor 5), Polyak (λ = 2, Geduld 50), Polyak vorsichtig (λ = 1, Geduld 20) |
| Kürzeste Tour | ganzzahliges Programm in HiGHS; weil HiGHS während der Suche keine Bedingungen aufnimmt, beginnt es nach jeder Runde neuer Gruppen-Bedingungen von vorn |
| Schätzung | 0,7124 · √(n · A) mit A = Fläche des Feldes; die Konstante stammt aus Simulationen |

Messreihe: je Kartenform 20 Karten mit 20, 50 und 100 Orten und 10 Karten mit 200 Orten (Zufalls-Seeds ab 100000). Die Schrittregeln wurden vorher auf anderen Karten abgestimmt (Zufalls-Seeds 9000 bis 9003). Was welches Ergebnis bedeuten soll, steht im Kopf von `tools/ust_make_tables.py`.

## Befunde (gemessen, keine Behauptungen)

### Die Leiter bei 200 Orten

Lücke zur kürzesten Tour, Mittel über die Karten, in Klammern der größte Wert (`tests/test_claims.py`).

<!-- tabelle:leiter -->
| Schranke | gleichverteilt | geclustert | enge Haufen | Gitter mit Rauschen | Straßennetz |
|---|---|---|---|---|---|
| Zuordnung | 18,4 % (22,5 %) | 21,1 % (28,8 %) | 64,2 % (70,5 %) | 7,2 % (7,9 %) | 40,8 % (54,0 %) |
| Spannbaum | 11,5 % (12,6 %) | 15,0 % (16,6 %) | 25,4 % (28,8 %) | 6,3 % (7,1 %) | 22,0 % (29,8 %) |
| 1-Baum | 10,9 % (11,9 %) | 14,4 % (16,2 %) | 25,2 % (28,6 %) | 5,7 % (6,5 %) | 21,6 % (29,5 %) |
| Grad-LP | 5,6 % (6,5 %) | 8,0 % (13,9 %) | 58,4 % (64,0 %) | 0,98 % (1,2 %) | 27,6 % (44,0 %) |
| 1-Baum mit Preisen | 0,74 % (1,2 %) | 0,32 % (0,61 %) | 1,1 % (5,3 %) | 0,39 % (0,62 %) | 1,3 % (6,8 %) |
| Subtour-LP | 0,74 % (1,2 %) | 0,31 % (0,59 %) | 0,27 % (0,45 %) | 0,39 % (0,62 %) | 0,36 % (1,4 %) |
| Karten | 9 | 10 | 10 | 10 | 9 |
<!-- /tabelle -->

### Die Held-Karp-Schranke in allen 20 Zellen

Lücke des Subtour-LP: Mittel, in Klammern größter Wert und Zahl der Karten.

<!-- tabelle:held_karp_je_zelle -->
| Kartenform | n = 20 | n = 50 | n = 100 | n = 200 |
|---|---|---|---|---|
| gleichverteilt | 0,25 % (1,4 %; 20) | 0,74 % (2,3 %; 20) | 0,56 % (1,1 %; 20) | 0,74 % (1,2 %; 9) |
| geclustert | 0,10 % (1,3 %; 20) | 0,36 % (1,2 %; 20) | 0,37 % (0,70 %; 20) | 0,31 % (0,59 %; 10) |
| enge Haufen | 0,01 % (0,07 %; 20) | 0,01 % (0,08 %; 20) | 0,11 % (0,27 %; 20) | 0,27 % (0,45 %; 10) |
| Gitter mit Rauschen | 0,24 % (1,4 %; 20) | 0,43 % (1,7 %; 20) | 0,32 % (0,82 %; 20) | 0,39 % (0,62 %; 10) |
| Straßennetz | 0,00 % (0,06 %; 20) | 0,29 % (1,2 %; 20) | 0,69 % (5,9 %; 20) | 0,36 % (1,4 %; 9) |
<!-- /tabelle -->

<!-- tabelle:hk_satz -->
In jeder der 20 Zellen liegt das Mittel höchstens 0,74 % unter der kürzesten Tour. Einzelne Karten liegen weiter weg: Von 348 Karten bleiben 323 unter 1 % und 344 unter 2 %; die schlechteste liegt 5,9 % darunter (Straßennetz, n = 100, Zufalls-Seed 100012). Für 2 weitere Karten der Messreihe gelang der Beweis der kürzesten Tour nicht im Zeitlimit; sie fehlen in allen Zahlen.
<!-- /tabelle -->

### Was man damit über eine Tour sagen kann

„Höchstens so viel zu lang“ für die Tour aus nächstem Nachbarn mit 2-opt und Or-opt, Mittel bei 200 Orten.

<!-- tabelle:zertifikat -->
| Kartenform (n = 200) | in Wahrheit | Zuordnung | Spannbaum | 1-Baum | Grad-LP | 1-Baum mit Preisen | Subtour-LP |
|---|---|---|---|---|---|---|---|
| gleichverteilt | 3,3 % | 26,7 % | 16,8 % | 15,9 % | 9,5 % | 4,1 % | 4,1 % |
| geclustert | 5,3 % | 33,7 % | 23,9 % | 23,1 % | 14,6 % | 5,7 % | 5,7 % |
| enge Haufen | 5,1 % | 199,1 % | 41,1 % | 40,6 % | 156,9 % | 6,3 % | 5,4 % |
| Gitter mit Rauschen | 2,6 % | 10,5 % | 9,5 % | 8,8 % | 3,6 % | 3,0 % | 3,0 % |
| Straßennetz | 7,8 % | 85,4 % | 38,8 % | 38,1 % | 51,7 % | 9,3 % | 8,2 % |
<!-- /tabelle -->

### Zuordnung oder Spannbaum? Das hängt an der Karte

<!-- tabelle:mst-gegen-zuordnung -->
| Spannbaum höher als Zuordnung | n = 20 | n = 50 | n = 100 | n = 200 |
|---|---|---|---|---|
| gleichverteilt | 10 von 20 | 16 von 20 | 20 von 20 | 9 von 9 |
| geclustert | 16 von 20 | 20 von 20 | 20 von 20 | 10 von 10 |
| enge Haufen | 20 von 20 | 20 von 20 | 20 von 20 | 10 von 10 |
| Gitter mit Rauschen | 0 von 20 | 5 von 20 | 14 von 20 | 9 von 10 |
| Straßennetz | 14 von 20 | 18 von 20 | 20 von 20 | 9 von 9 |
<!-- /tabelle -->

### Wann beweist die Schranke die Tour?

<!-- tabelle:beweis -->
| Aufgerundetes Subtour-LP = kürzeste Tour | n = 20 | n = 50 | n = 100 | n = 200 |
|---|---|---|---|---|
| gleichverteilt | 13 von 20 | 4 von 20 | 2 von 20 | 0 von 9 |
| geclustert | 17 von 20 | 4 von 20 | 1 von 20 | 0 von 10 |
| enge Haufen | 17 von 20 | 16 von 20 | 1 von 20 | 0 von 10 |
| Gitter mit Rauschen | 13 von 20 | 2 von 20 | 0 von 20 | 0 von 10 |
| Straßennetz | 18 von 20 | 11 von 20 | 8 von 20 | 3 von 9 |
<!-- /tabelle -->

### Die Schrittregel entscheidet, wie schnell der Wert erreicht ist

Rückstand hinter dem Subtour-LP nach 1000 1-Bäumen: Mittel; in Klammern größter Wert und Zahl der Karten, auf denen weniger als 0,1 % fehlen.

<!-- tabelle:regeln -->
| Karten | Polyak vorsichtig | Polyak abgestimmt | fallende Schritte | Zahl der Karten |
|---|---|---|---|---|
| gleichverteilt, n = 100 | 0,00 % (0,01 %; 20) | 0,00 % (0,02 %; 20) | 0,01 % (0,04 %; 20) | 20 |
| gleichverteilt, n = 200 | 0,00 % (0,00 %; 9) | 0,00 % (0,01 %; 9) | 0,00 % (0,01 %; 9) | 9 |
| Gitter mit Rauschen, n = 200 | 0,00 % (0,00 %; 10) | 0,00 % (0,01 %; 10) | 0,01 % (0,02 %; 10) | 10 |
| geclustert, n = 200 | 0,04 % (0,15 %; 8) | 0,01 % (0,03 %; 10) | 0,01 % (0,05 %; 10) | 10 |
| enge Haufen, n = 50 | 0,71 % (4,43 %; 14) | 0,00 % (0,05 %; 20) | 0,00 % (0,00 %; 20) | 20 |
| enge Haufen, n = 100 | 5,63 % (16,70 %; 1) | 1,58 % (7,87 %; 6) | 0,00 % (0,00 %; 20) | 20 |
| enge Haufen, n = 200 | 13,56 % (18,72 %; 0) | 9,85 % (14,14 %; 0) | 0,85 % (5,04 %; 7) | 10 |
| Straßennetz, n = 200 | 3,98 % (12,69 %; 1) | 2,07 % (7,07 %; 3) | 0,95 % (6,05 %; 6) | 9 |
<!-- /tabelle -->

Bei kleinem Budget kann sich die Reihenfolge drehen:

<!-- tabelle:kurzes_budget -->
| Karten, nach 300 1-Bäumen | Polyak vorsichtig | Polyak abgestimmt | fallende Schritte |
|---|---|---|---|
| gleichverteilt, n = 200 | 0,02 % | 0,30 % | 4,17 % |
| enge Haufen, n = 200 | 15,66 % | 16,80 % | 7,87 % |
<!-- /tabelle -->

Mit mehr Schritten (Mittel, in Klammern größter Wert; alle mit Budget 5000, die Spalten 1000 und 2000 sind Zwischenstände):

<!-- tabelle:lang -->
| Enge Haufen, n = 200, Budget 5000 | nach 1000 | nach 2000 | nach 5000 |
|---|---|---|---|
| Polyak vorsichtig | 13,56 % (18,72 %) | 12,91 % (17,94 %) | 12,43 % (16,83 %) |
| Polyak abgestimmt | 9,85 % (14,14 %) | 8,29 % (13,37 %) | 7,55 % (13,32 %) |
| fallende Schritte | 24,97 % (28,27 %) | 24,97 % (28,27 %) | 0,00 % (0,00 %) |
<!-- /tabelle -->

Warum enge Haufen so schwer sind, wurde nicht untersucht.

### Mit sehr kleinem Budget hebt die Regel „fallend“ die Schranke oft gar nicht

Die Schrittweite der fallenden Schritte hängt am Budget, die ersten Schritte sind groß. Bei 30 1-Bäumen und 50 Orten lag auf 99 von 100 Karten kein einziger 1-Baum über dem ersten:

<!-- tabelle:budget30 -->
| Kartenform (n = 50, Budget 30) | Schranke nicht gehoben |
|---|---|
| gleichverteilt | 20 von 20 |
| geclustert | 20 von 20 |
| enge Haufen | 20 von 20 |
| Gitter mit Rauschen | 20 von 20 |
| Straßennetz | 19 von 20 |
<!-- /tabelle -->

Die App sagt in diesem Fall ausdrücklich, dass die Preise die Schranke nicht gehoben haben.

### So wurde abgestimmt

Mittlerer Rückstand hinter dem Subtour-LP nach 1000 1-Bäumen auf den Abstimm-Karten (fünf Kartenformen, je vier Karten). Bei „polyak“ steht λ/Geduld.

<!-- tabelle:abstimmung -->
| Einstellung | n = 100 | n = 200 | n = 200, nur gleichverteilt |
|---|---|---|---|
| fallend 1 | 0,10 % | 1,45 % | 0,00 % |
| fallend 2 | 0,00 % | 0,78 % | 0,00 % |
| fallend 3 | 0,00 % | 0,72 % | 0,00 % |
| fallend 5 | 0,00 % | 0,55 % | 0,00 % |
| fallend 8 | 0,00 % | 0,96 % | 0,00 % |
| fallend 10 | 0,00 % | 0,80 % | 0,00 % |
| fallend 15 | 0,22 % | 1,86 % | 0,00 % |
| polyak 1/20 | 1,68 % | 3,25 % | 0,00 % |
| polyak 1/50 | 0,85 % | 2,32 % | 0,00 % |
| polyak 1/100 | 0,88 % | 2,49 % | 0,03 % |
| polyak 2/20 | 1,50 % | 2,96 % | 0,00 % |
| polyak 2/50 | 0,70 % | 2,13 % | 0,00 % |
| polyak 2/100 | 0,72 % | 2,32 % | 0,16 % |
<!-- /tabelle -->

### Ein 1-Baum aus einer Nachbarliste ist keine Schranke

Nur Kanten zu den 5 nächsten Orten erlaubt, fallende Schritte, 300 1-Bäume:

<!-- tabelle:liste -->
| Kartenform (n = 100) | Karten | Liste zerfällt | gerechnet | davon über der kürzesten Tour | höchstens darüber |
|---|---|---|---|---|---|
| gleichverteilt | 20 | 0 | 20 | 8 | 40,2 % |
| geclustert | 20 | 20 | 0 | 0 | – |
| enge Haufen | 20 | 20 | 0 | 0 | – |
| Gitter mit Rauschen | 20 | 0 | 20 | 0 | – |
| Straßennetz | 20 | 17 | 3 | 3 | 286,1 % |
<!-- /tabelle -->

### Schätzen ist nicht begrenzen

<!-- tabelle:faustformel -->
| n | Karten | kürzeste Tour / √(n·A) | Formel gegen Mittel | je Karte daneben | Formel darüber |
|---|---|---|---|---|---|
| 20 | gleichverteilt, Torus | 0,714 | -0,3 % | 5,4 % | 9 von 20 |
| 20 | gleichverteilt | 0,860 | -17,2 % | 17,1 % | 1 von 20 |
| 20 | geclustert | 0,287 | 147,9 % | 174,0 % | 20 von 20 |
| 20 | enge Haufen | 0,485 | 46,8 % | 50,2 % | 20 von 20 |
| 20 | Gitter mit Rauschen | 0,787 | -9,5 % | 9,4 % | 0 von 20 |
| 20 | Straßennetz | 0,537 | 32,6 % | 35,2 % | 20 von 20 |
| 50 | gleichverteilt, Torus | 0,714 | -0,3 % | 3,5 % | 10 von 20 |
| 50 | gleichverteilt | 0,818 | -12,9 % | 12,9 % | 1 von 20 |
| 50 | geclustert | 0,399 | 78,5 % | 80,4 % | 20 von 20 |
| 50 | enge Haufen | 0,346 | 105,7 % | 109,5 % | 20 von 20 |
| 50 | Gitter mit Rauschen | 0,813 | -12,4 % | 12,4 % | 0 von 20 |
| 50 | Straßennetz | 0,434 | 64,0 % | 66,9 % | 20 von 20 |
| 100 | gleichverteilt, Torus | 0,718 | -0,7 % | 1,8 % | 3 von 20 |
| 100 | gleichverteilt | 0,779 | -8,6 % | 8,5 % | 0 von 20 |
| 100 | geclustert | 0,429 | 66,0 % | 66,9 % | 20 von 20 |
| 100 | enge Haufen | 0,269 | 165,3 % | 167,1 % | 20 von 20 |
| 100 | Gitter mit Rauschen | 0,850 | -16,2 % | 16,2 % | 0 von 20 |
| 100 | Straßennetz | 0,350 | 103,5 % | 105,1 % | 20 von 20 |
<!-- /tabelle -->

### Zum Nachrechnen: sieben Orte

A(13,6), B(8,2), C(2,10), D(1,6), E(3,1), F(13,5), G(0,4): Spannbaum 26, Zuordnung 29, 1-Baum 33, Grad-LP 37, Subtour-LP 38, kürzeste Tour 38 (A–C–D–G–E–B–F). Mit Preisen und festem Schritt 1 steigt die Schranke 33, 35, 37, 38; der vierte 1-Baum ist die Tour. Auf der zweiten Karte mit sechs Orten (zwei Dreiecke ineinander) bleibt auch das Subtour-LP mit 64 unter der kürzesten Tour von 65 (`tests/test_handbeispiel.py`).

## Ehrliche Grenzen

* Nur erfundene Karten mit gleich langem Hin- und Rückweg, höchstens 200 Orte; bei 200 Orten je Kartenform höchstens 10 Karten.
* Die Prozentzahlen gelten für diese fünf Kartenformen. Auf anderen Instanzen können alle Schranken weiter daneben liegen.
* Die Schrittregeln sind nur mit 1000 1-Bäumen und nur auf Karten mit 100 und 200 Orten abgestimmt. Andere Regeln aus der Literatur sind nicht gebaut.
* Die kürzeste Tour wird in der App nur bis 100 Orte beim Klick gesucht, mit 5 s Zeitgrenze für den Löser; bei 200 Orten ist sie nur für die Karten der Presets und für 48 der 50 Karten der Messreihe vorgerechnet.
* Die exakten Werte kommen von HiGHS. Ein zweites Verfahren hat nur einen Teil nachgerechnet: alle 100 Karten der Messreihe und alle 20 Torus-Karten mit 20 Orten (dynamische Programmierung) und je zwei Karten je Kartenform mit 50 und 100 Orten (CP-SAT), zusammen 140 ohne Abweichung (`tools/ust_zweitpruefung_ausgabe.txt`). Die Karten mit 200 Orten sind nicht gegengeprüft.
* Literatur: Die Gleichheit von Held-Karp-Schranke und Subtour-LP (M. Held und R. M. Karp, 1970 und 1971) ist zitiert nach M. X. Goemans und D. J. Bertsimas, *Survivable networks, linear programming relaxations and the parsimonious property*, Mathematical Programming 60 (1993), Abschnitte 3 und 4. Zum Abstand zwischen kürzester Tour und Held-Karp-Schranke (ein Erfahrungswert, kein Satz): D. S. Johnson und L. A. McGeoch, *Experimental Analysis of Heuristics for the STSP* (Buchkapitel 2002, gelesen als [fast endgültiger Entwurf](http://archive.dimacs.rutgers.edu/Challenges/TSP/papers/stspchap.pdf)), Abschnitt 2.3: auf den Testinstanzen mit mindestens 1.000 Städten und bekanntem Optimum typisch weniger als 1 %, höchstens 1,74 %. Das exakte Held-Karp-Verfahren von 1962 nach G. J. Woeginger, Optima 68 (2002); Polyak-Schrittweite nach S. Boyd, *Subgradient Methods*, Abschnitt 4; Grenzwert von Beardwood, Halton und Hammersley (1959) zitiert nach S. Steinerberger, arXiv:1311.6338, die Konstante 0,7124 aus Simulationen nach N. J. Cerf u. a., arXiv:cond-mat/9607080. Die Originale von Held und Karp sowie von Beardwood, Halton und Hammersley sind nicht selbst gelesen.
* Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wurde mit automatischen Tests und in Stichproben.

## Befunde und Korrekturen gegenüber dem Plan

Die Werte der rechten Spalte sind mit den Modulen dieser Demo gemessen. Gegenüber dem Plan hat sich geändert:

| Stelle | Plan | Gemessen und jetzt so in der App |
|---|---|---|
| Kernsatz, 200 gleichverteilte Orte: Spannbaum / in Wahrheit / Held-Karp | 17 % / 3,7 % / 4,4 % | 17 % / 3,3 % / 4,1 % (andere Vergleichstour) |
| Startkarte (Zufalls-Seed 35): Held-Karp / in Wahrheit / Spannbaum | 2,9 % / 2,2 % / 14,4 % | 3,5 % / 2,9 % / 15,1 % |
| Preise mit kleinem Budget | nicht vorgesehen | Mit 30 1-Bäumen hebt die Regel „fallend“ die Schranke auf 99 von 100 Karten gar nicht. Das Verdikt sagt das, statt einen Fortschritt zu melden. |
| Falle, Beispielkarte (Zufalls-Seed 100008), Polyak vorsichtig / abgestimmt darunter | 14,7 % / 9,5 % | 13,6 % / 9,7 % |
| Tourlänge schätzen, 20 Orte auf dem Torus | „0,3 % daneben“ | Die Formel liegt 0,25 % unter dem **Mittelwert** der 20 Touren, auf der **einzelnen** Karte aber im Schnitt 5,4 % daneben. Die App nennt beides. |
| Welche Karte: Verdikt zu Spannbaum gegen Zuordnung | Mehrheit des Spannbaums, sonst Zuordnung | Beide Richtungen werden gezählt; „meist“ nur bei einer Mehrheit, sonst „unentschieden“ mit beiden Zahlen. |

## Tests

420 Tests, lokal in rund zwei Minuten (`pytest tests -q`).

* **Handbeispiel** (`test_handbeispiel.py`): jede Zahl der beiden kleinen Karten.
* **Orakel** (`test_oracle_untere_schranke_tour.py`): Spannbaum, 1-Baum und Zuordnung gegen Aufzählung, beide LP gegen ein eigenes LP mit allen Gruppen auf einmal, die kürzeste Tour gegen dynamische Programmierung; dazu die Reihenfolge der Schranken und die Gültigkeit beliebiger Preise auf je 200 kleinen Karten.
* **Zahlen** (`test_claims.py`): jede Messtabelle dieser README wird neu erzeugt und wortgleich verglichen; die Kriterien aus dem Kopf von `tools/ust_make_tables.py`; eine Stichprobe wird neu gerechnet. Die ganze Messreihe prüft `python tools/ust_make_tables.py --check`.
* **Oberfläche** (`test_ansichten.py`, `test_app.py`, `test_layout.py`, `test_presets.py`): jedes Preset zeigt, was sein Name sagt; jede Ansicht und jede Reglergrenze läuft.
* **Verdikte und Randfälle** (`test_verdicts.py`, `test_edge_cases.py`): jeder Zweig, 3 und 4 Orte, alle auf einer Geraden, viele Gleichstände, Schrittweite 0, kleines Budget, Nachbarliste.
* **Kopien** (`test_kopien.py`): die aus der Reihe übernommenen Module liefern die eingefrorenen Werte.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `ust_instanz.py` | Karten, auch die beiden zum Nachrechnen |
| `ust_basis.py`, `ust_rng.py` | Kartenformen und eigener Zufall (SplitMix64) |
| `ust_baum.py` | Spannbaum, 1-Baum, Subgradientenverfahren |
| `ust_zuordnung.py` | ungarische Methode |
| `ust_trennung.py`, `ust_loeser.py` | Gruppen-Bedingungen suchen, LP und ganzzahliges Programm |
| `ust_suche.py` | nächster Nachbar, 2-opt, Or-opt, Iterated Local Search |
| `ust_schranken.py` | die Leiter, Zertifikat, die drei Schrittregeln |
| `ust_nachbarliste.py` | Gegenprobe: 1-Baum nur auf einer Nachbarliste |
| `ust_schaetzung.py` | Faustformel und Torus |
| `ust_daten.py`, `ust_daten.json` | eingefrorene Messreihen und ihre Auswertung |
| `ust_evaluation.py` | Verdikte und Zahlenformat |
| `ust_visualization.py` | Plotly-Abbildungen |
| `ust_constants.py`, `ust_presets.py`, `ust_layout.py` | Regler, Presets, Permalink, fester Kopf |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/ust_make_tables.py` | erzeugt und prüft `ust_daten.json` |
| `tools/ust_zweitpruefung.py` | rechnet kürzeste Touren mit anderen Verfahren nach |
| `tools/ust_readme_tabellen.py` | erzeugt die Tabellen dieser README |
| `tests/` | Handbeispiel, Orakel, Verdikte, Randfälle, Presets, Ansichten, Zahlen |

## Bewusst nicht umgesetzt

* Schnittebenen über die Gruppen-Bedingungen hinaus und Branch-and-Bound: Thema des Stücks „Das Optimum beweisen“.
* Asymmetrische Abstände: Thema des Stücks „Einbahnstraßen“.
* Weitere Schrittregeln, Warmstart der Preise, Karten über 200 Orte.
* Kein PDF-Export.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt`, dann `pytest tests -q`.

Gebaut mit Streamlit, Plotly, NumPy, SciPy und HiGHS.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html).
