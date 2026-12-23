"""Jede Zahl der README aus der Messdatei nachgerechnet, die Messdatei aus den Rohdaten, und ein Lager je Familie neu gemessen."""

import json
import math
import re
from pathlib import Path

import pytest

import uah_constants as C
import uah_evaluation as E
import uah_messung as M

ROOT = Path(__file__).resolve().parent.parent
README = re.sub(r"\s+", " ", (ROOT / "README.md").read_text(encoding="utf-8"))


def z(x, stellen=1):
    text = E.zahl(x, stellen)
    return "−" + text[1:] if text.startswith("-") else text


def gleich(a, b):
    if isinstance(a, dict):
        assert set(a) == set(b)
        for k in a:
            gleich(a[k], b[k])
    elif isinstance(a, list):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            gleich(x, y)
    elif isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    else:
        assert a == b


def test_auswertung_und_steht_block_aus_den_rohdaten(daten):
    gleich(json.loads(json.dumps(E.auswertung(daten["roh"]))), daten["auswertung"])
    gleich(json.loads(json.dumps(E.steht_block(daten["roh"]))), daten["steht"])
    assert daten["meta"]["zufalls_seed"] == 20261222 == M.SEED
    assert daten["steht"]["anteil"] == 1.0


@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_erstes_lager_neu_gemessen(daten, fam):
    neu = M.messe_lager(C.LAGER_ERSTES, fam)
    roh = daten["roh"][fam]
    for art in C.PLANER_MESSUNG:
        for feld in ("schritte", "tot_ab", "allein30"):
            assert neu[art][feld] == roh[art][feld][0], (art, feld)
    assert neu["d_start"] == roh["d_start"][0]
    assert neu["d_start_ohne_warten"] == roh["d_start_ohne_warten"][0]


def test_geloest_und_abstaende(daten):
    P, A = daten["auswertung"]["P"], daten["auswertung"]["A"]
    g = lambda f, art: z(f["geloest"][art]["wert"])
    assert f"P: bekannt {g(P, 'bekannt')} %, „steht“ {g(P, 'steht')} %, „geradeaus“ {g(P, 'gerade')} %." in README
    assert f"A: bekannt {g(A, 'bekannt')} %, „steht“ {g(A, 'steht')} %, „geradeaus“ {g(A, 'gerade')} % (je 1080 Aufgaben)" in README
    d = lambda f, k: f"{z(f['diff'][k]['wert'])} ± {z(f['diff'][k]['se'])}"
    assert (f"„steht“ {d(P, 'bekannt_steht')} (P) und {d(A, 'bekannt_steht')} (A) Punkte, „geradeaus“ {d(P, 'bekannt_gerade')} (P) und "
            f"{d(A, 'bekannt_gerade')} (A).") in README
    assert f"ist {d(P, 'gerade_steht')} (P) und {d(A, 'gerade_steht')} (A) Punkte." in README


def test_schieben(daten):
    P, A = daten["auswertung"]["P"]["schieben"], daten["auswertung"]["A"]["schieben"]
    v = lambda s, teil, art: z(s[teil][f"diff_{art}"]["wert"])
    assert (f"fehlen bei 30 Schritten {v(P, 'schiebt_nicht', 'steht')} („steht“) und {v(P, 'schiebt_nicht', 'gerade')} („geradeaus“) Punkte in P "
            f"und {v(A, 'schiebt_nicht', 'steht')} und {v(A, 'schiebt_nicht', 'gerade')} in A; schiebt er, sind es {v(P, 'schiebt', 'steht')} und "
            f"{v(P, 'schiebt', 'gerade')} in P und {v(A, 'schiebt', 'steht')} und {v(A, 'schiebt', 'gerade')} in A.") in README
    for art in ("steht", "gerade"):
        haelfte = A["schiebt"][f"diff_{art}"]["wert"] / 2
        assert A["schiebt_nicht"][f"diff_{art}"]["wert"] >= haelfte          # H6 in A nicht erfüllt
        assert P["schiebt_nicht"][f"diff_{art}"]["wert"] < P["schiebt"][f"diff_{art}"]["wert"] / 2
        assert f"{z(A['schiebt_nicht'][f'diff_{art}']['wert'])} gegen {z(haelfte)}" in README


