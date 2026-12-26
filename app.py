"""Um den anderen herum planen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück 9 der Reihe „Viele Fahrzeuge, eine Fläche“ (Abschluss „Wenn einer nicht mitmacht“): In einem kleinen Palettenlager fährt ein fremder
Stapler nach einer eigenen Regel. Unser Stapler plant nach jedem Schritt neu und nimmt über den anderen entweder die Regel, das Stehenbleiben
oder das Geradeausfahren an.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import uah_constants as C
import uah_evaluation as E
import uah_lauf as L
import uah_visualization as V
import uah_welt as W
from uah_layout import dunkles_design, kopf_css
from uah_presets import (
    VERHALTEN,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    sync_query_params,
    verhalten_zerlegen,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Um den anderen herum planen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _daten():
    return E.lade()


@st.cache_data(show_spinner="Drei Planer fahren die Aufgabe ...", max_entries=64)
def _lauf(lager: int, fam: str, j: int):
    """Die erste der drei Testaufgaben dieses Verhaltens in diesem Lager, mit allen drei Planern bis 100 Schritte."""
    w = W.welt(lager)
    kontext = W.Kontext(w, fam, [j])
    e = j * C.JE
    aufgabe = W.aufgaben(w, fam)[e]
    laeufe = {art: L.spielen(kontext, aufgabe, art, lager, e, aufzeichnen=True) for art in C.PLANER}
    mit = W.familie(fam)[j]
    stationen = [i + 1 for i in mit[1]] if fam == "A" else []
    return V.karte_von(w, stationen), laeufe


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in uah_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Um den anderen herum planen")
st.markdown(
    """
In den Stücken davor (`jeder-fuer-sich-demo` bis `fahrzeug-auftraege-demo`) steuern wir **alle** Fahrzeuge. Jetzt fährt ein **fremder
Stapler** mit, der nach seiner eigenen Regel handelt und auf unsere Wünsche keine Rücksicht nimmt. Die Frage: **Was kostet es, ihn als
stehend oder als geradeaus fahrend anzunehmen**, statt seine Regel zu kennen? Dieses und die beiden folgenden Stücke nutzen eine eigene
kleine Lagerwelt (5×5 Felder, Paletten zum Schieben), nicht die Fläche der Stücke davor.

Weiter unten: drei **🔬 Experimente**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/um-den-anderen-herum-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
In einem kleinen Lager schiebt unser Stapler Paletten auf ihre Stellplätze, während ein zweiter Stapler nach seiner eigenen Regel fährt. Lenken können wir ihn nicht. Der Planer nimmt deshalb etwas über ihn an: Er bleibe stehen, oder er fahre geradeaus weiter. Nach jedem Schritt schaut er nach, wo der andere wirklich ist, und plant neu. Zum Vergleich läuft ein Planer, der die Regel des anderen kennt. Der Abstand zwischen beiden ist der Preis der Annahme. Die Demo zeigt ihn an ausgedachten Lagern und sagt auch, wo der einfache Planer in eine Sackgasse gerät.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/um-den-anderen-herum-erklaert.html)
        """
    )
# erklaerseite:einfach:end

daten = _daten()
auswertung = daten["auswertung"]
wp, wa = auswertung["P"]["warten"], auswertung["A"]["warten"]

with st.expander("So funktioniert Um den anderen herum planen", expanded=True):
    st.markdown(
        f"""
1. **Das Lager** hat 5×5 Felder, 3 Regale, 2 Paletten und 2 Stellplätze. Unser Stapler zieht oben, unten, links, rechts oder **wartet**; er
   schiebt Paletten, ziehen kann er nicht. Ziel: beide Paletten auf den Stellplätzen. Je Schritt ziehen **erst wir, dann er**.
2. **Der andere** fährt nach einer von zwölf Verhaltensweisen je Familie. **Patrouille:** geradeaus; ist der Weg versperrt, dreht er (rechts,
   links oder kehrt). **Aufträge:** pendelt zwischen zwei von drei Stationen. Er fährt jeden oder jeden zweiten Schritt, mit oder ohne Paletten
   zu schieben.
3. **Drei Planer** rechnen nach **jedem** Schritt neu (kürzester Weg bis alle Paletten stehen): **„steht“** nimmt an, er bleibe, wo er ist;
   **„geradeaus“**, er fahre jeden Schritt in der zuletzt gesehenen Richtung weiter, schiebe Paletten und bleibe vor Hindernissen stehen;
   **Verhalten bekannt** (zum Vergleich) kennt Regel, Richtung und Takt.
