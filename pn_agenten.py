"""V4b: Agenten. Alle sehen (Paletten, unser Stapler, fremder Stapler); Regel, Richtung, Auftrag, Takt sind verborgen (außer beim Orakel)."""

import numpy as np

from pn_fremd import Welt, Zufall, familie, episoden, AKTIONEN, UNENDLICH, STROM_EPISODE, STROM_AGENT  # noqa: F401

KAPPE = 100.0   # Kosten einer Sackgasse bei den Planern mit Erwartungswert


class LagerKontext:
    """Tabellen eines Lagers: wahre Modelle aller Mitglieder, stehendes Hindernis, angenommene Geradeaus-Regeln."""

    def __init__(self, welt, fam, gerade=()):
        self.w = welt
        self.mitglieder = familie(fam)
        self.modelle = [welt.modell(m) for m in self.mitglieder]
        self.steht = welt.modell(("steht",))
        self.gerade = {g: welt.modell(("G",) + g) for g in gerade}

    def obs(self, x):
        F = self.w.F
        return divmod(divmod(x, F)[0], F) + (x % F,)


def kosten(modell, X):
    """Je Aktion: Zahl der Schritte bis gelöst laut Modell (1 = sofort), inf = laut Modell unlösbar."""
    nach, fertig, d, _ = modell
    f, n = fertig[X], nach[X]
    k = [1.0 if f[a] else (float(d[n[a]]) + 1.0 if d[n[a]] > 0 else np.inf) for a in range(AKTIONEN)]
    return k


def waehle(k, zf, gleich_zufall):
    m = min(k)
    beste = [a for a in range(len(k)) if k[a] == m]
    if len(beste) == 1 or not gleich_zufall:
        return beste[0]
    return beste[zf.ganz(len(beste))]


class Orakel:
    def __init__(self, kontext, j, zf):
        self.modell = kontext.modelle[j]
        self.X = None

    def zug(self, x, m_wahr):
        return waehle(kosten(self.modell, x * self.modell[3] + m_wahr), None, False)

    def gesehen(self, x, a, y):
        pass


class Ersatz:
    """Gemeinsame Rückfälle der Klassiker: erst stehendes Hindernis, dann Plan ohne fremden Stapler, dann Zufallszug.

    Regeln der Linie (2026-12-23, nach dem Gegenlesen): Bei gleich kurzen Zügen gilt der erste der Reihenfolge oben, unten, links, rechts, warten.
    Der Zufallszug gegen Schleifen wird nur unter Zügen gelost, nach denen die Karte ohne den fremden Stapler lösbar bleibt."""

    def __init__(self, kontext, zf, eps=0.0, gleich=False):
        self.k, self.zf, self.eps, self.gleich = kontext, zf, eps, gleich
        self.besucht = set()

    def schleife(self, x):
        """Mit Wahrscheinlichkeit eps ein Zufallszug, wenn derselbe beobachtete Zustand schon vorkam."""
        war = x in self.besucht
        self.besucht.add(x)
        return war and self.eps > 0 and self.zf.u() < self.eps

    def stehend(self, x):
        k = kosten(self.k.steht, x)
        if min(k) < np.inf:
            return waehle(k, self.zf, self.gleich)
        k = self.ohne_ihn(x)
        if min(k) < np.inf:
            return waehle(k, self.zf, self.gleich)
        return self.zf.ganz(AKTIONEN)

    def zufall(self, x):
        """Zufallszug unter den Zügen, nach denen die Karte ohne den fremden Stapler lösbar bleibt (gibt es keinen, unter allen)."""
        k = self.ohne_ihn(x)
        c, r, _ = self.k.obs(x)
        warten = self.k.w.d_frei[c, r] > 0 or c == self.k.w.ziel_c
        gut = [a for a in range(4) if k[a] < np.inf] + ([4] if warten else [])
        return gut[self.zf.ganz(len(gut))] if gut else self.zf.ganz(AKTIONEN)

    def ohne_ihn(self, x):
        """Je Fahrzug (ohne Warten): Züge bis gelöst auf der Karte ohne den fremden Stapler, inf = dann unlösbar."""
        w = self.k.w
        c, r, s = self.k.obs(x)
        k = []
        for a in range(4):
            t = int(w.nbr[r, a])
            c2, r2 = c, r
            if t >= 0:
                if w.hat[c, t]:
                    if w.schub[c, t, a] >= 0:
                        c2, r2 = int(w.schub[c, t, a]), t
                else:
                    r2 = t
            d = int(w.d_frei[c2, r2])
            k.append(1.0 if c2 == w.ziel_c else (d + 1.0 if d > 0 else np.inf))
        return k


