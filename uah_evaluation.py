"""Kennzahlen aus den eingefrorenen Rohdaten (`uah_zahlen.json`) und die Verdikte als reine Funktionen (Art, Text).

Rohdaten je Familie und Planer: `schritte`, `tot_ab`, `allein30` als [30 Lager][36 Aufgaben]; die Aufgabe e gehört zum Verhalten j = e // 3.
„Punkte“ sind Prozentpunkte, der Standardfehler (SE) wird über die 30 Lager gebildet, Differenzen gepaart je Lager."""

import json
from pathlib import Path

import numpy as np

import uah_constants as C

ZAHLEN = Path(__file__).resolve().parent / "uah_zahlen.json"
BUDGETS = tuple(range(C.BUDGET_MIN, C.BUDGET_MAX + 1))


def lade(pfad=ZAHLEN) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def feld(roh, fam: str, art: str, name: str = "schritte") -> np.ndarray:
    return np.array(roh[fam][art][name], dtype=np.int64)


def schiebt_maske(fam: str, schiebend: bool) -> np.ndarray:
    """Aufgaben, deren Verhalten Paletten schiebt (bzw. nicht schiebt): in beiden Familien die ungeraden Verhaltensnummern."""
    j = np.arange(C.AUFGABEN) // C.JE
    return (j % 2 == 1) if schiebend else (j % 2 == 0)


def mittel_se(werte) -> tuple:
    werte = np.asarray(werte, dtype=np.float64)
    if len(werte) < 2:
        return float(werte.mean()), 0.0
    return float(werte.mean()), float(werte.std(ddof=1) / np.sqrt(len(werte)))


def je_lager(roh, fam: str, art: str, budget: int = C.BUDGET_STANDARD, maske=None) -> np.ndarray:
    """Anteil gelöst (in Prozent) je Lager."""
    geloest = feld(roh, fam, art) <= budget
    if maske is not None:
        geloest = geloest[:, maske]
    return geloest.mean(axis=1) * 100.0


def geloest(roh, fam: str, art: str, budget: int = C.BUDGET_STANDARD, maske=None) -> tuple:
    return mittel_se(je_lager(roh, fam, art, budget, maske))


def differenz(roh, fam: str, a: str, b: str, budget: int = C.BUDGET_STANDARD, maske=None) -> tuple:
    """a minus b, gepaart je Lager."""
    return mittel_se(je_lager(roh, fam, a, budget, maske) - je_lager(roh, fam, b, budget, maske))


def budget_kurve(roh, fam: str, art: str) -> list:
    schritte = feld(roh, fam, art)
    return [float((schritte <= b).mean() * 100.0) for b in BUDGETS]


def festgefahren(roh, fam: str, art: str, budget: int = C.BUDGET_STANDARD) -> dict:
    """Von den am Anfang lösbaren Aufgaben (mit bekanntem Verhalten in 100 Schritten), die `art` nach `budget` Schritten nicht gelöst hat:
    bei wie vielen gibt es dann keinen Weg mehr, auch mit bekanntem Verhalten, und wie viele davon waren auch ohne den anderen unlösbar
    (nur für budget = 30 gemessen)."""
    start = feld(roh, fam, "bekannt") <= C.HORIZONT
    offen = start & (feld(roh, fam, art) > budget)
    ab = feld(roh, fam, art, "tot_ab")
    tot = offen & (ab > 0) & (ab <= budget)
    erg = {"offen": int(offen.sum()), "tot": int(tot.sum())}
    if budget == C.BUDGET_STANDARD:
        erg["tot_auch_allein"] = int((tot & (feld(roh, fam, art, "allein30") > 0)).sum())
    return erg


def mehrschritte(roh, fam: str, art: str, budget: int = C.BUDGET_STANDARD) -> dict:
    """Aufgaben, die `bekannt` und `art` in `budget` Schritten lösen: Schritte mehr als mit bekanntem Verhalten."""
    a, b = feld(roh, fam, "bekannt"), feld(roh, fam, art)
    beide = (a <= budget) & (b <= budget)
    mehr = (b - a)[beide]
    if not len(mehr):
        return {"beide": 0, "mittel": 0.0, "keine_prozent": 0.0, "ab5_prozent": 0.0}
    return {"beide": int(beide.sum()), "mittel": float(mehr.mean()), "keine_prozent": float((mehr <= 0).mean() * 100.0),
            "ab5_prozent": float((mehr >= 5).mean() * 100.0)}


