"""Plotly-Abbildungen. Alle Achsen sind gesperrt, damit Wischen auf dem Telefon die Seite bewegt."""

import plotly.graph_objects as go

import ust_basis as B
import ust_constants as C
import ust_instanz as I
import ust_schranken as R


def _linien(orte, paare):
    """Koordinaten für viele Strecken in einer Spur (mit Lücken dazwischen)."""
    x, y = [], []
    for i, j in paare:
        x += [orte[i][0], orte[j][0], None]
        y += [orte[i][1], orte[j][1], None]
    return x, y


def _strecken(fig, orte, paare, farbe, breite, name, strich="solid"):
    x, y = _linien(orte, paare)
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=farbe, width=breite, dash=strich), name=name, hoverinfo="skip"))


def _karte_rahmen(fig, karte, hoehe):
    """Gleicher Maßstab in beiden Richtungen; zwei unsichtbare Punkte sorgen für den Rand."""
    xs = [p[0] for p in karte.orte]
    ys = [p[1] for p in karte.orte]
    if I.ist_hand(karte.familie):
        rand = 1.5
        ecken_x, ecken_y = [min(xs) - rand, max(xs) + rand], [min(ys) - rand, max(ys) + rand]
    else:
        ecken_x, ecken_y = [-200, B.FELD + 200], [-200, B.FELD + 200]
    fig.add_trace(go.Scatter(x=ecken_x, y=ecken_y, mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_layout(height=hoehe, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.02))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1)


def _orte(fig, karte, farben=None, groessen=None, texte=None):
    xs = [p[0] for p in karte.orte]
    ys = [p[1] for p in karte.orte]
    klein = karte.n <= 20
    basis = 12 if klein else (7 if karte.n <= 100 else 5)
    beschriftung = [I.NAMEN[i] for i in range(karte.n)] if I.ist_hand(karte.familie) else None
    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text" if beschriftung else "markers",
        marker=dict(size=groessen if groessen is not None else basis, color=farben if farben is not None else C.FARBE_ORT,
                    line=dict(width=0.5, color="white")),
        text=beschriftung, textposition="top center", hovertext=texte, hoverinfo="text" if texte else "skip", name="Orte",
        showlegend=False,
    ))


def karte_figur(karte, tour, leiter, zeichnung: str):
    """Die Karte mit der Tour (grau) und darüber der gewählten Schranke."""
    fig = go.Figure()
    orte = karte.orte
    tourpaare = list(zip(tour, tour[1:] + tour[:1]))
    if zeichnung == "tour":
        _strecken(fig, orte, tourpaare, C.FARBE_TOUR, 2, "Tour")
    else:
        _strecken(fig, orte, tourpaare, C.FARBE_TOUR_BLASS, 4, "Tour (zum Vergleich)")
    name = R.SPROSSEN_TEXT.get(zeichnung, "")
    if zeichnung == "spannbaum":
        _strecken(fig, orte, leiter.spannbaum_kanten, C.FARBE_SCHRANKE, 2, name)
    elif zeichnung == "zuordnung":
        einzeln, zweier = [], []
        for k in leiter.zuordnung_kreise:
            if len(k) == 2:
                zweier.append((k[0], k[1]))
            else:
                einzeln += list(zip(k, k[1:] + k[:1]))
        _strecken(fig, orte, einzeln, C.FARBE_SCHRANKE, 2, "Kreis")
        _strecken(fig, orte, zweier, C.FARBE_ZWEI, 4, "hin und zurück")
    elif zeichnung in ("einsbaum", "preise"):
        baum = leiter.einsbaum if zeichnung == "einsbaum" else leiter.preise_baum
        _strecken(fig, orte, baum.kanten, C.FARBE_SCHRANKE, 2, name)
    elif zeichnung in ("grad_lp", "subtour_lp"):
        kanten = leiter.grad_kanten if zeichnung == "grad_lp" else leiter.subtour_kanten
        ganz = [(i, j) for i, j, v in kanten if v > 0.999]
        teil = [(i, j) for i, j, v in kanten if v <= 0.999]
        _strecken(fig, orte, ganz, C.FARBE_SCHRANKE, 2, "ganze Kante (x = 1)")
        _strecken(fig, orte, teil, C.FARBE_ZWEI, 2, "Bruchteil einer Kante (x < 1)", "dot")
    _orte(fig, karte)
    _karte_rahmen(fig, karte, 520)
    return fig


