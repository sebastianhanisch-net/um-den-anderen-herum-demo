"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Die drei Lager im Experiment „Ein Lauf“ sind eine Figur mit einem Schieber (Zug für Zug); alles ist in Feldkoordinaten gezeichnet, damit es mit dem
Lager skaliert. Fest (als Spuren): Raster, Regale, Stellplätze; bewegt (als Formen je Bild): Paletten, Stapler, Ring."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import uah_constants as C
import uah_evaluation as E
import uah_lauf as L


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.3), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


# ------------------------------------------------------------ Ein Lauf

def bild_zustand(lauf, t: int) -> dict:
    """Was die Abbildung nach t Zügen zeigt: Paletten, wir, er, seine erwartete Stelle, Stand („läuft“, „gelöst“, „festgefahren“)."""
    paletten, wir, er = lauf.start
    erwartet, zug = None, None
    n = min(t, len(lauf.zuege))
    if n:
        z = lauf.zuege[n - 1]
        zug = z
        paletten, wir = z.paletten_danach, z.wir
        er = z.er_vorher if z.er_danach is None else z.er_danach
        erwartet = z.er_erwartet if t <= len(lauf.zuege) else None
    if lauf.schritte <= t:
        stand = "gelöst"
    elif lauf.tot_ab is not None and lauf.tot_ab <= t:
        stand = "festgefahren"
    else:
        stand = "läuft"
    return {"paletten": paletten, "wir": wir, "er": er, "erwartet": erwartet, "stand": stand, "zug": zug}


def _achsen(k: int) -> tuple:
    """Achsennamen des Lagers k (0 bis 2)."""
    return ("x", "y") if k == 0 else (f"x{k + 1}", f"y{k + 1}")


def _ecken(f: int, breite: int, rand: float = 0.0) -> tuple:
    z, s = divmod(f, breite)
    return s - 0.5 + rand, s + 0.5 - rand, z - 0.5 + rand, z + 0.5 - rand


def _vielecke(felder, breite: int, rand: float = 0.0) -> tuple:
    """Rechtecke als eine Linienfolge (durch None getrennt), damit ein Trace alle zeichnet."""
    xs, ys = [], []
    for f in sorted(felder):
        x0, x1, y0, y1 = _ecken(f, breite, rand)
        xs += [x0, x1, x1, x0, x0, None]
        ys += [y0, y0, y1, y1, y0, None]
    return xs, ys


