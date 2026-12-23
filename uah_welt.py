"""Lager, Aufgaben und die drei Planer. Die Welt und die Planer selbst stehen im kopierten Kern (`pm_*`, `pn_*`); hier nur, was die Demo daraus
zusammensetzt: ein Kontext, der nur die gebrauchten Modelle baut, die Aufgaben je Lager und Familie und die Namen der Verhaltensweisen."""

import uah_suche  # noqa: F401  (ersetzt die Rückwärtssuche im Kern durch die schnellere, gleiches Ergebnis)

import pn_agenten as pa
import pn_fremd as pf

import uah_constants as C


def familie(fam: str) -> list:
    return pf.familie(fam)


def welt(nummer: int) -> pf.Welt:
    """Lager Nummer `nummer` (5x5 Felder, 3 Regale, 2 Paletten, 2 Stellplätze)."""
    return pf.Welt(nummer)


class Kontext:
    """Wie `pn_agenten.LagerKontext`, baut aber nur die Modelle der gebrauchten Verhaltensweisen (je Modell rund eine halbe Sekunde)."""

    obs = pa.LagerKontext.obs

    def __init__(self, w: pf.Welt, fam: str, nummern=None):
        self.w, self.fam = w, fam
        self.mitglieder = familie(fam)
        self.modelle = {j: w.modell(self.mitglieder[j]) for j in (range(len(self.mitglieder)) if nummern is None else nummern)}
        self.steht = w.modell(("steht",))
        self.gerade = {C.GERADE_REGEL: w.modell(("G",) + C.GERADE_REGEL)}


def aufgaben(w: pf.Welt, fam: str) -> list:
    """Die 36 Aufgaben eines Lagers: (Mitglied j, Paletten c, unser Feld r, sein Feld s, verborgener Zustand m), je Verhalten 3, in fester
    Reihenfolge. Zufalls-Strom und Lauf wie in der Messung."""
    return pf.episoden(w, familie(fam), C.JE, pf.Zufall(pf.STROM_EPISODE, w.nummer))


def zufall_agent(nummer: int, e: int) -> pf.Zufall:
    """Zufall des Planers für Aufgabe e im Lager `nummer` (für jeden Planer frisch, derselbe Lauf)."""
    return pf.Zufall(pf.STROM_AGENT, (nummer * 64 + e) % 65536)


def planer(kontext: Kontext, art: str, j: int, zf: pf.Zufall):
    """Neuer Planer der Art `bekannt`, `steht`, `gerade`, `steht0` oder `gerade0` (0 = ohne Zufallszug)."""
    if art == "bekannt":
        return pa.Orakel(kontext, j, zf)
    anteil = 0.0 if art.endswith("0") else C.ANTEIL_ZUFALL
    if art.startswith("steht"):
        return pa.Stehend(kontext, zf, anteil)
    if art.startswith("gerade"):
        return pa.Geradeaus(kontext, zf, C.GERADE_REGEL, anteil)
    raise ValueError(f"unbekannter Planer: {art}")


# ------------------------------------------------------------ Zustände lesen

def zerlegen(w: pf.Welt, x: int) -> tuple:
    """Zustandsindex x -> (Paletten als Feldnummern im Raster, unser Feld, sein Feld)."""
    c, r, s = divmod(divmod(x, w.F)[0], w.F) + (x % w.F,)
    return tuple(w.frei[i] for i in w.komb[c]), w.frei[r], w.frei[s]


def zusammensetzen(w: pf.Welt, c: int, r: int, s: int) -> int:
    return (c * w.F + r) * w.F + s


# ------------------------------------------------------------ Namen

_DREHUNG = {"rechts": "dreht rechts", "links": "dreht links", "kehrt": "kehrt um"}


def verhalten_name(fam: str, j: int) -> str:
    """Lesbarer Name, z. B. „P1: Patrouille, dreht rechts, jeden Schritt, schiebt nicht“."""
    mit = familie(fam)[j]
    takt = "jeden Schritt" if mit[2] == 1 else "jeden zweiten Schritt"
    schiebt = "schiebt Paletten" if mit[3] else "schiebt nicht"
    if fam == "P":
        art = f"Patrouille, {_DREHUNG[mit[1]]}"
    else:
        art = f"Aufträge zwischen Station {mit[1][0] + 1} und {mit[1][1] + 1}"
    return f"{fam}{j + 1}: {art}, {takt}, {schiebt}"


def schiebt(fam: str, j: int) -> bool:
    return bool(familie(fam)[j][3])
