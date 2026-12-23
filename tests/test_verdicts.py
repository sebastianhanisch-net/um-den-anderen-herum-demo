"""Die Verdikte beidseits ihrer Schwellen, an künstlichen Zahlen."""

import pytest

import uah_constants as C
import uah_evaluation as E
import uah_visualization as V
from uah_lauf import Lauf, Zug


def lauf(schritte, aktionen=(), tot_ab=None):
    zuege = tuple(Zug(i + 1, a, "steht", (), 0, 0, None, (), 0) for i, a in enumerate(aktionen))
    return Lauf("x", schritte, tot_ab, False, ((), 0, 0), zuege)


def laeufe(b, s, g):
    return {"bekannt": b, "steht": s, "gerade": g}


def test_lauf_auch_bekannt_zu_knapp():
    art, text = E.verdikt_lauf(laeufe(lauf(31), lauf(101), lauf(101)), 30)
    assert art == "warning" and text == "Auch mit bekanntem Verhalten lässt sich diese Aufgabe nicht in 30 Schritten lösen."
    assert E.verdikt_lauf(laeufe(lauf(30), lauf(30), lauf(30)), 30)[0] == "success"


def test_lauf_gleiche_und_andere_zuege():
    gleich = E.verdikt_lauf(laeufe(lauf(2, (0, 1)), lauf(2, (0, 1)), lauf(2, (0, 1))), 30)
    anders = E.verdikt_lauf(laeufe(lauf(2, (0, 1)), lauf(2, (1, 0)), lauf(2, (0, 1))), 30)
    assert "dieselben Züge" in gleich[1]
    assert anders[1] == "Die Züge unterscheiden sich, aber alle drei Planer sind nach 2 Schritten fertig."


def test_lauf_mehrschritte_und_nicht_geloest():
    art, text = E.verdikt_lauf(laeufe(lauf(5), lauf(7), lauf(5)), 30)
    assert art == "info" and text == ("Mit bekanntem Verhalten ist die Aufgabe nach 5 Schritten gelöst, mit der Annahme „steht“ nach "
                                      "7 Schritten und mit „geradeaus“ nach 5 Schritten.")
    art, text = E.verdikt_lauf(laeufe(lauf(5), lauf(101, tot_ab=8), lauf(101)), 30)
    assert art == "warning"
    assert "Der Planer „steht“ hat sich festgefahren" in text and "Der Planer „geradeaus“ schafft die Aufgabe nicht in 30 Schritten" in text


def test_lauf_nach_dem_budget_festgefahren_zaehlt_als_nicht_geschafft():
    text = E.verdikt_lauf(laeufe(lauf(5), lauf(101, tot_ab=31), lauf(5)), 30)[1]
    assert "festgefahren" not in text and "schafft die Aufgabe nicht" in text


def zahlen(mit_steht, mit_gerade, ohne_steht, ohne_gerade, se=1.0, gerade_steht=(0.0, 1.0)):
    schieben = {
        "schiebt": {"diff_steht": {"wert": mit_steht}, "diff_gerade": {"wert": mit_gerade}},
        "schiebt_nicht": {"diff_steht": {"wert": ohne_steht}, "diff_gerade": {"wert": ohne_gerade}},
        "abstand_schiebt_minus_nicht_steht": {"wert": mit_steht - ohne_steht, "se": se},
        "abstand_schiebt_minus_nicht_gerade": {"wert": mit_gerade - ohne_gerade, "se": se},
    }
    geloest = {a: {"wert": w, "se": 1.0} for a, w in (("bekannt", 90.0), ("steht", 70.0), ("gerade", 71.0))}
    return {"geloest": geloest, "schieben": schieben, "diff": {"gerade_steht": {"wert": gerade_steht[0], "se": gerade_steht[1]}}}


def test_schrumpft_beidseits_der_halben_schwelle_und_der_zwei_se():
    assert E.schrumpft(zahlen(20.0, 20.0, 9.9, 9.9))
    assert not E.schrumpft(zahlen(20.0, 20.0, 10.0, 9.9))
    assert E.schrumpft(zahlen(20.0, 20.0, 5.0, 5.0, se=7.4))
    assert not E.schrumpft(zahlen(20.0, 20.0, 5.0, 5.0, se=7.6))


