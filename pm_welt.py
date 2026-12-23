"""Palettenlager: ein Lagerroboter schiebt Paletten auf Stellplätze (gemeinsames Vehikel der Linie „Planen mit Modell“).

Raster h x w (nur Innenfläche, der Rand ist Wand), darin Regale (gesperrte Felder), k Paletten und k Stellplätze. Vier Aktionen (0 oben, 1 unten,
2 links, 3 rechts). Liegt in Zielrichtung eine Palette und ist das Feld dahinter frei, wird sie geschoben; sonst bleibt alles stehen (der Schritt
zählt trotzdem). Ziehen kann der Roboter nicht, deshalb gibt es Sackgassen: Zustände, aus denen kein Weg mehr zum Ziel führt.

Zustand: (Roboterfeld, sortierte Palettenfelder), Feld = Zeile * w + Spalte. Alle Zustände eines Lagers werden durchnummeriert; der Abstand zum
Ziel (in Schritten) folgt exakt aus einer Rückwärts-Breitensuche über die Nachfolgertabelle. Gelöst heißt: jede Palette steht auf einem Stellplatz.
Kein exp, log oder eine andere libm-Funktion; aller Zufall kommt aus pm_rng (SplitMix64)."""

from dataclasses import dataclass
from itertools import combinations, permutations

import numpy as np

import pm_rng

RICHTUNGEN = ((-1, 0), (1, 0), (0, -1), (0, 1))
N_AKTIONEN = 4

STROM_REGAL = 101
STROM_ZIEL = 102
STROM_START = 103


@dataclass(frozen=True)
class Lager:
    h: int
    w: int
    regale: tuple  # gesperrte Felder
    ziele: tuple   # Stellplätze (sortiert)

    @property
    def frei(self) -> tuple:
        return tuple(f for f in range(self.h * self.w) if f not in self.regale)


def nachbar(lager: Lager, feld: int, a: int) -> int:
    """Nachbarfeld in Richtung a oder -1 (Rand oder Regal)."""
    z, s = divmod(feld, lager.w)
    dz, ds = RICHTUNGEN[a]
    z, s = z + dz, s + ds
    if not (0 <= z < lager.h and 0 <= s < lager.w):
        return -1
    f = z * lager.w + s
    return -1 if f in lager.regale else f


def schritt(lager: Lager, zustand: tuple, a: int) -> tuple:
    """Ein deterministischer Schritt; zustand = (roboter, paletten)."""
    roboter, paletten = zustand
    f = nachbar(lager, roboter, a)
    if f < 0:
        return zustand
    if f not in paletten:
        return (f, paletten)
    g = nachbar(lager, f, a)
    if g < 0 or g in paletten:
        return zustand
    return (f, tuple(sorted([p for p in paletten if p != f] + [g])))


@dataclass
class Tabelle:
    """Alle Zustände eines Lagers mit Nachfolgern und exaktem Abstand zum Ziel."""
    lager: Lager
    zustaende: list        # Index -> (roboter, paletten)
    index: dict            # (roboter, paletten) -> Index
    nach: np.ndarray       # [Zustand, Aktion] -> Index
    geloest: np.ndarray    # bool
    abstand: np.ndarray    # Schritte bis zur Lösung, -1 = nicht mehr lösbar (Sackgasse)

    def optimale_aktionen(self) -> np.ndarray:
        """bool [Zustand, Aktion]: die Aktion verkürzt den Abstand um 1 (nur für lösbare, nicht gelöste Zustände sinnvoll)."""
        d = self.abstand[self.nach]
        return (d >= 0) & (d == self.abstand[:, None] - 1)


