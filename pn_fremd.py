"""V4b: Palettenlager mit fremdem Stapler. Gemeinsamer Zustand, zwei Verhaltensfamilien, exakte Abstände je Familienmitglied.

Ablauf je Schritt: Erst zieht unser Stapler (schiebt nicht in Regal, Rand, Palette oder den fremden Stapler), dann wird auf "gelöst" geprüft,
dann zieht der fremde Stapler nach seiner Regel. Beobachtet werden alle Positionen; verborgen sind Regel, Richtung bzw. Auftrag und Takt.

Familie P (Patrouille): fährt geradeaus; ist der Weg versperrt, dreht er nach fester Regel (rechts, links, Kehrtwende) und fährt im selben
Schritt los, wenn dort frei ist. Takt 1 oder 2, Paletten schieben ja/nein (12 Mitglieder).
Familie A (Aufträge): pendelt zwischen zwei von drei Stationen auf kürzestem Weg. Schiebend: Weg ohne Rücksicht auf Paletten, schiebt, sonst
wartet er. Nicht schiebend: Weg um die Paletten herum; ist die Station unerreichbar, wechselt er den Auftrag. Takt 1 oder 2 (12 Mitglieder).
Zufall nur aus pm_rng (SplitMix64)."""

import os
import sys
from itertools import combinations

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pm_rng  # noqa: E402
import pm_welt as pw  # noqa: E402

SEED = 20261222
UNENDLICH = 10_000
DREH = {"rechts": np.array([3, 2, 0, 1]), "links": np.array([2, 3, 1, 0]), "kehrt": np.array([1, 0, 3, 2])}
STROM_STATIONEN = 301
STROM_EPISODE = 302
STROM_AGENT = 303
AKTIONEN = 5        # unser Stapler: oben, unten, links, rechts, warten (4). Der fremde Stapler hat eigene Regeln.
WARTEN = 4


class Zufall:
    """Fortlaufender Zähler je (Strom, Lauf)."""

    def __init__(self, strom, lauf=0, seed=SEED):
        self.seed, self.strom, self.lauf, self.z = seed, strom, lauf, 0

    def u(self, n=None):
        k = 1 if n is None else n
        a = np.arange(self.z, self.z + k, dtype=np.uint64)
        self.z += k
        x = pm_rng.uniform(self.seed, self.strom, self.lauf, a)
        return float(x[0]) if n is None else x

    def ganz(self, hoch):
        return int(self.u() * hoch)


