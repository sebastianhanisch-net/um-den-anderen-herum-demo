"""Zweiter Rechenweg für die Orakel-Tests: dieselben Regeln, neu und einzeln geschrieben (Felder als Zeile und Spalte, Paletten als Menge, keine
Tabellen, keine Arrays), Planer als Vorwärtssuchen. Vom kopierten Kern kommen nur das Lager selbst (Regale, Stellplätze, Stationen) und der
Zufallsgenerator."""

import pm_rng
import pn_fremd as pf

SCHRITT = ((-1, 0), (1, 0), (0, -1), (0, 1))          # oben, unten, links, rechts
WARTEN = 4
UHRZEIGER = {0: 3, 3: 1, 1: 2, 2: 0}                  # Rechtsdrehung: oben -> rechts -> unten -> links
GEGEN = {0: 2, 2: 1, 1: 3, 3: 0}                      # Linksdrehung
KEHRT = {0: 1, 1: 0, 2: 3, 3: 2}


def punkt(w, f):
    return divmod(f, w.lager.w)


class Lager:
    """Das Lager als Menge befahrbarer Punkte."""

    def __init__(self, w):
        self.h, self.b = w.lager.h, w.lager.w
        self.regale = {divmod(f, self.b) for f in w.lager.regale}
        self.ziele = frozenset(divmod(f, self.b) for f in w.lager.ziele)
        self.stationen = [punkt(w, w.frei[i]) for i in w.stationen]

    def neben(self, p, a):
        q = (p[0] + SCHRITT[a][0], p[1] + SCHRITT[a][1])
        return q if 0 <= q[0] < self.h and 0 <= q[1] < self.b and q not in self.regale else None


def unser_zug(L, paletten, wir, er, a):
    """(Paletten, unser Feld) nach unserem Zug; `er` = None, wenn er nicht da ist."""
    if a == WARTEN:
        return paletten, wir
    t = L.neben(wir, a)
    if t is None or t == er:
        return paletten, wir
    if t not in paletten:
        return paletten, t
    u = L.neben(t, a)
    if u is None or u == er or u in paletten:
        return paletten, wir
    return (paletten - {t}) | {u}, t


def fahrt(L, paletten, wir, er, a, schiebend):
    """Sein Fahrversuch: (Paletten, sein Feld) oder None."""
    t = L.neben(er, a)
    if t is None or t == wir:
        return None
    if t not in paletten:
        return paletten, t
    u = L.neben(t, a)
    if not schiebend or u is None or u == wir or u in paletten:
        return None
    return (paletten - {t}) | {u}, t


def weg_zum(L, ziel, sperre):
    """Schritte zum Ziel je erreichbarem Feld (leer, wenn das Ziel gesperrt ist)."""
    abstand = {} if ziel in sperre else {ziel: 0}
    rand = list(abstand)
    while rand:
        neu = []
        for p in rand:
            for a in range(4):
                q = L.neben(p, a)
                if q is not None and q not in abstand and q not in sperre:
                    abstand[q] = abstand[p] + 1
                    neu.append(q)
        rand = neu
    return abstand


def er_zug(L, verhalten, paletten, wir, er, m):
    """Sein Schritt nach seiner Regel: (Paletten, sein Feld, neuer verborgener Zustand)."""
    fam, regel, takt, schiebend = verhalten
    basis = 4 if fam == "P" else 2
    richtung, phase = m % basis, m // basis
    if takt == 2 and phase == 1:
        return paletten, er, richtung
    plus = basis if takt == 2 else 0
    if fam == "P":
        erg = fahrt(L, paletten, wir, er, richtung, schiebend)
        if erg is None:
            richtung = {"rechts": UHRZEIGER, "links": GEGEN, "kehrt": KEHRT}[regel][richtung]
            erg = fahrt(L, paletten, wir, er, richtung, schiebend)
        erg = erg or (paletten, er)
        return erg[0], erg[1], richtung + plus
    auftrag = richtung
    stationen = [L.stationen[regel[0]], L.stationen[regel[1]]]
    if er == stationen[auftrag]:
        auftrag = 1 - auftrag
    abstand = weg_zum(L, stationen[auftrag], set() if schiebend else set(paletten))
    wahl = None
    if er in abstand:
        for a in range(4):
            q = L.neben(er, a)
            if q is not None and abstand.get(q) == abstand[er] - 1:
                wahl = a
                break
    if wahl is None:
        if er != stationen[auftrag]:
            auftrag = 1 - auftrag
        return paletten, er, auftrag + plus
    erg = fahrt(L, paletten, wir, er, wahl, schiebend) or (paletten, er)
    return erg[0], erg[1], auftrag + plus


# ------------------------------------------------------------ Vorwärtssuchen

def bester_erster_zug(start, schritt, aktionen, grenze=10_000):
    """(Schritte, erster Zug) einer Breitensuche vorwärts; bei gleich kurzen Wegen der kleinste erste Zug. (None, None) = unlösbar.

    `schritt(z, a)` -> (Folgezustand, gelöst)."""
    ebene = {start: None}                      # Zustand -> kleinster erster Zug auf kürzestem Weg
    gesehen = {start}
    for n in range(1, grenze + 1):
        neu, treffer = {}, []
        for z, erster in ebene.items():
            for a in range(aktionen):
                z2, fertig = schritt(z, a)
                wahl = a if erster is None else erster
                if fertig:
                    treffer.append(wahl)
                elif z2 not in gesehen:
                    if z2 not in neu or wahl < neu[z2]:
                        neu[z2] = wahl
        if treffer:
            return n, min(treffer)
        if not neu:
            return None, None
        gesehen.update(neu)
        ebene = neu
    return None, None


