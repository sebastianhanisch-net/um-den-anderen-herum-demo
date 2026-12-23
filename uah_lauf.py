"""Eine Aufgabe mit einem Planer spielen, wie `pn_agenten.spiele`, und dabei aufzeichnen, was der Planer angenommen und erwartet hat.

Die Aufzeichnung ruft den Planer nicht anders auf: Die Annahme eines Zugs wird vor dem Aufruf aus demselben Zustand abgelesen (ohne Zufall zu
verbrauchen)."""

from dataclasses import dataclass

import numpy as np
import pn_agenten as pa

import uah_constants as C
import uah_welt as W

# Annahme, unter der ein Zug geplant wurde
BEKANNT, STEHT, GERADE, OHNE, ZUFALL, VERLOREN = "bekannt", "steht", "gerade", "ohne", "zufall", "verloren"
ANNAHME_TEXT = {
    BEKANNT: "nach seiner Regel geplant",
    STEHT: "geplant, als ob er stehen bleibt",
    GERADE: "geplant, als ob er geradeaus fährt",
    OHNE: "er versperrt das Ziel: ohne ihn geplant",
    ZUFALL: "Lage wiederholt: Zufallszug",
    VERLOREN: "kein Weg mehr",
}


@dataclass(frozen=True)
class Zug:
    """Ein Schritt: erst wir, dann er. `er_danach` = None, wenn die Aufgabe mit unserem Zug gelöst ist (dann fährt er nicht mehr)."""

    nummer: int
    aktion: int
    annahme: str
    paletten: tuple            # nach unserem Zug (vor seinem)
    wir: int
    er_vorher: int
    er_erwartet: object        # Feld, das der Planer für ihn nach diesem Schritt erwartet; None = keine Erwartung
    paletten_danach: tuple     # nach seinem Zug
    er_danach: object


@dataclass(frozen=True)
class Lauf:
    art: str
    schritte: int              # Züge bis gelöst, sonst Horizont + 1
    tot_ab: object             # erster Schritt, nach dem es auch mit bekanntem Verhalten keinen Weg mehr gibt; None = nie
    allein_tot: bool           # nach 30 Schritten ist das Lager auch ohne den anderen unlösbar
    start: tuple               # (Paletten, unser Feld, sein Feld)
    zuege: tuple               # Zug je Schritt, nur bei aufzeichnen=True

    def geloest(self, budget: int) -> bool:
        return self.schritte <= budget

    def aktionen(self, budget: int) -> tuple:
        return tuple(z.aktion for z in self.zuege[:budget])


def _annahme(kontext, agent, art: str, x: int, m: int, j: int) -> str:
    """Unter welcher Annahme der nächste Zug geplant wird (liest nur, verändert den Planer nicht)."""
    if art == "bekannt":
        nach, fertig, d, anzahl = kontext.modelle[j]
        return BEKANNT if min(pa.kosten(kontext.modelle[j], x * anzahl + m)) < np.inf else VERLOREN
    if x in agent.besucht and agent.eps > 0:
        return ZUFALL
    if art.startswith("gerade") and agent.richtung is not None:
        if min(pa.kosten(agent.modell, x * agent.modell[3] + agent.richtung)) < np.inf:
            return GERADE
    if min(pa.kosten(kontext.steht, x)) < np.inf:
        return STEHT
    if min(agent.ohne_ihn(x)) < np.inf:
        return OHNE
    return VERLOREN


def _erwartet(kontext, agent, annahme: str, x: int, a: int, richtung):
    """Sein Feld nach diesem Schritt, wie der Planer es erwartet (Rasterfeld) oder None."""
    w = kontext.w
    if annahme == STEHT:
        return W.zerlegen(w, x)[2]
    if annahme == GERADE:
        nach, _, _, anzahl = kontext.gerade[C.GERADE_REGEL]
        return w.frei[(int(nach[x * anzahl + richtung, a]) // anzahl) % w.F]
    return None


def spielen(kontext, aufgabe: tuple, art: str, nummer: int, e: int, horizont: int = C.HORIZONT, aufzeichnen: bool = False) -> Lauf:
    j, c, r, s, m = aufgabe
    w = kontext.w
    nach, fertig, d, anzahl = kontext.modelle[j]
    agent = W.planer(kontext, art, j, W.zufall_agent(nummer, e))
    x = W.zusammensetzen(w, c, r, s)
    start = W.zerlegen(w, x)
    zuege, tot_ab, allein_tot, schritte = [], None, False, horizont + 1
    for t in range(horizont):
        annahme = _annahme(kontext, agent, art, x, m, j) if aufzeichnen else None
        richtung = getattr(agent, "richtung", None)
        a = agent.zug(x, m)
        gross = x * anzahl + m
        geloest = bool(fertig[gross, a])
        if aufzeichnen:
            mitte = int(w.mitte[x, a])
            paletten, wir, er = W.zerlegen(w, mitte)
            erwartet = _erwartet(kontext, agent, annahme, x, a, richtung) if not geloest else None
        if geloest:
            schritte = t + 1
            if aufzeichnen:
                zuege.append(Zug(t + 1, a, annahme, paletten, wir, er, None, paletten, None))
            break
        y, m = divmod(int(nach[gross, a]), anzahl)
        if aufzeichnen:
            paletten_danach, _, er_danach = W.zerlegen(w, y)
            if annahme == BEKANNT:
                erwartet = er_danach
            zuege.append(Zug(t + 1, a, annahme, paletten, wir, er, erwartet, paletten_danach, er_danach))
        agent.gesehen(x, a, y)
        x = y
        if tot_ab is None and d[x * anzahl + m] < 0:
            tot_ab = t + 1
        if t + 1 == C.BUDGET_STANDARD:
            paar = divmod(x, w.F * w.F)
            c_, r_ = paar[0], paar[1] // w.F
            allein_tot = bool(w.d_frei[c_, r_] < 0 and c_ != w.ziel_c)
    return Lauf(art, schritte, tot_ab, allein_tot, start, tuple(zuege))