def warten(roh, fam: str) -> dict:
    """Bei bekanntem Verhalten: bei wie vielen lösbaren Aufgaben ist der Weg mit Warten kürzer (oder nur dann vorhanden)?"""
    mit = np.array(roh[fam]["d_start"], dtype=np.int64)
    ohne = np.array(roh[fam]["d_start_ohne_warten"], dtype=np.int64)
    loesbar = mit > 0
    return {"loesbar": int(loesbar.sum()), "kuerzer": int((loesbar & ((ohne < 0) | (ohne > mit))).sum())}


def auswertung(roh) -> dict:
    """Alle Zahlen, die die Seite zeigt oder ein späteres Stück braucht."""
    erg = {}
    for fam in C.FAMILIEN:
        f = {"geloest": {}, "diff": {}, "schieben": {}, "festgefahren": {}, "mehrschritte": {}, "warten": warten(roh, fam),
             "budget": {art: budget_kurve(roh, fam, art) for art in C.PLANER}}
        for art in C.PLANER_MESSUNG:
            w, se = geloest(roh, fam, art)
            f["geloest"][art] = {"wert": w, "se": se}
        for a, b in (("bekannt", "steht"), ("bekannt", "gerade"), ("gerade", "steht"), ("steht", "steht0"), ("gerade", "gerade0")):
            w, se = differenz(roh, fam, a, b)
            f["diff"][f"{a}_{b}"] = {"wert": w, "se": se}
        for name, schiebend in (("schiebt", True), ("schiebt_nicht", False)):
            maske = schiebt_maske(fam, schiebend)
            f["schieben"][name] = {art: geloest(roh, fam, art, maske=maske)[0] for art in C.PLANER}
            for b in ("steht", "gerade"):
                w, se = differenz(roh, fam, "bekannt", b, maske=maske)
                f["schieben"][name][f"diff_{b}"] = {"wert": w, "se": se}
        for b in ("steht", "gerade"):
            schieb = je_lager(roh, fam, "bekannt", maske=schiebt_maske(fam, True)) - je_lager(roh, fam, b, maske=schiebt_maske(fam, True))
            nicht = je_lager(roh, fam, "bekannt", maske=schiebt_maske(fam, False)) - je_lager(roh, fam, b, maske=schiebt_maske(fam, False))
            w, se = mittel_se(schieb - nicht)
            f["schieben"][f"abstand_schiebt_minus_nicht_{b}"] = {"wert": w, "se": se}
        for art in ("steht", "gerade"):
            f["festgefahren"][art] = festgefahren(roh, fam, art)
            f["mehrschritte"][art] = mehrschritte(roh, fam, art)
        erg[fam] = f
    return erg


def steht_block(roh) -> dict:
    """Der Block, den `wer-ist-der-andere-demo` nachrechnet: Anteil des Zufallszugs, gelöst (30 Schritte) je Familie und je Fall."""
    block = {"anteil": C.ANTEIL_ZUFALL}
    for fam in C.FAMILIEN:
        w, se = geloest(roh, fam, "steht")
        faelle = (feld(roh, fam, "steht") <= C.BUDGET_STANDARD).astype(int)
        block[fam] = {"geloest": {"wert": w, "se": se, "faelle": int(faelle.size)}, "faelle": faelle.tolist()}
    return block


# ------------------------------------------------------------ Verdikte

def zahl(x: float, stellen: int = 1) -> str:
    """Deutsche Schreibweise mit fester Stellenzahl."""
    return f"{x:.{stellen}f}".replace(".", ",")


def _schritte(n: int) -> str:
    return "1 Schritt" if n == 1 else f"{n} Schritte"


def _in_schritten(n: int) -> str:
    """Dativ, für „in“ und „bei“."""
    return "1 Schritt" if n == 1 else f"{n} Schritten"