4. **Drei Festlegungen:** (a) Bei gleich kurzen Wegen gilt der erste Zug der Reihenfolge oben, unten, links, rechts, warten. (b) Ist das Ziel
   mit ihm unter der Annahme nicht erreichbar, planen „steht“ und „geradeaus“, als wäre er nicht da („geradeaus“ vorher wie „steht“).
   (c) Sehen sie dieselbe Lage wieder, ziehen sie **zufällig** (gegen Endlosschleifen), nur unter Zügen, nach denen das Lager ohne ihn lösbar bleibt.

Bei **bekanntem** Verhalten bringt die eigene Aktion „warten“ fast nichts: Einen kürzeren Weg gibt es mit ihr in {wp['kuerzer']} von
{wp['loesbar']} (Patrouille) und {wa['kuerzer']} von {wa['loesbar']} lösbaren Aufgaben (Aufträge). Das heißt **nicht**, dass Abwarten unnütz
wäre: Stehen bleiben kann unser Stapler auch ohne diese Aktion, indem er gegen eine Wand, ein Regal oder den anderen fährt.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    st.header("⚙️ Einstellungen")
    lager = st.slider("Lager", *bounds("lager_slider"), key="lager_slider", help="Die 30 Testlager der Messung.")
    code = st.selectbox("Verhalten des anderen", VERHALTEN, key="verhalten_select", format_func=lambda c: W.verhalten_name(*verhalten_zerlegen(c)),
                        help="Familie (P Patrouille, A Aufträge) und Nummer. Er fährt genau nach dieser Regel.")
    budget = st.slider("Schrittbudget", *bounds("budget_slider"), key="budget_slider",
                       help="So viele Züge haben wir, um beide Paletten zu stellen. Die Planer kennen das Budget nicht.")

sync_query_params({"lager_slider": int(lager), "verhalten_select": code, "budget_slider": int(budget)})

lager, budget = int(lager), int(budget)
fam, j = verhalten_zerlegen(code)
karte, laeufe = _lauf(lager, fam, j)

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Ein Lauf")
st.caption(f"Lager {lager}, {W.verhalten_name(fam, j)}: die erste der drei Testaufgaben. Alle drei Planer starten gleich und haben {budget} Schritte.")
m1, m2, m3 = st.columns(3)
for spalte, art in zip((m1, m2, m3), C.PLANER):
    lauf = laeufe[art]
    wert = f"{lauf.schritte} Schritte" if lauf.geloest(budget) else "nicht gelöst"
    bekannt = laeufe["bekannt"]
    if art == "bekannt":
        spalte.metric(C.PLANER_NAME[art], wert, delta="Referenz", delta_color="off", delta_arrow="off")
    elif lauf.geloest(budget) and bekannt.geloest(budget):
        mehr = lauf.schritte - bekannt.schritte
        spalte.metric(C.PLANER_NAME[art], wert, delta=f"{mehr:+d} Schritte", delta_color="off" if mehr == 0 else "inverse", delta_arrow="off")
    else:
        spalte.metric(C.PLANER_NAME[art], wert)
st.plotly_chart(V.build_lauf(karte, laeufe, budget), width="stretch", key="lauf_chart")
stationen_hinweis = " S1 bis S3 sind die Stationen, zwischen denen er pendelt." if fam == "A" else ""
st.caption("Blau: unser Stapler. Rot: der andere. Braun: Paletten; gestrichelt: Stellplätze; grau: Regale. Der gepunktete rote Ring zeigt, wo der "
           "Planer ihn nach diesem Zug erwartet, der rote Punkt, wo er wirklich steht. Ohne Ring hat der Planer keine Erwartung." + stationen_hinweis)
kind, text = E.verdikt_lauf(laeufe, budget)
getattr(st, kind)(text)

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Wie oft geht es schief?")
st.caption("Vorgerechnet, 30 Schritte: die Lager 10000 bis 10029, 36 Aufgaben je Lager (3 je Verhalten), also 1080 je Familie. Fehlerbalken: "
           "Standardfehler über die 30 Lager.")
