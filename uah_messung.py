"""Der Messlauf: je Lager und Familie die 36 Aufgaben mit allen Planern bis 100 Schritte. `tools/messen.py` ruft das und schreibt
`uah_zahlen.json`; die Tests rechnen einzelne Lager damit nach."""

import numpy as np
import pn_fremd as pf

import uah_constants as C
import uah_lauf as L
import uah_suche as S
import uah_welt as W


def messe_lager(nummer: int, fam: str) -> dict:
    """Rohdaten eines Lagers: je Planer `schritte`, `tot_ab` (0 = nie), `allein30`; dazu `d_start` mit fünf und mit vier Aktionen (ohne Warten)."""
    w = W.welt(nummer)
    kontext = W.Kontext(w, fam)
    aufgaben = W.aufgaben(w, fam)
    erg = {art: {"schritte": [], "tot_ab": [], "allein30": []} for art in C.PLANER_MESSUNG}
    fuenf, vier = [], []
    ohne_warten = {}
    for e, ep in enumerate(aufgaben):
        j, c, r, s, m = ep
        nach, fertig, d, anzahl = kontext.modelle[j]
        if j not in ohne_warten:
            gueltig = np.repeat(w.gueltig, anzahl)
            ohne_warten[j] = S.suche_rueckwaerts(nach[:, :4], fertig[:, :4], gueltig)
        gross = W.zusammensetzen(w, c, r, s) * anzahl + m
        fuenf.append(int(d[gross]))
        vier.append(int(ohne_warten[j][gross]))
        for art in C.PLANER_MESSUNG:
            lauf = L.spielen(kontext, ep, art, nummer, e)
            erg[art]["schritte"].append(lauf.schritte)
            erg[art]["tot_ab"].append(lauf.tot_ab or 0)
            erg[art]["allein30"].append(int(lauf.allein_tot))
    erg["d_start"] = fuenf
    erg["d_start_ohne_warten"] = vier
    return erg


def messe_auftrag(auftrag: tuple) -> tuple:
    nummer, fam = auftrag
    return nummer, fam, messe_lager(nummer, fam)


def zusammenfuehren(ergebnisse: dict) -> dict:
    """{(nummer, fam): Rohdaten} -> {fam: {Planer: {Feld: Liste je Lager}}, ...}, Lager in der Reihenfolge von C.LAGER."""
    roh = {}
    for fam in C.FAMILIEN:
        roh[fam] = {
            art: {feld: [ergebnisse[(n, fam)][art][feld] for n in C.LAGER] for feld in ("schritte", "tot_ab", "allein30")}
            for art in C.PLANER_MESSUNG
        }
        roh[fam]["d_start"] = [ergebnisse[(n, fam)]["d_start"] for n in C.LAGER]
        roh[fam]["d_start_ohne_warten"] = [ergebnisse[(n, fam)]["d_start_ohne_warten"] for n in C.LAGER]
    return roh


SEED = pf.SEED