def verdikt_lauf(laeufe: dict, budget: int) -> tuple:
    """Experiment 1. `laeufe` = {"bekannt": Lauf, "steht": Lauf, "gerade": Lauf}, aufgezeichnet."""
    bekannt = laeufe["bekannt"]
    if not bekannt.geloest(budget):
        return "warning", f"Auch mit bekanntem Verhalten lässt sich diese Aufgabe nicht in {_in_schritten(budget)} lösen."
    k = bekannt.schritte
    einfach = ("steht", "gerade")
    if all(laeufe[a].geloest(budget) for a in einfach):
        werte = [laeufe[a].schritte for a in einfach]
        if all(n == k for n in werte):
            if all(laeufe[a].aktionen(budget) == bekannt.aktionen(budget) for a in einfach):
                return "success", "Alle drei Planer fahren dieselben Züge: Hier macht die Annahme keinen Unterschied."
            return "success", f"Die Züge unterscheiden sich, aber alle drei Planer sind nach {_in_schritten(k)} fertig."
        return "info", (f"Mit bekanntem Verhalten ist die Aufgabe nach {_in_schritten(k)} gelöst, mit der Annahme „steht“ nach "
                        f"{_in_schritten(werte[0])} und mit „geradeaus“ nach {_in_schritten(werte[1])}.")
    saetze = [f"Mit bekanntem Verhalten ist die Aufgabe nach {_in_schritten(k)} gelöst."]
    for art in einfach:
        lauf = laeufe[art]
        name = f"Der Planer {C.PLANER_NAME[art]}"
        if lauf.geloest(budget):
            saetze.append(f"{name} ist nach {_in_schritten(lauf.schritte)} fertig.")
        elif lauf.tot_ab is not None and lauf.tot_ab <= budget:
            saetze.append(f"{name} hat sich festgefahren: Von seiner Lage aus führt kein Weg mehr zum Ziel, auch nicht mit bekanntem Verhalten.")
        else:
            saetze.append(f"{name} schafft die Aufgabe nicht in {_in_schritten(budget)}.")
    return "warning", " ".join(saetze)


def _spanne(a: float, b: float) -> str:
    """„6 bis 7“ bzw. „6“ aus zwei Werten, auf ganze Punkte gerundet."""
    klein, gross = sorted((round(a), round(b)))
    return str(klein) if klein == gross else f"{klein} bis {gross}"


def schrumpft(familie_zahlen: dict) -> bool:
    """Ist der Abstand ohne Schieben gegen beide einfachen Planer unter der Hälfte des Abstands mit Schieben und der Unterschied gesichert?"""
    s = familie_zahlen["schieben"]
    for b in ("steht", "gerade"):
        d = s[f"abstand_schiebt_minus_nicht_{b}"]
        if not (s["schiebt_nicht"][f"diff_{b}"]["wert"] < s["schiebt"][f"diff_{b}"]["wert"] / 2 and d["wert"] > 2 * d["se"]):
            return False
    return True


def verdikt_wie_oft(fam: str, z: dict) -> tuple:
    """Experiment 2 bei 30 Schritten; `z` = auswertung(roh)[fam]."""
    g = z["geloest"]
    text = (f"**Familie {C.FAMILIE_NAME[fam]}:** In 30 Schritten werden mit bekanntem Verhalten {zahl(g['bekannt']['wert'])} % der Aufgaben "
            f"gelöst, mit „steht“ {zahl(g['steht']['wert'])} % und mit „geradeaus“ {zahl(g['gerade']['wert'])} %.")
    s = z["schieben"]
    nicht = (s["schiebt_nicht"]["diff_steht"]["wert"], s["schiebt_nicht"]["diff_gerade"]["wert"])
    mit = (s["schiebt"]["diff_steht"]["wert"], s["schiebt"]["diff_gerade"]["wert"])
    if schrumpft(z):
        text += (f" Schiebt er keine Paletten, schrumpft der Abstand zu „bekannt“ auf {_spanne(*nicht)} Punkte; schiebt er, sind es "
                 f"{_spanne(*mit)}.")
    else:
        text += (f" Schiebt er keine Paletten, ist der Abstand zu „bekannt“ {_spanne(*nicht)} Punkte; schiebt er, sind es {_spanne(*mit)}.")
    d = z["diff"]["gerade_steht"]
    if abs(d["wert"]) < 2 * d["se"]:
        text += " „steht“ und „geradeaus“ liegen gleichauf."
    elif d["wert"] > 0:
        text += f" „geradeaus“ löst {zahl(d['wert'])} Punkte mehr als „steht“."
    else:
        text += f" „steht“ löst {zahl(-d['wert'])} Punkte mehr als „geradeaus“."
    return "info", text