class Welt:
    """Lager mit k Paletten: Zustand (c, r, s) = Palettenkombination, unser Stapler, fremder Stapler (Indizes der freien Felder)."""

    def __init__(self, nummer, h=5, w=5, k=2, n_regale=3):
        self.nummer, self.h, self.w, self.k = nummer, h, w, k
        lauf = (nummer * 251) % 65536
        felder = np.arange(h * w)
        v = 0
        while True:
            # gleiche Ziehung wie pw.erzeuge (Regale, Stellplätze); ein Lager zählt, wenn es ohne fremden Stapler Starts mit Abstand >= 8 hat
            l2 = (nummer * 251 + v) % 65536
            regale = tuple(int(x) for x in pm_rng.rang_auswahl(SEED, pw.STROM_REGAL, l2, felder, n_regale))
            frei = np.array([f for f in felder if f not in regale])
            ziele = tuple(int(x) for x in pm_rng.rang_auswahl(SEED, pw.STROM_ZIEL, l2, frei, k))
            self.lager = pw.Lager(h, w, regale, ziele)
            self._geometrie()
            self.d_frei = self._abstand_ohne_fremden()
            if (self.d_frei >= 8).sum() > 0 and self.d_frei.max() >= 8:
                break
            v += 1
        self.lauf = lauf
        rand = [i for i, f in enumerate(self.frei) if (f % w in (0, w - 1) or f // w in (0, h - 1)) and f not in ziele]
        self.stationen = [int(x) for x in pm_rng.rang_auswahl(SEED, STROM_STATIONEN, lauf, np.array(rand), 3)]
        self._wege = {}

    def _geometrie(self):
        lager = self.lager
        self.frei = [int(f) for f in lager.frei]
        F = self.F = len(self.frei)
        zu = {f: i for i, f in enumerate(self.frei)}
        self.nbr = np.array([[zu.get(pw.nachbar(lager, f, a), -1) for a in range(4)] for f in self.frei], dtype=np.int64)
        self.komb = list(combinations(range(F), self.k))
        idx = {c: i for i, c in enumerate(self.komb)}
        C = self.C = len(self.komb)
        self.hat = np.zeros((C, F), dtype=bool)
        for i, c in enumerate(self.komb):
            self.hat[i, list(c)] = True
        self.schub = np.full((C, F, 4), -1, dtype=np.int64)
        for i, c in enumerate(self.komb):
            for t in c:
                for a in range(4):
                    u = int(self.nbr[t, a])
                    if u >= 0 and u not in c:
                        self.schub[i, t, a] = idx[tuple(sorted([q for q in c if q != t] + [u]))]
        self.ziel_c = idx[tuple(sorted(zu[z] for z in lager.ziele))]
        # Raster aller (c, r, s)
        c, r, s = np.meshgrid(np.arange(C), np.arange(F), np.arange(F), indexing="ij")
        self.gc, self.gr, self.gs = c.ravel(), r.ravel(), s.ravel()
        self.gueltig = (self.gr != self.gs) & ~self.hat[self.gc, self.gr] & ~self.hat[self.gc, self.gs]
        # unser Zug auf dem Raster: Zwischenzustand (c', r', s) und "gelöst"
        n = len(self.gc)
        self.mitte = np.empty((n, AKTIONEN), dtype=np.int32)
        self.fertig = np.zeros((n, AKTIONEN), dtype=bool)
        self.mitte[:, WARTEN] = (self.gc * F + self.gr) * F + self.gs          # warten: nichts ändert sich
        self.fertig[:, WARTEN] = self.gueltig & (self.gc == self.ziel_c)
        for a in range(4):
            t = self.nbr[self.gr, a]
            geht = (t >= 0) & (t != self.gs)
            t_ = np.where(geht, t, 0)
            schiebt = geht & self.hat[self.gc, t_]
            u = self.nbr[t_, a]
            ok = schiebt & (self.schub[self.gc, t_, a] >= 0) & (u != self.gs)
            geht = geht & (~schiebt | ok)
            r2 = np.where(geht, t_, self.gr)
            c2 = np.where(ok, self.schub[self.gc, t_, a], self.gc)
            self.mitte[:, a] = (c2 * F + r2) * F + self.gs
            self.fertig[:, a] = self.gueltig & (c2 == self.ziel_c)

    def _abstand_ohne_fremden(self):
        """Abstand [C, F] ohne fremden Stapler (-1 unlösbar bzw. ungültig)."""
        C, F = self.C, self.F
        c, r = np.meshgrid(np.arange(C), np.arange(F), indexing="ij")
        c, r = c.ravel(), r.ravel()
        gueltig = ~self.hat[c, r]
        nach = np.empty((len(c), 4), dtype=np.int32)
        fertig = np.zeros((len(c), 4), dtype=bool)
        for a in range(4):
            t = self.nbr[r, a]
            geht = t >= 0
            t_ = np.where(geht, t, 0)
            schiebt = geht & self.hat[c, t_]
            ok = schiebt & (self.schub[c, t_, a] >= 0)
            geht = geht & (~schiebt | ok)
            r2 = np.where(geht, t_, r)
            c2 = np.where(ok, self.schub[c, t_, a], c)
            nach[:, a] = c2 * F + r2
            fertig[:, a] = c2 == self.ziel_c
        return suche_rueckwaerts(nach, fertig, gueltig).reshape(C, F)

    # ------------------------------------------------------------ Verhalten

    def wege(self, station):
        """[C, F] Weglänge zur Station um die Paletten herum (UNENDLICH wenn unerreichbar); Zeile C = ohne Paletten."""
        if station not in self._wege:
            C, F = self.C, self.F
            sperre = np.vstack([self.hat, np.zeros((1, F), dtype=bool)])
            d = np.full((C + 1, F), UNENDLICH, dtype=np.int64)
            d[:, station] = np.where(sperre[:, station], UNENDLICH, 0)
            for stufe in range(1, F + 1):
                for a in range(4):
                    t = self.nbr[:, a]
                    nah = (t >= 0) & (d[:, np.maximum(t, 0)] == stufe - 1)
                    d[nah & (d == UNENDLICH) & ~sperre] = stufe
            self._wege[station] = d
        return self._wege[station]

    def _fahre(self, c, r, s, a, schieben):
        """Versuch, in Richtung a zu fahren: (möglich, s', c')."""
        t = self.nbr[s, a]
        geht = (t >= 0) & (t != r)
        t_ = np.where(geht, t, 0)
        palette = geht & self.hat[c, t_]
        u = self.nbr[t_, a]
        if schieben:
            ok = palette & (self.schub[c, t_, a] >= 0) & (u != r)
        else:
            ok = np.zeros_like(palette)
        geht = geht & (~palette | ok)
        return geht, np.where(geht, t_, s), np.where(ok, self.schub[c, t_, a], c)

    def fremd(self, mitglied):
        """Übergang des fremden Staplers: fx[(c, r, s) * M + m] = Folgeindex (gleiche Kodierung). mitglied = (Familie, ...)."""
        fam = mitglied[0]
        F = self.F
        if fam == "steht":
            n = len(self.gc)
            return np.arange(n, dtype=np.int32), 1
        takt = mitglied[2]
        basis = 4 if fam in ("P", "G") else 2
        M = basis * takt
        aus = np.empty((len(self.gc), M), dtype=np.int32)
        c, r, s = self.gc, self.gr, self.gs
        for m in range(M):
            richtung, phase = m % basis, m // basis
            if takt == 2 and phase == 1:
                aus[:, m] = ((c * F + r) * F + s) * M + richtung
                continue
            phase2 = 1 if takt == 2 else 0
            if fam == "P":
                regel, schieben = mitglied[1], mitglied[3]
                d = np.full(len(c), richtung)
                ok, s2, c2 = self._fahre(c, r, s, d, schieben)
                d2 = DREH[regel][d]
                ok2, s3, c3 = self._fahre(c, r, s, d2, schieben)
                s2, c2 = np.where(ok, s2, s3), np.where(ok, c2, c3)
                d = np.where(ok, d, d2)
                m2 = d + basis * phase2
            elif fam == "G":      # angenommene Regel "geradeaus": bei Hindernis stehen bleiben oder kehrtmachen
                verhalten, schieben = mitglied[1], mitglied[3]
                d = np.full(len(c), richtung)
                ok, s2, c2 = self._fahre(c, r, s, d, schieben)
                if verhalten == "kehrt":
                    d = np.where(ok, d, DREH["kehrt"][d])
                m2 = d + basis * phase2
            else:                 # Familie A
                paar, schieben = mitglied[1], mitglied[3]
                st = [self.stationen[paar[0]], self.stationen[paar[1]]]
                ziel = np.full(len(c), richtung)
                ziel = np.where(s == st[richtung], 1 - richtung, ziel)
                zielfeld = np.where(ziel == 0, st[0], st[1])
                w0, w1 = self.wege(st[0]), self.wege(st[1])
                zeile = np.full(len(c), self.C) if schieben else c
                d_hier = np.where(ziel == 0, w0[zeile, s], w1[zeile, s])
                wahl = np.full(len(c), -1)
                for a in range(3, -1, -1):          # Vorrang oben, unten, links, rechts
                    t = self.nbr[s, a]
                    t_ = np.maximum(t, 0)
                    d_t = np.where(ziel == 0, w0[zeile, t_], w1[zeile, t_])
                    wahl = np.where((t >= 0) & (d_hier < UNENDLICH) & (d_t == d_hier - 1), a, wahl)
                unerreichbar = wahl < 0
                ok, s2, c2 = self._fahre(c, r, s, np.maximum(wahl, 0), schieben)
                s2, c2 = np.where(unerreichbar, s, s2), np.where(unerreichbar, c, c2)
                ziel = np.where(unerreichbar & (s != zielfeld), 1 - ziel, ziel)
                m2 = ziel + basis * phase2
            aus[:, m] = ((c2 * F + r) * F + s2) * M + m2
        return aus.ravel(), M

    def modell(self, mitglied):
        """(nach [N, 5], fertig [N, 5], abstand [N], M) für das gegebene Verhalten; N = C*F*F*M."""
        fx, M = self.fremd(mitglied)
        n = len(self.gc)
        nach = np.empty((n * M, AKTIONEN), dtype=np.int32)
        for m in range(M):
            for a in range(AKTIONEN):
                nach[m::M, a] = fx[self.mitte[:, a].astype(np.int64) * M + m]
        fertig = np.repeat(self.fertig, M, axis=0)
        gueltig = np.repeat(self.gueltig, M)
        return nach, fertig, suche_rueckwaerts(nach, fertig, gueltig), M


def suche_rueckwaerts(nach, fertig, gueltig):
    """Abstand (Schritte bis gelöst) bei deterministischem Übergang, -1 = unlösbar oder ungültig."""
    d = np.full(len(nach), -1, dtype=np.int16)
    treffer = gueltig & fertig.any(axis=1)
    d[treffer] = 1
    offen = np.flatnonzero(gueltig & ~treffer)
    stufe = 1
    while offen.size:
        stufe += 1
        nn = nach[offen]
        neu = (d[nn] == stufe - 1).any(axis=1)
        if not neu.any():
            break
        d[offen[neu]] = stufe
        offen = offen[~neu]
    return d


def familie(name):
    if name == "P":
        return [("P", regel, takt, sch) for regel in ("rechts", "links", "kehrt") for takt in (1, 2) for sch in (False, True)]
    return [("A", paar, takt, sch) for paar in ((0, 1), (0, 2), (1, 2)) for takt in (1, 2) for sch in (False, True)]


def episoden(welt, mitglieder, je_mitglied, zf):
    """Startzustände: (Mitgliedsnummer, c, r, s, m). Unser Start: ohne fremden Stapler lösbar mit Abstand >= 8."""
    kand = np.flatnonzero(welt.d_frei.ravel() >= 8)
    out = []
    for j, mit in enumerate(mitglieder):
        for _ in range(je_mitglied):
            x = int(kand[zf.ganz(len(kand))])
            c, r = divmod(x, welt.F)
            freie = [f for f in range(welt.F) if f != r and not welt.hat[c, f]]
            s = freie[zf.ganz(len(freie))]
            basis = 4 if mit[0] == "P" else 2
            m = zf.ganz(basis) + basis * zf.ganz(mit[2])
            out.append((j, c, r, s, m))
    return out