def schritte_allein(L, paletten, wir):
    """Schritte bis gelöst ohne den anderen (0 = schon gelöst, None = unlösbar)."""
    if paletten == L.ziele:
        return 0

    def schritt(z, a):
        p, r = unser_zug(L, z[0], z[1], None, a)
        return (p, r), p == L.ziele

    return bester_erster_zug((paletten, wir), schritt, 4)[0]


def bekannt(L, verhalten, paletten, wir, er, m):
    """(Schritte, erster Zug) bei bekanntem Verhalten."""
    def schritt(z, a):
        p, r = unser_zug(L, z[0], z[1], z[2], a)
        if p == L.ziele:
            return z, True
        p2, s2, m2 = er_zug(L, verhalten, p, r, z[2], z[3])
        return (p2, r, s2, m2), False

    return bester_erster_zug((paletten, wir, er, m), schritt, 5)


# ------------------------------------------------------------ die einfachen Planer

class Einfach:
    """„steht“ (gerade=False) oder „geradeaus“ (gerade=True) mit den Festlegungen der Seite."""

    def __init__(self, L, gerade, mit_zufall, lauf):
        self.L, self.gerade, self.mit_zufall = L, gerade, mit_zufall
        self.lauf, self.zaehler = lauf, 0
        self.gesehen_lagen, self.richtung = set(), None
        self.gruende = []

    def u(self):
        wert = float(pm_rng.uniform(pf.SEED, pf.STROM_AGENT, self.lauf, self.zaehler))
        self.zaehler += 1
        return wert

    def _ohne(self, paletten, wir):
        """Je Fahrzug die Schritte auf der Karte ohne ihn (None = dann unlösbar)."""
        erg = []
        for a in range(4):
            p, r = unser_zug(self.L, paletten, wir, None, a)
            d = schritte_allein(self.L, p, r)
            erg.append(None if d is None else 1 + d if p != self.L.ziele else 1)
        return erg

    def zug(self, paletten, wir, er):
        L = self.L
        lage = (paletten, wir, er)
        war = lage in self.gesehen_lagen
        self.gesehen_lagen.add(lage)
        if war and self.mit_zufall and self.u() < 1.0:
            ohne = self._ohne(paletten, wir)
            gut = [a for a in range(4) if ohne[a] is not None]
            allein = schritte_allein(L, paletten, wir)
            if allein is not None:
                gut.append(WARTEN)
            self.gruende.append("zufall")
            return gut[int(self.u() * len(gut))] if gut else int(self.u() * 5)
        if self.gerade and self.richtung is not None:
            richtung = self.richtung

            def schritt_g(z, a):
                p, r = unser_zug(L, z[0], z[1], z[2], a)
                if p == L.ziele:
                    return z, True
                erg = fahrt(L, p, r, z[2], richtung, True) or (p, z[2])
                return (erg[0], r, erg[1]), False

            n, a = bester_erster_zug((paletten, wir, er), schritt_g, 5)
            if n is not None:
                self.gruende.append("gerade")
                return a

        def schritt_s(z, a):
            p, r = unser_zug(L, z[0], z[1], er, a)
            return (p, r), p == L.ziele

        n, a = bester_erster_zug((paletten, wir), schritt_s, 5)
        if n is not None:
            self.gruende.append("steht")
            return a
        ohne = self._ohne(paletten, wir)
        werte = [w for w in ohne if w is not None]
        if werte:
            self.gruende.append("ohne")
            return ohne.index(min(werte))
        self.gruende.append("verloren")
        return int(self.u() * 5)

    def beobachtet(self, er_vorher, er_nachher):
        if er_vorher != er_nachher:
            self.richtung = SCHRITT.index((er_nachher[0] - er_vorher[0], er_nachher[1] - er_vorher[1]))


def spiele_einfach(L, verhalten, paletten, wir, er, m, gerade, mit_zufall, lauf, horizont):
    """(Schritte oder horizont + 1, Zugfolge, Gründe)."""
    agent = Einfach(L, gerade, mit_zufall, lauf)
    zuege = []
    for t in range(horizont):
        a = agent.zug(paletten, wir, er)
        zuege.append(a)
        paletten, wir = unser_zug(L, paletten, wir, er, a)
        if paletten == L.ziele:
            return t + 1, zuege, agent.gruende
        paletten, neu, m = er_zug(L, verhalten, paletten, wir, er, m)
        agent.beobachtet(er, neu)
        er = neu
    return horizont + 1, zuege, agent.gruende


def aufgabe_lesen(w, aufgabe):
    """(Paletten, unser Feld, sein Feld, m) als Punkte aus der Aufgabe (j, c, r, s, m) des Kerns."""
    j, c, r, s, m = aufgabe
    return frozenset(punkt(w, w.frei[i]) for i in w.komb[c]), punkt(w, w.frei[r]), punkt(w, w.frei[s]), m