def _lagerspuren(k: int, karte) -> list:
    """Alles Feste eines Lagers: Raster, Regale, Stellplätze, Stationen."""
    breite, hoehe = karte["breite"], karte["hoehe"]
    xr, yr = _achsen(k)
    gemeinsam = dict(type="scatter", xaxis=xr, yaxis=yr, hoverinfo="skip", showlegend=False)
    x, y = _vielecke(range(breite * hoehe), breite)
    spuren = [dict(gemeinsam, x=x, y=y, mode="lines", line=dict(color="rgba(128,128,128,0.45)", width=1))]
    x, y = _vielecke(karte["regale"], breite)
    spuren.append(dict(gemeinsam, x=x, y=y, mode="lines", fill="toself", fillcolor=C.FARBE_REGAL, line=dict(width=0)))
    x, y = _vielecke(karte["ziele"], breite, 0.06)
    spuren.append(dict(gemeinsam, x=x, y=y, mode="lines", line=dict(color=C.FARBE_ZIEL, width=2, dash="dash")))
    if karte["stationen"]:
        spuren.append(dict(gemeinsam, mode="text", text=[f"S{n}" for n, _ in karte["stationen"]], textfont=dict(size=10, color="#6b7280"),
                           x=[f % breite for _, f in karte["stationen"]], y=[f // breite - 0.34 for _, f in karte["stationen"]]))
    return spuren


def _bewegte_formen(k: int, karte, zustand: dict) -> list:
    """Paletten, die beiden Stapler und der Ring um die erwartete Stelle des anderen (in Feldkoordinaten)."""
    breite, ziele = karte["breite"], karte["ziele"]
    xr, yr = _achsen(k)

    def kreis(f, radius, **stil):
        z, s = divmod(f, breite)
        return dict(type="circle", xref=xr, yref=yr, x0=s - radius, x1=s + radius, y0=z - radius, y1=z + radius, **stil)

    formen = []
    for f in zustand["paletten"]:
        x0, x1, y0, y1 = _ecken(f, breite, 0.17)
        formen.append(dict(type="rect", xref=xr, yref=yr, x0=x0, x1=x1, y0=y0, y1=y1, fillcolor=C.FARBE_PALETTE,
                           line=dict(color=C.FARBE_ZIEL if f in ziele else "#5c3d18", width=3 if f in ziele else 1)))
    formen.append(kreis(zustand["wir"], 0.3, fillcolor=C.FARBE_WIR, line=dict(color="white", width=1)))
    formen.append(kreis(zustand["er"], 0.3, fillcolor=C.FARBE_ER, line=dict(color="white", width=1)))
    if zustand["erwartet"] is not None:
        formen.append(kreis(zustand["erwartet"], 0.44, fillcolor="rgba(0,0,0,0)", line=dict(color=C.FARBE_ER, width=3, dash="dot")))
    return formen


def _beschriftung(k: int, f: int, breite: int, text: str) -> dict:
    z, s = divmod(f, breite)
    xr, yr = _achsen(k)
    return dict(x=s, y=z, xref=xr, yref=yr, text=text, showarrow=False, font=dict(color="white", size=11))


MITTE = (0.157, 0.5, 0.843)          # Mitte der drei Lager in Papierkoordinaten (make_subplots mit Abstand 0,03)


def _titel(k: int, art: str, lauf, budget: int) -> dict:
    ergebnis = f"gelöst in {lauf.schritte}" if lauf.schritte <= budget else f"nicht in {budget} gelöst"      # wie die Kennzahl darüber
    return dict(x=MITTE[k], y=1.0, xref="paper", yref="paper", xanchor="center", yanchor="bottom",
                text=f"<b>{C.PLANER_NAME[art]}</b><br>{ergebnis}", showarrow=False, font=dict(size=13, color=C.PLANER_FARBE[art]))


def _fusszeile(k: int, zustand: dict) -> dict:
    zug = zustand["zug"]
    if zug is None:
        text = "Start"
    else:
        text = f"Zug {zug.nummer}: {C.AKTION_NAME[zug.aktion]}<br>{L.ANNAHME_TEXT[zug.annahme]}"
    if zustand["stand"] != "läuft":
        text += f"<br><b>{zustand['stand']}</b>"
    return dict(x=MITTE[k], y=0.0, xref="paper", yref="paper", xanchor="center", yanchor="top", text=text, showarrow=False,
                font=dict(size=12), align="center")


def _rahmen(karte, laeufe: dict, t: int, budget: int) -> tuple:
    formen, texte = [], []
    breite = karte["breite"]
    for k, art in enumerate(C.PLANER):
        lauf = laeufe[art]
        z = bild_zustand(lauf, t)
        formen += _bewegte_formen(k, karte, z)
        texte.append(_beschriftung(k, z["wir"], breite, "wir"))
        texte.append(_beschriftung(k, z["er"], breite, "er"))
        texte.append(_titel(k, art, lauf, budget))
        texte.append(_fusszeile(k, z))
    return formen, texte


NACHLAUF = 3            # so viele Züge nach dem Festfahren noch zeigen


def schritte_im_bild(laeufe: dict, budget: int) -> int:
    """Zahl der gezeigten Züge: bis jeder Planer gelöst hat oder (nach kurzem Nachlauf) festgefahren ist, höchstens das Schrittbudget."""
    enden = []
    for lauf in laeufe.values():
        if lauf.schritte <= budget:
            enden.append(lauf.schritte)
        elif lauf.tot_ab is not None and lauf.tot_ab <= budget:
            enden.append(min(lauf.tot_ab + NACHLAUF, budget))
        else:
            enden.append(budget)
    return max(enden)


def _figur(daten: dict):
    """Figur ohne Prüfung jedes Eintrags: bei bis zu 100 Bildern kostet die Prüfung sonst mehrere Sekunden. Dass alles gültig ist, prüft der
    Test (er baut die Figur ein zweites Mal mit Prüfung)."""
    return go.Figure(daten, _validate=False)


def build_lauf(karte: dict, laeufe: dict, budget: int):
    """Die drei Lager nebeneinander mit Schieber und Abspielknopf."""
    grund = make_subplots(rows=1, cols=3, horizontal_spacing=0.03)
    for k in range(3):
        xr, _ = _achsen(k)
        grund.update_xaxes(visible=False, fixedrange=True, row=1, col=k + 1)
        grund.update_yaxes(visible=False, fixedrange=True, autorange="reversed", scaleanchor=xr, row=1, col=k + 1)
    daten = grund.to_dict()
    ende = schritte_im_bild(laeufe, budget)
    rahmen = [_rahmen(karte, laeufe, t, budget) for t in range(ende + 1)]
    daten["data"] = [spur for k in range(3) for spur in _lagerspuren(k, karte)]
    daten["frames"] = [dict(name=str(t), layout=dict(shapes=formen, annotations=texte)) for t, (formen, texte) in enumerate(rahmen)]
    daten["layout"].update(
        shapes=rahmen[0][0], annotations=rahmen[0][1], height=580, margin=dict(l=5, r=5, t=55, b=210), plot_bgcolor="rgba(0,0,0,0)",
        sliders=[dict(active=0, x=0.0, len=1.0, y=-0.2, currentvalue=dict(prefix="nach Zug ", font=dict(size=13)),
                      steps=[dict(label=str(t), method="animate",
                                  args=[[str(t)], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                             for t in range(ende + 1)])],
        updatemenus=[dict(type="buttons", showactive=False, x=0.0, y=-0.62, xanchor="left", yanchor="top", direction="right",
                          buttons=[dict(label="▶ Abspielen", method="animate",
                                        args=[None, dict(mode="immediate", fromcurrent=True, frame=dict(duration=700, redraw=True),
                                                         transition=dict(duration=0))])])])
    return _figur(daten)


def karte_von(welt, stationen) -> dict:
    """Das Feste eines Lagers für die Abbildung; `stationen` = Nummern (1 bis 3) der Stationen, die das Verhalten anfährt."""
    return {"breite": welt.lager.w, "hoehe": welt.lager.h, "regale": set(welt.lager.regale), "ziele": set(welt.lager.ziele),
            "stationen": [(i, welt.frei[welt.stationen[i - 1]]) for i in stationen]}


# ------------------------------------------------------------ Vorgerechnete Experimente

GRUPPEN = (("P", True, "Patrouille, schiebt"), ("P", False, "Patrouille, schiebt nicht"), ("A", True, "Aufträge, schiebt"),
           ("A", False, "Aufträge, schiebt nicht"))


def build_wie_oft(roh):
    """Gelöst in 30 Schritten je Familie, geteilt danach, ob er Paletten schiebt; Fehlerbalken = Standardfehler über die 30 Lager."""
    fig = go.Figure()
    namen = [g[2] for g in GRUPPEN]
    for art in C.PLANER:
        werte = [E.geloest(roh, fam, art, maske=E.schiebt_maske(fam, ob)) for fam, ob, _ in GRUPPEN]
        fig.add_trace(go.Bar(x=namen, y=[w for w, _ in werte], error_y=dict(type="data", array=[se for _, se in werte], color="#555"),
                             name=C.PLANER_NAME[art], marker_color=C.PLANER_FARBE[art],
                             text=[E.zahl(w) for w, _ in werte], textposition="inside",
                             hovertemplate="%{x}: %{y:.1f} %<extra>" + C.PLANER_NAME[art] + "</extra>"))
    fig.update_yaxes(title_text="gelöst in 30 Schritten (%)", range=[0, 105])
    fig.update_layout(barmode="group")
    return _base(fig, 420)


def build_budget(z: dict, budget: int):
    """Gelöst-Anteil über das Schrittbudget für die drei Planer (`z` = auswertung[fam])."""
    fig = go.Figure()
    for art in C.PLANER:
        fig.add_trace(go.Scatter(x=list(E.BUDGETS), y=z["budget"][art], mode="lines", name=C.PLANER_NAME[art],
                                 line=dict(color=C.PLANER_FARBE[art], width=3), hovertemplate="%{x} Schritte: %{y:.1f} %<extra>" + C.PLANER_NAME[art] + "</extra>"))
    fig.add_vline(x=budget, line=dict(color="rgba(128,128,128,0.7)", width=1, dash="dot"), annotation_text="Budget", annotation_position="top")
    fig.update_xaxes(title_text="Schrittbudget")
    fig.update_yaxes(title_text="gelöst (%)", range=[0, 100])
    return _base(fig)