def test_mehrschritte_und_festgefahren(daten):
    P, A = daten["auswertung"]["P"], daten["auswertung"]["A"]
    m = lambda f, art, k, s=1: z(f["mehrschritte"][art][k], s)
    assert (f"braucht „steht“ in {m(P, 'steht', 'keine_prozent')} % (P) und {m(A, 'steht', 'keine_prozent')} % (A) der Fälle keinen Schritt mehr, "
            f"„geradeaus“ in {m(P, 'gerade', 'keine_prozent')} % und {m(A, 'gerade', 'keine_prozent')} %.") in README
    assert f"Im Mittel sind es {m(P, 'steht', 'mittel', 2)} (P) und {m(A, 'steht', 'mittel', 2)} (A) Schritte mehr mit „steht“." in README
    t = lambda f, art, k: f["festgefahren"][art][k]
    assert (f"gibt es bei {t(P, 'steht', 'tot')} von {t(P, 'steht', 'offen')} (P) und {t(A, 'steht', 'tot')} von {t(A, 'steht', 'offen')} (A)") in README
    assert f"davon wären {t(P, 'steht', 'tot_auch_allein')} (P) und {t(A, 'steht', 'tot_auch_allein')} (A) auch ohne ihn" in README
    assert (f"„geradeaus“: {t(P, 'gerade', 'tot')} von {t(P, 'gerade', 'offen')} (P) und {t(A, 'gerade', 'tot')} von "
            f"{t(A, 'gerade', 'offen')} (A).") in README


def test_budget(daten):
    P, A = daten["auswertung"]["P"]["budget"], daten["auswertung"]["A"]["budget"]
    luecke = lambda k, art, b: k["bekannt"][b - C.BUDGET_MIN] - k[art][b - C.BUDGET_MIN]
    assert (f"noch {z(luecke(P, 'steht', 100))} („steht“) und {z(luecke(P, 'gerade', 100))} („geradeaus“) Punkte in P und "
            f"{z(luecke(A, 'steht', 100))} und {z(luecke(A, 'gerade', 100))} in A.") in README
    assert f"nur {z(P['bekannt'][0])} % (P) bzw. {z(A['bekannt'][0])} % (A)" in README


def test_hypothesen_an_den_zahlen(daten):
    """H1 bis H5 und H7 bis H9 der README an den gemessenen Werten."""
    for fam in C.FAMILIEN:
        f = daten["auswertung"][fam]
        for art in ("steht", "gerade"):
            d = f["diff"][f"bekannt_{art}"]
            assert d["wert"] >= 10 and d["wert"] > 2 * d["se"]
            k = f["budget"]
            i50, i100 = 50 - C.BUDGET_MIN, 100 - C.BUDGET_MIN
            l50, l100 = k["bekannt"][i50] - k[art][i50], k["bekannt"][i100] - k[art][i100]
            assert l100 >= 8 and abs(l50 - l100) <= 2.5
            assert f["mehrschritte"][art]["keine_prozent"] >= 50
        g = f["diff"]["gerade_steht"]
        assert abs(g["wert"]) < 2 * g["se"]
        assert f["festgefahren"]["steht"]["tot"] >= f["festgefahren"]["steht"]["offen"] / 2
        assert f["warten"]["kuerzer"] <= 0.01 * f["warten"]["loesbar"]
        assert f["budget"]["bekannt"][0] < 30
    for art in ("steht", "gerade"):
        verlust = lambda fam: daten["auswertung"][fam]["diff"][f"{art}_{art}0"]["wert"]
        assert verlust("A") >= 5 and verlust("P") < verlust("A")


def test_zufallszug_und_warten(daten):
    P, A = daten["auswertung"]["P"], daten["auswertung"]["A"]
    g = lambda f, art: z(f["geloest"][art]["wert"])
    assert (f"löst „steht“ in 30 Schritten {g(P, 'steht0')} % (P) und {g(A, 'steht0')} % (A), „geradeaus“ {g(P, 'gerade0')} % und "
            f"{g(A, 'gerade0')} %.") in README
    d = lambda f, k: z(f["diff"][k]["wert"])
    assert (f"In A sind das {d(A, 'steht_steht0')} und {d(A, 'gerade_gerade0')} Punkte weniger, in P {d(P, 'steht_steht0')} und "
            f"{d(P, 'gerade_gerade0')}.") in README
    w = lambda f: f"{f['warten']['kuerzer']} von {f['warten']['loesbar']}"
    assert f"in {w(P)} (P) und {w(A)} (A) lösbaren Aufgaben" in README


def test_modellangaben(daten):
    assert daten["meta"]["lager"] == list(range(10000, 10030))
    assert C.AUFGABEN == 36 and len(daten["meta"]["lager"]) * C.AUFGABEN == 1080
    for fam in C.FAMILIEN:
        assert daten["steht"][fam]["geloest"]["faelle"] == 1080
    assert "1080 je Familie" in README and "mindestens 8 Züge" in README.replace("\n", " ")
