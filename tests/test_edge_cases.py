"""Randfälle: Lösen mit dem letzten Zug, fremder Stapler nach der Lösung, Abbildungen (mit voller Prüfung), Zustandslesen, Namen."""

import plotly.graph_objects as go
import pytest

import uah_constants as C
import uah_evaluation as E
import uah_lauf as L
import uah_visualization as V
import uah_welt as W


@pytest.fixture(scope="module")
def beispiel(lager):
    """Lager 10000, Familie P, Verhalten P2 (Aufgabe e = 3): hier fahren sich „steht“ und „geradeaus“ fest."""
    kontext = W.Kontext(lager, "P", [1])
    aufgabe = W.aufgaben(lager, "P")[3]
    return lager, {a: L.spielen(kontext, aufgabe, a, lager.nummer, 3, aufzeichnen=True) for a in C.PLANER}


def test_aufgaben_sind_36_mit_3_je_verhalten(lager):
    for fam in C.FAMILIEN:
        aufgaben = W.aufgaben(lager, fam)
        assert len(aufgaben) == C.AUFGABEN
        assert [a[0] for a in aufgaben] == [j for j in range(C.MITGLIEDER) for _ in range(C.JE)]


def test_loesen_faehrt_er_nicht_mehr(beispiel):
    _, laeufe = beispiel
    letzter = laeufe["bekannt"].zuege[-1]
    assert letzter.er_danach is None and letzter.er_erwartet is None
    assert laeufe["bekannt"].schritte == len(laeufe["bekannt"].zuege)
    assert laeufe["bekannt"].geloest(laeufe["bekannt"].schritte) and not laeufe["bekannt"].geloest(laeufe["bekannt"].schritte - 1)


def test_bild_zeigt_stand_und_erwartung(beispiel):
    _, laeufe = beispiel
    assert V.bild_zustand(laeufe["steht"], 0)["erwartet"] is None
    assert V.bild_zustand(laeufe["steht"], 0)["stand"] == "läuft"
    assert V.bild_zustand(laeufe["steht"], 1)["zug"].nummer == 1
    k = laeufe["bekannt"].schritte
    assert V.bild_zustand(laeufe["bekannt"], k)["stand"] == "gelöst"
    assert V.bild_zustand(laeufe["bekannt"], k + 5)["erwartet"] is None
    assert V.bild_zustand(laeufe["steht"], 100)["stand"] == "festgefahren"


def test_bilderzahl_bleibt_im_budget(beispiel):
    _, laeufe = beispiel
    for budget in (10, 30, 100):
        assert 0 < V.schritte_im_bild(laeufe, budget) <= budget


@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_abbildungen_sind_gueltig(daten, beispiel, fam):
    """`build_lauf` baut ohne Prüfung; hier wird die fertige Figur mit Prüfung noch einmal gebaut."""
    w, laeufe = beispiel
    figuren = [V.build_lauf(V.karte_von(w, [1, 2] if fam == "A" else []), laeufe, 100), V.build_wie_oft(daten["roh"]),
               V.build_budget(daten["auswertung"][fam], 30)]
    for fig in figuren:
        neu = go.Figure(fig.to_dict())
        assert neu.layout.to_plotly_json() == fig.layout.to_plotly_json()
    lauf_fig = figuren[0]
    assert len(lauf_fig.frames) == V.schritte_im_bild(laeufe, 100) + 1
    assert len(lauf_fig.layout.sliders[0].steps) == len(lauf_fig.frames)


def test_achsen_gesperrt(beispiel, daten):
    w, laeufe = beispiel
    for fig in (V.build_lauf(V.karte_von(w, []), laeufe, 30), V.build_wie_oft(daten["roh"]), V.build_budget(daten["auswertung"]["P"], 30)):
        for achse in (a for a in fig.to_dict()["layout"] if a.startswith(("xaxis", "yaxis"))):
            assert fig.to_dict()["layout"][achse]["fixedrange"] is True


def test_planer_unbekannt(lager):
    with pytest.raises(ValueError):
        W.planer(None, "anders", 0, W.zufall_agent(1, 1))


def test_namen_aller_verhalten_sind_verschieden_und_nennen_das_schieben():
    namen = [W.verhalten_name(fam, j) for fam in C.FAMILIEN for j in range(C.MITGLIEDER)]
    assert len(set(namen)) == 24
    for fam in C.FAMILIEN:
        for j in range(C.MITGLIEDER):
            assert ("schiebt Paletten" in W.verhalten_name(fam, j)) == W.schiebt(fam, j)
            assert W.schiebt(fam, j) == bool(j % 2)


def test_schiebt_maske_passt_zu_den_verhalten():
    for fam in C.FAMILIEN:
        maske = E.schiebt_maske(fam, True)
        assert [bool(v) for v in maske] == [W.schiebt(fam, e // C.JE) for e in range(C.AUFGABEN)]
        assert (maske != E.schiebt_maske(fam, False)).all()


def test_mehrschritte_ohne_gemeinsam_geloeste():
    roh = {"P": {"bekannt": {"schritte": [[101] * 36]}, "steht": {"schritte": [[101] * 36]}}}
    assert E.mehrschritte(roh, "P", "steht") == {"beide": 0, "mittel": 0.0, "keine_prozent": 0.0, "ab5_prozent": 0.0}
