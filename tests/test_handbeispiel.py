"""Das Handbeispiel aus dem Plan: 3×3 Felder ohne Regal, eine Palette, ein Stellplatz; er ist eine Patrouille, die rechts dreht, jeden Schritt fährt
und nicht schiebt. Erwartet: bekannt 4 Schritte, „steht“ 8, „geradeaus“ 7. Feldnummern zeilenweise von 0 bis 8."""

from itertools import product

import orakel_welt as O
import pm_welt as pw
import pn_agenten as pa
import pn_fremd as pf
import pytest

import uah_constants as C
import uah_lauf as L
import uah_suche  # noqa: F401
import uah_welt as W

ER = ("P", "rechts", 1, False)
AUFGABE = (0, 4, 8, 6, 2)              # Verhalten 0, Palette auf 4, wir auf 8, er auf 6 mit Blick nach links
NAMEN = ("oben", "unten", "links", "rechts", "warten")


class Klein(pf.Welt):
    def __init__(self):
        self.nummer, self.h, self.w, self.k = 0, 3, 3, 1
        self.lager = pw.Lager(3, 3, (), (5,))
        self._geometrie()
        self.d_frei = self._abstand_ohne_fremden()
        self.stationen, self._wege = [], {}


class Kontext:
    obs = pa.LagerKontext.obs

    def __init__(self):
        self.w, self.mitglieder = Klein(), [ER]
        self.modelle = {0: self.w.modell(ER)}
        self.steht = self.w.modell(("steht",))
        self.gerade = {C.GERADE_REGEL: self.w.modell(("G",) + C.GERADE_REGEL)}


@pytest.fixture(scope="module")
def laeufe():
    k = Kontext()
    return {art: L.spielen(k, AUFGABE, art, 0, 0, 30, aufzeichnen=True) for art in C.PLANER}


def tabelle(lauf):
    """Je Zug (unser Zug, unser Feld, sein Feld danach)."""
    return [(NAMEN[z.aktion], z.wir, z.er_danach) for z in lauf.zuege]


def test_schrittzahlen(laeufe):
    assert [laeufe[a].schritte for a in C.PLANER] == [4, 8, 7]
    assert all(z.annahme != L.ZUFALL for lauf in laeufe.values() for z in lauf.zuege)      # keine Lage kehrt wieder


def test_bekannt(laeufe):
    assert tabelle(laeufe["bekannt"]) == [("links", 7, 3), ("links", 6, 0), ("oben", 3, 1), ("rechts", 4, None)]


def test_steht_plant_zweimal_ohne_ihn(laeufe):
    assert tabelle(laeufe["steht"]) == [("oben", 5, 3), ("oben", 2, 0), ("unten", 5, 1), ("unten", 8, 2), ("links", 7, 5), ("links", 6, 8),
                                        ("oben", 3, 7), ("rechts", 4, None)]
    assert [z.nummer for z in laeufe["steht"].zuege if z.annahme == L.OHNE] == [2, 6]


def test_geradeaus_und_seine_erwartung(laeufe):
    zuege = laeufe["gerade"].zuege
    assert tabelle(laeufe["gerade"]) == [("oben", 5, 3), ("unten", 8, 0), ("links", 7, 1), ("links", 6, 2), ("oben", 3, 5), ("links", 3, 8),
                                         ("rechts", 4, None)]
    assert zuege[0].annahme == L.STEHT and zuege[1].annahme == L.GERADE
    assert (zuege[1].er_erwartet, zuege[1].er_danach) == (0, 0)          # Vorhersage richtig
    assert (zuege[2].er_erwartet, zuege[2].er_danach) == (0, 1)          # Vorhersage falsch


def test_genau_eine_folge_in_vier_schritten():
    w = Klein()
    l = O.Lager(w)
    start = O.aufgabe_lesen(w, AUFGABE)

    def spiele(folge):
        paletten, wir, er, m = start
        for t, a in enumerate(folge):
            paletten, wir = O.unser_zug(l, paletten, wir, er, a)
            if paletten == l.ziele:
                return t + 1
            paletten, er, m = O.er_zug(l, ER, paletten, wir, er, m)
        return None

    for n in (1, 2, 3):
        assert not [f for f in product(range(5), repeat=n) if spiele(f) == n]
    vier = [f for f in product(range(5), repeat=4) if spiele(f) == 4]
    assert [[NAMEN[a] for a in f] for f in vier] == [["links", "links", "oben", "rechts"]]


def test_zustand_zerlegen_ist_umkehrbar():
    w = Klein()
    x = W.zusammensetzen(w, 4, 8, 6)
    assert W.zerlegen(w, x) == ((4,), 8, 6)
