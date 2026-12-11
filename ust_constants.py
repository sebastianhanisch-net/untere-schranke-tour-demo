"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

import ust_instanz as I

KARTENFORMEN = I.KARTENFORMEN
N_WAHL = (20, 50, 100, 200)                # Orte der Hauptansicht; bei 200: Rechnung rund 1 s, kein Live-Beweis
DEFAULT_FAMILIE = "gleich"
DEFAULT_N = 200
SEED_MAX, DEFAULT_SEED = 999999, 35
TOUREN = ("lokal", "nn")
TOUR_TEXT = {"lokal": "nächster Nachbar, dann 2-opt und Or-opt", "nn": "nur nächster Nachbar"}
DEFAULT_TOUR = "lokal"
OPTIMUM_LIVE_BIS = 100                     # bis zu so vielen Orten wird die kürzeste Tour beim Klick gesucht (Zeitgrenze des Lösers 5 s)

# Preis-Experiment
PREISE_N_DEFAULT = 50
BUDGET_MIN, BUDGET_MAX, BUDGET_DEFAULT = 10, 1000, 1000     # 1-Bäume; 1000 bei n = 200: unter 1 s
REGELN = ("fallend", "polyak")
REGELN_HAND = ("fest", "fallend", "polyak")                 # der feste Schritt nur auf den beiden kleinen Karten
REGEL_TEXT = {
    "fallend": "fallende Schritte",
    "polyak": "Polyak (Schritt nach dem Abstand zu einer Tour)",
    "fest": "fester Schritt 1 (zum Nachrechnen)",
}

# Welche Karte macht welche Schranke schwach?
KARTE_FAMILIE_DEFAULT = "cluster_eng"
KARTE_N_DEFAULT = 200
MASS_TEXT = {"luecke": "Lücke zur kürzesten Tour", "zertifikat": "Zertifikat („höchstens so viel zu lang“)"}

# Sieht fertig aus
FALLE_FAMILIEN = ("cluster_eng", "gleich", "netz")
FALLE_N = (100, 200)
FALLE_BUDGETS = (1000, 5000)

# Tourlänge schätzen
SCHAETZ_N = (20, 50, 100)
SCHAETZ_N_DEFAULT = 20
RAENDER = ("torus", "quadrat")
RAND_TEXT = {"torus": "Torus (ohne Rand)", "quadrat": "Quadrat (mit Rand)"}

# Farben
FARBE_ORT = "#31333f"
FARBE_TOUR = "#6b6f76"
FARBE_TOUR_BLASS = "rgba(150,150,150,0.35)"
FARBE_SCHRANKE = "#2F6B65"
FARBE_ZWEI = "#d1495b"
FARBE_GRAD_1 = "#2e7bcf"
FARBE_GRAD_2 = "#9aa0a6"
FARBE_GRAD_3 = "#d1495b"
FARBEN_KURVEN = {"polyak_g": "#d1495b", "polyak": "#e08a1e", "fallend": "#2F6B65"}
STRICH_KURVEN = {"polyak_g": "dot", "polyak": "dash", "fallend": "solid"}

PRESETS = {
    "200 Orte: höchstens so weit": {"karte": "gleich", "n": 200, "seed": DEFAULT_SEED, "tour": "lokal"},
    "Von Hand: sieben Orte": {"karte": "hand7"},
    "Die Schranke beweist die Tour": {"karte": "netz", "n": 20, "seed": DEFAULT_SEED, "tour": "lokal"},
    "Enge Haufen: grobe Schranken": {"karte": "cluster_eng", "n": 200, "seed": DEFAULT_SEED, "tour": "lokal"},
    "Eine Lücke bleibt: sechs Orte": {"karte": "hand6"},
}
PRESET_HELP = {
    "200 Orte: höchstens so weit": "200 gleichverteilte Orte. Die Frage: Wie weit ist die gefundene Tour höchstens von der kürzesten entfernt?",
    "Von Hand: sieben Orte": "Sieben Orte A bis G, an denen man jede Schranke nachrechnen kann. Beim Preis-Experiment steigt die Schranke in drei Schritten.",
    "Die Schranke beweist die Tour": "Eine kleine Karte, auf der die Schranke so groß wird wie die Tour: Dann ist die Tour beweisbar die kürzeste.",
    "Enge Haufen: grobe Schranken": "200 Orte in acht engen Haufen. Hier liegen Zuordnung und Grad-LP sehr weit daneben.",
    "Eine Lücke bleibt: sechs Orte": "Zwei Dreiecke ineinander: Auch die beste dieser Schranken bleibt um 1 unter der kürzesten Tour.",
}