class Stehend(Ersatz):
    def zug(self, x, m_wahr):
        if self.schleife(x):
            return self.zufall(x)
        return self.stehend(x)

    def gesehen(self, x, a, y):
        pass


class Geradeaus(Ersatz):
    """Nimmt an: Der fremde Stapler fährt in der zuletzt beobachteten Richtung weiter (Takt 1)."""

    def __init__(self, kontext, zf, regel, eps=0.0, gleich=False):
        super().__init__(kontext, zf, eps, gleich)
        self.modell = kontext.gerade[regel]
        self.richtung = None

    def zug(self, x, m_wahr):
        if self.schleife(x):
            return self.zufall(x)
        if self.richtung is not None:
            k = kosten(self.modell, x * self.modell[3] + self.richtung)
            if min(k) < np.inf:
                return waehle(k, self.zf, self.gleich)
        return self.stehend(x)

    def gesehen(self, x, a, y):
        alt, neu = x % self.k.w.F, y % self.k.w.F
        if alt != neu:
            self.richtung = int(np.flatnonzero(self.k.w.nbr[alt] == neu)[0])


class Bayes(Ersatz):
    """Kennt die Familie, nicht das Mitglied: exakter Filter über (Mitglied, verborgener Zustand), Wahl nach erwarteten Kosten (QMDP).

    Vorab ist jedes Mitglied gleich wahrscheinlich und darin jeder verborgene Zustand. Gewichte laufen mit; fallen zwei Zustände zusammen,
    addieren sie sich. (Die Fassung der Vormessung V4b zählte jeden Zustand gleich, Takt-2-Mitglieder also doppelt.)"""

    def __init__(self, kontext, zf, eps=0.0, gleich=False):
        super().__init__(kontext, zf, eps, gleich)
        n = len(kontext.modelle)
        self.hyp = [(j, np.arange(mod[3]), np.full(mod[3], 1.0 / (n * mod[3]))) for j, mod in enumerate(kontext.modelle)]
        self.leer = False

    def anzahl(self):
        return sum(len(ms) for _, ms, _ in self.hyp)

    def zug(self, x, m_wahr):
        if self.schleife(x):
            return self.zufall(x)
        summe = np.zeros(AKTIONEN)
        n = 0.0
        for j, ms, gew in self.hyp:
            nach, fertig, d, M = self.k.modelle[j]
            X = x * M + ms
            dd = d[nach[X]].astype(np.float64)
            k = np.where(fertig[X], 1.0, np.where(dd > 0, dd + 1.0, KAPPE))
            summe += (np.minimum(k, KAPPE) * gew[:, None]).sum(0)
            n += gew.sum()
        if n == 0 or summe.min() >= KAPPE * n * (1 - 1e-12):
            return self.stehend(x)
        k = list(np.round(summe / n, 6))
        return waehle(k, self.zf, self.gleich)

    def gesehen(self, x, a, y):
        neu = []
        for j, ms, gew in self.hyp:
            nach, _, _, M = self.k.modelle[j]
            Y = nach[x * M + ms, a]
            passt = (Y // M) == y
            if passt.any():
                summe = np.bincount(Y[passt] % M, weights=gew[passt], minlength=M)
                bleibt = np.flatnonzero(summe > 0)
                neu.append((j, bleibt, summe[bleibt]))
        gesamt = sum(g.sum() for _, _, g in neu)
        self.hyp = [(j, ms, g / gesamt) for j, ms, g in neu]


def spiele(kontext, ep, agent, horizont=100):
    """Eine Episode; Rückgabe: Schritte bis gelöst oder horizont + 1."""
    j, c, r, s, m = ep
    F = kontext.w.F
    nach, fertig, _, M = kontext.modelle[j]
    x = (c * F + r) * F + s
    for t in range(horizont):
        a = agent.zug(x, m)
        X = x * M + m
        if fertig[X, a]:
            return t + 1
        Y = int(nach[X, a])
        y, m = divmod(Y, M)
        agent.gesehen(x, a, y)
        x = y
    return horizont + 1