st.plotly_chart(V.build_wie_oft(daten["roh"]), width="stretch", key="wie_oft_chart")
kind, text = E.verdikt_wie_oft(fam, auswertung[fam])
getattr(st, kind)(text)
st.markdown(E.satz_dazu(auswertung[fam]))

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Reicht mehr Zeit?")
st.caption(f"Vorgerechnet, Familie {C.FAMILIE_NAME[fam]} (die des eingestellten Verhaltens), 1080 Aufgaben: Anteil gelöst je Schrittbudget.")
st.plotly_chart(V.build_budget(auswertung[fam], budget), width="stretch", key="budget_chart")
kind, text = E.verdikt_budget(fam, budget, auswertung[fam], E.festgefahren(daten["roh"], fam, "steht", budget))
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Wir kennen seine Regel** (nur im Vergleich „Verhalten bekannt“) | Ohne die Regel nehmen wir hier „steht“ oder „geradeaus“ an; das kostet Aufgaben (Experiment 2). | `wer-ist-der-andere-demo` (Verhalten aus dem Verlauf erschließen) |
| **Er richtet sich nicht nach uns** | Auf uns reagiert er nur wie auf ein Hindernis: Stehen wir ihm im Weg, wartet er oder dreht ab. Ein Verhalten, das schon auf unsere Nähe reagiert, ist hier nicht gemessen. | `der-andere-reagiert-demo` |
| **Ein anderer, ein 5×5-Lager, selbst entworfene Verhaltensweisen** | Größere Lager, mehrere andere oder andere Verhaltensweisen sind nicht gemessen; über wirkliche Lager sagt die Seite nichts. | – |
| **Verwandt, aber anders** | `value-iteration-demo` plant auf rutschendem Raster, ohne zweiten Akteur; `verzoegerte-fahrzeuge-demo` und `optimale-wege-demo` steuern alle Fahrzeuge selbst. | – |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/um-den-anderen-herum-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Lager, die Lage (Paletten, unser Feld, sein Feld) und die Verhaltensregel des anderen. Gesucht ist in jedem Schritt ein Zug, nach dem alle Paletten in möglichst wenigen Zügen auf den Stellplätzen stehen.

| Symbol | Bedeutung |
|---|---|
| $x = (c, r, s)$ | Lage: Paletten $c$, unser Feld $r$, sein Feld $s$ (beobachtbar) |
| $m$ | verborgener Zustand des anderen: Richtung bzw. Auftrag, Takt |
| $a$ | unser Zug: oben, unten, links, rechts oder warten |
| $f(x, m, a)$ | Folgelage und Folgezustand: erst unser Zug, dann seine Regel |
| $d(x, m)$ | kleinste Zahl von Zügen bis gelöst bei bekannter Regel |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/um-den-anderen-herum-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Lager, die Lage (Paletten, unser Feld, sein Feld) und die Verhaltensregel des anderen. Gesucht ist in jedem Schritt
ein Zug, nach dem alle Paletten in möglichst wenigen Zügen auf den Stellplätzen stehen.

| Zeichen | Bedeutung |
|---|---|
| $x = (c, r, s)$ | Lage: Paletten $c$, unser Feld $r$, sein Feld $s$ (beobachtbar) |
| $m$ | verborgener Zustand des anderen: Richtung bzw. Auftrag, Takt |
| $a$ | unser Zug: oben, unten, links, rechts oder warten |
| $f(x, m, a)$ | Folgelage und Folgezustand: erst unser Zug, dann seine Regel |
| $d(x, m)$ | kleinste Zahl von Zügen bis gelöst bei bekannter Regel |

**Verhalten bekannt.** $d(x, m) = 1$, wenn ein Zug alle Paletten stellt, sonst $d(x, m) = 1 + \min_a d(f(x, m, a))$, unendlich, wenn kein Zug endlich
ist. Es wird rückwärts von den lösenden Zügen aus gerechnet; gespielt wird der erste Zug mit dem kleinsten Wert. Weil $d$ exakt ist, ist kein Plan
mit weniger Zügen möglich (bei bekanntem Verhalten, in diesem Modell).

**„steht“.** Dieselbe Rechnung mit $s' = s$ (er bewegt sich nicht). **„geradeaus“.** Mit $s' = $ Feld in der zuletzt gesehenen Richtung, er
schiebt Paletten und bleibt vor Hindernissen stehen; vor seiner ersten Bewegung wie „steht“. Beide rechnen nach jedem Schritt neu aus der
beobachteten Lage.

**Gelöst im Budget $b$:** die Aufgabe ist nach höchstens $b$ Zügen fertig; angegeben ist der Anteil über 1080 Aufgaben je Familie, in
Experiment 2 mit dem Standardfehler über die 30 Lager.

**Zufall.** Die Startlagen (unser Feld und die Paletten unter den Lagen, die ohne ihn mindestens 8 Züge brauchen; dazu sein Feld und sein
verborgener Zustand) und die Zufallszüge kommen aus SplitMix64.

**Literatur.** M. Phillips, M. Likhachev (2011): SIPP: Safe Interval Path Planning for Dynamic Environments, ICRA (das Behandeln beweglicher
Hindernisse als stehend mit ständigem Neuplanen ist dort als üblich beschrieben, verliert aber Optimalität und kann keinen Weg finden, obwohl es
einen gibt). D. Silver (2005): Cooperative Pathfinding, AIIDE (unterscheidet das Planen mit bekannten Wegen der anderen vom Planen, bei dem ihre
Wege vorhergesagt werden müssen).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