def test_wie_oft_text_folgt_der_schwelle():
    assert "schrumpft der Abstand zu „bekannt“ auf 6 bis 7 Punkte" in E.verdikt_wie_oft("P", zahlen(23.5, 21.5, 5.6, 6.9))[1]
    text = E.verdikt_wie_oft("A", zahlen(19.8, 20.7, 10.0, 10.6))[1]
    assert "schrumpft" not in text and "Schiebt er keine Paletten, ist der Abstand zu „bekannt“ 10 bis 11 Punkte" in text


def test_wie_oft_gleichauf_oder_vorne():
    assert "liegen gleichauf" in E.verdikt_wie_oft("P", zahlen(20, 20, 5, 5, gerade_steht=(1.9, 1.0)))[1]
    assert "„geradeaus“ löst 2,1 Punkte mehr" in E.verdikt_wie_oft("P", zahlen(20, 20, 5, 5, gerade_steht=(2.1, 1.0)))[1]
    assert "„steht“ löst 2,1 Punkte mehr" in E.verdikt_wie_oft("P", zahlen(20, 20, 5, 5, gerade_steht=(-2.1, 1.0)))[1]


def kurven(bekannt, steht, ende_bekannt=None, ende_steht=None):
    """Konstante Kurven über das Budget; ab 100 Schritten optional ein anderer Wert."""
    n = len(E.BUDGETS)

    def kurve(wert, ende):
        return [wert] * (n - 1) + [wert if ende is None else ende]

    b = kurve(bekannt, ende_bekannt)
    s = kurve(steht, ende_steht)
    return {"budget": {"bekannt": b, "steht": s, "gerade": s}}


TOT = {"offen": 10, "tot": 6}


def test_budget_knapp_beidseits_der_schwellen():
    assert "nur gut ein Viertel" in E.verdikt_budget("P", 10, kurven(27.8, 22.6), TOT)[1]
    assert "nur knapp ein Viertel" in E.verdikt_budget("A", 10, kurven(23.0, 18.0), TOT)[1]
    assert "nur 19,9 %" in E.verdikt_budget("A", 10, kurven(19.9, 18.0), TOT)[1]
    assert E.verdikt_budget("A", 10, kurven(30.0, 18.0), TOT)[0] == "info"


def test_budget_abstand_bleibt():
    text = E.verdikt_budget("P", 50, kurven(93.0, 81.0, ende_steht=82.0), TOT)[1]
    assert "Bis 100 Schritte ändert sich der Abstand kaum noch" in text and "6 keinen Weg mehr" in text
    assert "kaum noch" not in E.verdikt_budget("P", 49, kurven(93.0, 81.0), TOT)[1]
    assert "kaum noch" not in E.verdikt_budget("P", 50, kurven(93.0, 81.0, ende_steht=84.0), TOT)[1]         # 3 Punkte Änderung
    assert "Auch bei 100 Schritten bleiben" in E.verdikt_budget("P", 30, kurven(93.0, 81.0), TOT)[1]
    ende = E.verdikt_budget("P", 100, kurven(93.0, 81.0), TOT)[1]
    assert "größten gemessenen Budget verschwindet der Abstand nicht" in ende and "kaum noch" not in ende


def test_budget_abstand_verschwindet_wird_nicht_behauptet():
    text = E.verdikt_budget("P", 50, kurven(93.0, 81.0, ende_steht=90.0), TOT)[1]
    assert "bleiben" not in text and "kaum noch" not in text


def test_titel_der_abbildung_folgt_dem_budget():
    """Über der Abbildung darf nicht „gelöst“ stehen, wenn die Kennzahl darüber „nicht gelöst“ zeigt."""
    assert "nicht in 10 gelöst" in V._titel(0, "bekannt", lauf(25), 10)["text"]
    assert "gelöst in 25" in V._titel(0, "bekannt", lauf(25), 25)["text"]


def test_zahl_schreibt_komma():
    assert E.zahl(77.96) == "78,0" and E.zahl(3.0, 0) == "3"


def test_planer_namen_vollstaendig():
    assert set(C.PLANER_NAME) >= set(C.PLANER)


@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_auf_den_gemessenen_zahlen(daten, fam):
    z = daten["auswertung"][fam]
    text = E.verdikt_wie_oft(fam, z)[1]
    assert "gleichauf" in text
    assert ("schrumpft" in text) == (fam == "P")
    for budget in (10, 30, 50, 100):
        art, satz = E.verdikt_budget(fam, budget, z, E.festgefahren(daten["roh"], fam, "steht", budget))
        assert satz.startswith(f"**Bei {budget} Schritten**")
        assert (art == "warning") == (budget == 10)
        assert ("kaum noch" in satz or "verschwindet der Abstand nicht" in satz) == (budget >= 50)