def leiter_figur(werte: dict, tourlaenge: int, optimum=None):
    """Balken je Schranke, dazu Striche für die Tour und (wenn bekannt) die kürzeste Tour."""
    namen = [R.SPROSSEN_TEXT[s] for s in R.SPROSSEN]
    fig = go.Figure(go.Bar(
        x=[werte[s] for s in R.SPROSSEN], y=namen, orientation="h", marker_color=C.FARBE_SCHRANKE,
        hovertemplate="%{y}: %{x:.0f}<extra></extra>", showlegend=False,
    ))
    fig.add_vline(x=tourlaenge, line_color=C.FARBE_TOUR, line_width=2)
    fig.add_annotation(x=tourlaenge, y=1.08, yref="paper", text="Tour", showarrow=False, font=dict(color=C.FARBE_TOUR))
    if optimum is not None:
        fig.add_vline(x=optimum, line_color=C.FARBE_ZWEI, line_width=2, line_dash="dash")
        fig.add_annotation(x=optimum, y=-0.12, yref="paper", text="kürzeste Tour", showarrow=False, font=dict(color=C.FARBE_ZWEI))
    fig.update_layout(height=320, margin=dict(l=0, r=20, t=30, b=40))
    fig.update_xaxes(title="Länge", fixedrange=True, range=[0, tourlaenge * 1.08])
    fig.update_yaxes(fixedrange=True, categoryorder="array", categoryarray=namen[::-1])
    return fig


def preise_karte(karte, baum, pi):
    """1-Baum auf der Karte; Farbe = Grad, Punktgröße = Preis (je größer der Punkt, desto teurer der Ort)."""
    fig = go.Figure()
    _strecken(fig, karte.orte, baum.kanten, C.FARBE_SCHRANKE, 2, "1-Baum")
    grad = [int(g) for g in baum.grad]
    farben = [C.FARBE_GRAD_1 if g < 2 else (C.FARBE_GRAD_2 if g == 2 else C.FARBE_GRAD_3) for g in grad]
    klein, gross = (7, 22) if karte.n <= 50 else (4, 14)
    pmin, pmax = float(min(pi)), float(max(pi))
    spanne = pmax - pmin
    groessen = [klein + (gross - klein) * ((float(p) - pmin) / spanne if spanne > 1e-9 else 0.3) for p in pi]
    texte = [f"{I.ortsname(karte, i)}: Grad {g}, Preis {float(p):+.0f}" for i, (g, p) in enumerate(zip(grad, pi))]
    _orte(fig, karte, farben, groessen, texte)
    _karte_rahmen(fig, karte, 480)
    return fig


def preise_kurve(werte_je_baum, bester_verlauf, lp: float, schritt: int):
    """Wert jedes 1-Baums und die beste Schranke bisher, dazu die Linie des Subtour-LP."""
    x = list(range(1, len(werte_je_baum) + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=[float(v) for v in werte_je_baum], mode="lines+markers" if len(x) < 15 else "lines",
                             line=dict(color=C.FARBE_TOUR_BLASS, width=1), name="Wert dieses 1-Baums"))
    fig.add_trace(go.Scatter(x=x, y=[float(v) for v in bester_verlauf[: len(x)]], mode="lines",
                             line=dict(color=C.FARBE_SCHRANKE, width=3), name="beste Schranke bisher"))
    fig.add_hline(y=lp, line_color=C.FARBE_ZWEI, line_dash="dash")
    fig.add_annotation(x=1, xref="paper", y=lp, text="Subtour-LP", showarrow=False, yshift=10, xanchor="right",
                       font=dict(color=C.FARBE_ZWEI))
    fig.add_vline(x=schritt, line_color="gray", line_width=1, line_dash="dot")
    unten = min(float(werte_je_baum[0]), float(bester_verlauf[0]))
    spanne = max(lp - unten, lp * 0.02, 1.0)
    fig.update_layout(height=480, margin=dict(l=0, r=0, t=20, b=0), legend=dict(orientation="h", y=-0.18))
    fig.update_xaxes(title="Nummer des 1-Baums", fixedrange=True)
    fig.update_yaxes(title="untere Schranke", fixedrange=True, range=[unten - 0.6 * spanne, lp + 0.15 * spanne])
    return fig


