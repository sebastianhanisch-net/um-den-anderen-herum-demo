"""Orakel: ein zweiter, unabhängig geschriebener Rechenweg (`orakel_welt.py`: Punkte statt Feldnummern, Paletten als Menge, Vorwärtssuchen statt
Rückwärtstabellen) gegen den Kern und die schnellen Fassungen in `uah_suche`."""

import numpy as np
import orakel_welt as O
import pytest

import uah_constants as C
import uah_lauf as L
import uah_suche as S
import uah_welt as W

ALLE = [(fam, j) for fam in C.FAMILIEN for j in range(C.MITGLIEDER)]


@pytest.mark.parametrize("fam,j", ALLE)
def test_uebergang_wie_der_zweite_rechenweg(lager, fam, j):
    """Zufällige Lagen: unser Zug und sein Schritt, Tabelle gegen Regel. Zugleich je ein Verhalten beider Familien."""
    w, mitglied = lager, W.familie(fam)[j]
    nach, fertig, _, anzahl = w.modell(mitglied)
    l = O.Lager(w)
    zf = np.random.default_rng(1000 * j + (0 if fam == "P" else 1))
    geprueft = 0
    while geprueft < 300:
        c, r, s = (int(v) for v in (zf.integers(w.C), zf.integers(w.F), zf.integers(w.F)))
        m, a = int(zf.integers(anzahl)), int(zf.integers(5))
        x = W.zusammensetzen(w, c, r, s)
        if not w.gueltig[x]:
            continue
        geprueft += 1
        paletten, wir, er = O.aufgabe_lesen(w, (j, c, r, s, m))[:3]
        p, neu_wir = O.unser_zug(l, paletten, wir, er, a)
        assert bool(fertig[x * anzahl + m, a]) == (p == l.ziele)
        if p != l.ziele:
            p2, er2, m2 = O.er_zug(l, mitglied, p, neu_wir, er, m)
            y, m_soll = divmod(int(nach[x * anzahl + m, a]), anzahl)
            paletten_ist, wir_ist, er_ist = W.zerlegen(w, y)
            assert (frozenset(O.punkt(w, f) for f in paletten_ist), O.punkt(w, wir_ist), O.punkt(w, er_ist), m_soll) == (p2, neu_wir, er2, m2)


@pytest.mark.parametrize("fam", C.FAMILIEN)
def test_planer_wie_der_zweite_rechenweg(lager, fam):
    """Zugfolgen der vier einfachen Planer (mit Grund je Zug) und Schrittzahl samt erstem Zug bei bekanntem Verhalten."""
    w = lager
    gewaehlt = [0, 1, 6, 11]
    kontext = W.Kontext(w, fam, gewaehlt)
    l = O.Lager(w)
    for e, ep in enumerate(W.aufgaben(w, fam)):
        j = ep[0]
        if e % C.JE or j not in gewaehlt:
            continue
        verhalten = W.familie(fam)[j]
        start = O.aufgabe_lesen(w, ep)
        assert O.schritte_allein(l, start[0], start[1]) >= 8
        lauf = (w.nummer * 64 + e) % 65536
        for art, gerade, zufall in (("steht", False, True), ("gerade", True, True), ("steht0", False, False), ("gerade0", True, False)):
            soll_n, soll_z, gruende = O.spiele_einfach(l, verhalten, *start, gerade, zufall, lauf, C.BUDGET_STANDARD)
            ist = L.spielen(kontext, ep, art, w.nummer, e, C.BUDGET_STANDARD, aufzeichnen=True)
            assert (ist.schritte, [z.aktion for z in ist.zuege], [z.annahme for z in ist.zuege]) == (soll_n, soll_z, gruende), (e, art)
        d, erster = O.bekannt(l, verhalten, *start)
        ist = L.spielen(kontext, ep, "bekannt", w.nummer, e, aufzeichnen=True)
        assert ist.schritte == (d if d is not None and d <= C.HORIZONT else C.HORIZONT + 1)
        if d is not None:
            assert ist.zuege[0].aktion == erster


@pytest.mark.parametrize("fam,j", [("P", 0), ("P", 3), ("A", 5), ("A", 10)])
def test_schnelle_suche_und_tabelle_gleich_dem_kern(lager, fam, j):
    mitglied = W.familie(fam)[j]
    schnell = lager.modell(mitglied)
    kern_suche, S.pf.suche_rueckwaerts = S.pf.suche_rueckwaerts, S.ORIGINAL
    try:
        kern = S.ORIGINAL_MODELL(lager, mitglied)
    finally:
        S.pf.suche_rueckwaerts = kern_suche
    assert schnell[3] == kern[3]
    for a, b in zip(schnell[:3], kern[:3]):
        assert np.array_equal(a, b)


@pytest.mark.parametrize("mitglied", [("steht",), ("G", "bleibt", 1, True)])
def test_annahme_modelle_gleich_dem_kern(lager, mitglied):
    schnell = lager.modell(mitglied)
    kern_suche, S.pf.suche_rueckwaerts = S.pf.suche_rueckwaerts, S.ORIGINAL
    try:
        kern = S.ORIGINAL_MODELL(lager, mitglied)
    finally:
        S.pf.suche_rueckwaerts = kern_suche
    for a, b in zip(schnell[:3], kern[:3]):
        assert np.array_equal(a, b)


def test_warten_nicht_noetig_wird_auch_von_vorn_bestaetigt(lager):
    """`d_start_ohne_warten` kommt aus derselben Rückwärtssuche mit vier Aktionen; für ein Verhalten von vorn nachgerechnet."""
    w, mitglied = lager, W.familie("P")[0]
    nach, fertig, d, anzahl = w.modell(mitglied)
    gueltig = np.repeat(w.gueltig, anzahl)
    ohne = S.suche_rueckwaerts(nach[:, :4], fertig[:, :4], gueltig)
    l = O.Lager(w)
    for ep in W.aufgaben(w, "P")[:3]:
        start = O.aufgabe_lesen(w, ep)

        def schritt(z, a):
            p, r = O.unser_zug(l, z[0], z[1], z[2], a)
            if p == l.ziele:
                return z, True
            p2, s2, m2 = O.er_zug(l, mitglied, p, r, z[2], z[3])
            return (p2, r, s2, m2), False

        gross = W.zusammensetzen(w, ep[1], ep[2], ep[3]) * anzahl + ep[4]
        soll = O.bester_erster_zug(start, schritt, 4)[0]
        assert int(ohne[gross]) == (soll if soll is not None else -1)
        assert int(d[gross]) <= int(ohne[gross]) or int(ohne[gross]) < 0