def satz_dazu(z: dict) -> str:
    """Zu Experiment 2: Mehrschritte, festgefahrene Aufgaben und die Gegenprobe ohne Zufallszug; `z` = auswertung(roh)[fam]."""
    m, g = z["mehrschritte"], z["geloest"]
    s = z["festgefahren"]["steht"]
    text = (f"Unter den Aufgaben, die mit bekanntem Verhalten **und** mit „steht“ in 30 Schritten gelöst werden, braucht „steht“ in "
            f"{zahl(m['steht']['keine_prozent'], 0)} % **keinen Schritt mehr** als mit bekanntem Verhalten; für „geradeaus“ sind es "
            f"{zahl(m['gerade']['keine_prozent'], 0)} %.")
    if s["offen"]:
        text += (f" Von den {s['offen']} Aufgaben, die mit bekanntem Verhalten in höchstens {C.HORIZONT} Schritten lösbar sind, die „steht“ "
                 f"aber in 30 Schritten nicht schafft, haben {s['tot']} dann **keinen Weg mehr**, auch nicht mit bekanntem Verhalten; "
                 f"{s['tot_auch_allein']} davon wären auch ohne ihn nicht mehr lösbar.")
    text += (f" Ohne den Zufallszug bei wiederholter Lage löst „steht“ {zahl(g['steht0']['wert'])} % statt {zahl(g['steht']['wert'])} %, "
             f"„geradeaus“ {zahl(g['gerade0']['wert'])} % statt {zahl(g['gerade']['wert'])} %.")
    return text


FAST_GLEICH = 2.5       # Punkte: so wenig darf sich der Abstand bis 100 Schritte noch ändern, um „bleibt fast gleich“ zu heißen
NOCH_DA = 8.0           # Punkte: so groß muss er bei 100 Schritten noch sein, um „bleibt“ zu heißen
WENIG = 30.0            # Prozent: darunter nennt die App das Budget knapp


def _knapp(prozent: float) -> str:
    if 25 <= prozent < WENIG:
        return "nur gut ein Viertel"
    if 20 <= prozent < 25:
        return "nur knapp ein Viertel"
    return f"nur {zahl(prozent)} %"


def verdikt_budget(fam: str, budget: int, z: dict, tot: dict) -> tuple:
    """Experiment 3; `z` = auswertung(roh)[fam], `tot` = festgefahren(roh, fam, "steht", budget)."""
    kurve = z["budget"]
    i, ende = budget - C.BUDGET_MIN, C.BUDGET_MAX - C.BUDGET_MIN
    fehlt = {a: kurve["bekannt"][i] - kurve[a][i] for a in ("steht", "gerade")}
    zuletzt = {a: kurve["bekannt"][ende] - kurve[a][ende] for a in ("steht", "gerade")}
    text = (f"**Bei {_in_schritten(budget)}** fehlen gegenüber bekanntem Verhalten {zahl(fehlt['steht'])} Punkte („steht“) und "
            f"{zahl(fehlt['gerade'])} Punkte („geradeaus“), Familie {C.FAMILIE_NAME[fam]}.")
    if kurve["bekannt"][i] < WENIG:
        return "warning", text + f" Das Budget ist so knapp, dass auch mit bekanntem Verhalten {_knapp(kurve['bekannt'][i])} der Aufgaben gelingt."
    bleibt = all(zuletzt[a] >= NOCH_DA for a in fehlt)
    if budget >= 50 and bleibt and all(abs(fehlt[a] - zuletzt[a]) <= FAST_GLEICH for a in fehlt):
        text += (" Auch beim größten gemessenen Budget verschwindet der Abstand nicht." if budget == C.BUDGET_MAX
                 else f" Bis {C.BUDGET_MAX} Schritte ändert sich der Abstand kaum noch.")
        if tot["offen"]:
            text += (f" Von den {tot['offen']} mit bekanntem Verhalten lösbaren Aufgaben, die „steht“ nach {_in_schritten(budget)} noch "
                     f"nicht gelöst hat, haben {tot['tot']} keinen Weg mehr (festgefahren).")
    elif bleibt:
        text += (f" Auch bei {C.BUDGET_MAX} Schritten bleiben noch {zahl(zuletzt['steht'])} Punkte („steht“) und "
                 f"{zahl(zuletzt['gerade'])} Punkte („geradeaus“).")
    return "info", text