def aufbauen(lager: Lager, k: int) -> Tabelle:
    frei = lager.frei
    zustaende = [(r, p) for p in combinations(frei, k) for r in frei if r not in p]
    index = {z: i for i, z in enumerate(zustaende)}
    nach = np.array([[index[schritt(lager, z, a)] for a in range(N_AKTIONEN)] for z in zustaende], dtype=np.int64)
    geloest = np.array([z[1] == lager.ziele for z in zustaende])
    abstand = np.where(geloest, 0, -1).astype(np.int64)
    d = 0
    while True:
        rand = abstand == d
        neu = (abstand < 0) & rand[nach].any(axis=1)
        if not neu.any():
            break
        d += 1
        abstand[neu] = d
    return Tabelle(lager, zustaende, index, nach, geloest, abstand)


def erreichbar(tab: Tabelle, start: int) -> np.ndarray:
    """bool je Zustand: vom Start aus erreichbar."""
    gesehen = np.zeros(len(tab.zustaende), dtype=bool)
    gesehen[start] = True
    rand = np.array([start])
    while rand.size:
        folge = np.unique(tab.nach[rand])
        rand = folge[~gesehen[folge]]
        gesehen[rand] = True
    return gesehen


def erzeuge(seed: int, nummer: int, h: int, w: int, k: int, n_regale: int, dmin: int = 8, versuche: int = 200):
    """Lager Nummer `nummer` mit Startzustand. Der Start wird gleichverteilt unter den lösbaren Zuständen mit Abstand >= max(dmin, größter
    Abstand // 2) gezogen; gibt es keinen, wird das Lager neu gezogen (Versuch zählt in den Zufallsstrom ein).
    Rückgabe: (Tabelle, Startindex, Zahl der verworfenen Lager)."""
    felder = np.arange(h * w)
    for v in range(versuche):
        lauf = (nummer * 251 + v) % 65536
        regale = tuple(int(x) for x in pm_rng.rang_auswahl(seed, STROM_REGAL, lauf, felder, n_regale))
        frei = np.array([f for f in felder if f not in regale])
        ziele = tuple(int(x) for x in pm_rng.rang_auswahl(seed, STROM_ZIEL, lauf, frei, k))
        tab = aufbauen(Lager(h, w, regale, ziele), k)
        schwelle = max(dmin, int(tab.abstand.max()) // 2)
        kandidaten = np.flatnonzero(tab.abstand >= schwelle)
        if kandidaten.size:
            start = int(kandidaten[pm_rng.ganzzahl(seed, STROM_START, lauf, 0, len(kandidaten))])
            return tab, start, v
    raise ValueError("kein lösbares Lager gefunden")


def handbewertung(tab: Tabelle) -> np.ndarray:
    """Handgemachte Bewertung je Zustand (kleiner ist besser): 10 x kleinste Summe der Manhattan-Abstände Palette -> Stellplatz (beste
    Zuordnung) + Abstand des Roboters zur nächsten noch nicht abgestellten Palette. Kennt weder Regale noch Sackgassen. Gelöst = -1."""
    w, ziele = tab.lager.w, tab.lager.ziele

    def man(a, b):
        return abs(a // w - b // w) + abs(a % w - b % w)

    werte = np.empty(len(tab.zustaende), dtype=np.int64)
    for i, (r, paletten) in enumerate(tab.zustaende):
        if paletten == ziele:
            werte[i] = -1
            continue
        kasten = min(sum(man(p, z) for p, z in zip(paletten, perm)) for perm in permutations(ziele))
        offen = [man(r, p) for p in paletten if p not in ziele]
        werte[i] = 10 * kasten + min(offen)
    return werte


def zeichne(lager: Lager, zustand: tuple) -> str:
    """Textbild: # Regal, . Stellplatz, P Palette, * Palette auf Stellplatz, R Roboter, + Roboter auf Stellplatz."""
    r, paletten = zustand
    zeilen = []
    for z in range(lager.h):
        zeile = ""
        for s in range(lager.w):
            f = z * lager.w + s
            if f in lager.regale:
                zeile += "#"
            elif f in paletten:
                zeile += "*" if f in lager.ziele else "P"
            elif f == r:
                zeile += "+" if f in lager.ziele else "R"
            else:
                zeile += "." if f in lager.ziele else " "
        zeilen.append(zeile.replace(" ", "-"))
    return "\n".join(zeilen)