def karten_balken(statistik: dict, mass: str):
    """Mittelwerte je Schranke für eine Kartenform und Größe."""
    namen = [R.SPROSSEN_TEXT[s] for s in R.SPROSSEN]
    werte = [statistik["werte"][s][0] for s in R.SPROSSEN]
    texte = [f"{v:.1f}".replace(".", ",") + " %" if v >= 1 else f"{v:.2f}".replace(".", ",") + " %" for v in werte]
    fig = go.Figure(go.Bar(x=werte, y=namen, orientation="h", marker_color=C.FARBE_SCHRANKE, text=texte, textposition="outside",
                           cliponaxis=False, hoverinfo="skip"))
    if mass == "zertifikat":
        fig.add_vline(x=statistik["werte"]["wahr"][0], line_color=C.FARBE_ZWEI, line_dash="dash")
        fig.add_annotation(x=statistik["werte"]["wahr"][0], y=1.08, yref="paper", text="in Wahrheit", showarrow=False,
                           font=dict(color=C.FARBE_ZWEI))
    titel = "Lücke zur kürzesten Tour (%)" if mass == "luecke" else "„höchstens so viel zu lang“ (%)"
    fig.update_layout(height=300, margin=dict(l=0, r=60, t=30, b=0))
    fig.update_xaxes(title=titel, fixedrange=True, range=[0, max(werte) * 1.18])
    fig.update_yaxes(fixedrange=True, categoryorder="array", categoryarray=namen[::-1])
    return fig


def falle_figur(kurven: dict, lp: float):
    """Abstand unter dem Subtour-LP in Prozent je 1-Baum, eine Linie je Schrittregel.

    kurven: Name -> Liste [(Schritt, Wert der besten Schranke), ...]."""
    fig = go.Figure()
    for name, punkte in kurven.items():
        fig.add_trace(go.Scatter(
            x=[k for k, _ in punkte], y=[100.0 * (lp - v) / lp for _, v in punkte], mode="lines",
            line=dict(color=C.FARBEN_KURVEN[name], width=2.5, dash=C.STRICH_KURVEN[name]), name=R.KURVEN_TEXT[name],
            hovertemplate="%{y:.2f} %<extra></extra>",
        ))
    fig.add_hline(y=0, line_color=C.FARBE_ZWEI, line_dash="dash")
    fig.add_annotation(x=1, xref="paper", y=0, text="Wert des Subtour-LP", showarrow=False, yshift=-10, xanchor="right",
                       font=dict(color=C.FARBE_ZWEI))
    oben = max(max(100.0 * (lp - v) / lp for _, v in punkte) for punkte in kurven.values())
    oben = max(oben, 1.0)
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.2))
    fig.update_xaxes(title="Zahl der 1-Bäume", fixedrange=True)
    fig.update_yaxes(title="Prozent unter dem Subtour-LP", fixedrange=True, range=[-0.1 * oben, 1.05 * oben])
    return fig


def schaetzung_figur(paare, formel_wert: float, n: int):
    """Je Karte die kürzeste Tour als Punkt, die Formel als Linie."""
    x = list(range(1, len(paare) + 1))
    y = [o for _, o in paare]
    farben = [C.FARBE_ZWEI if formel_wert > o else C.FARBE_SCHRANKE for o in y]
    fig = go.Figure(go.Scatter(x=x, y=y, mode="markers", marker=dict(size=10, color=farben), name="kürzeste Tour",
                               hovertemplate="Karte %{x}: %{y:.0f}<extra></extra>"))
    fig.add_hline(y=formel_wert, line_color="gray", line_width=2)
    fig.add_annotation(x=1, xref="paper", y=formel_wert, text=f"Formel für n = {n}", showarrow=False, yshift=10, xanchor="right")
    oben = max(max(y), formel_wert)
    unten = min(min(y), formel_wert)
    rand = 0.12 * (oben - unten + 1)
    fig.update_layout(height=360, margin=dict(l=0, r=0, t=20, b=0), showlegend=False)
    fig.update_xaxes(title="Karte", fixedrange=True)
    fig.update_yaxes(title="Länge", fixedrange=True, range=[unten - rand, oben + rand])
    return fig
