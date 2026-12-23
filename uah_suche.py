"""Schnellere Fassungen von `pn_fremd.suche_rueckwaerts` und `pn_fremd.Welt.modell`. Gleiches Ergebnis wie im Kern (geprüft in tests/test_oracle_*.py).

Der kopierte Rechenkern (`pn_fremd.py`) bleibt unverändert; dieses Modul ersetzt beim Import nur die beiden Namen. `ORIGINAL` und
`ORIGINAL_MODELL` behalten die Kernfassungen für den Vergleich im Test."""

import numpy as np

import pn_fremd as pf

if getattr(pf.suche_rueckwaerts, "__module__", None) == "pn_fremd":
    ORIGINAL = pf.suche_rueckwaerts
else:  # das Modul wurde neu geladen (modul_frisch): die Kernfassung liegt am bereits gemerkten Attribut
    ORIGINAL = pf._kern_suche_rueckwaerts


def suche_rueckwaerts(nach, fertig, gueltig):
    """Abstand (Züge bis gelöst) bei deterministischem Übergang; -1 = unlösbar oder ungültig. `nach` [N, A], `fertig` [N, A], `gueltig` [N].

    Von den Zuständen mit einem lösenden Zug aus wird rückwärts über die Vorgängerliste gesucht."""
    anzahl, aktionen = nach.shape
    ziel = nach.ravel()
    zeiger = np.zeros(anzahl + 1, dtype=np.int64)
    np.cumsum(np.bincount(ziel, minlength=anzahl), out=zeiger[1:])
    # Vorgängerliste: Folgezustand in die oberen, Stelle in die unteren 32 Bit und die Zahlen sortieren (viel schneller als argsort)
    schluessel = (ziel.astype(np.int64) << 32) | np.arange(ziel.size, dtype=np.int64)
    schluessel.sort()
    vorgaenger = ((schluessel & 0xFFFFFFFF) // aktionen).astype(np.int32)
    del schluessel
    d = np.full(anzahl, -1, dtype=np.int16)
    front = np.flatnonzero(gueltig & fertig.any(axis=1))
    d[front] = 1
    frei = gueltig & (d < 0)
    maske = np.zeros(anzahl, dtype=bool)
    stufe = 1
    while front.size:
        stufe += 1
        anfang = zeiger[front]
        laenge = zeiger[front + 1] - anfang
        summe = int(laenge.sum())
        if not summe:
            break
        stellen = np.repeat(anfang - np.concatenate([[0], np.cumsum(laenge)[:-1]]), laenge) + np.arange(summe)
        neu = vorgaenger[stellen]
        neu = neu[frei[neu]]
        maske[neu] = True
        front = np.flatnonzero(maske)
        maske[front] = False
        frei[front] = False
        d[front] = stufe
    return d


if pf.Welt.modell.__module__ == "pn_fremd":
    ORIGINAL_MODELL = pf.Welt.modell
else:  # neu geladen (modul_frisch): die Kernfassung liegt am bereits gemerkten Attribut
    ORIGINAL_MODELL = pf.Welt._kern_modell


def modell(welt, mitglied):
    """Wie `pn_fremd.Welt.modell`, die Nachfolgertabelle aber in einem Zugriff statt spaltenweise: (nach [N, 5], fertig [N, 5], abstand [N], M)."""
    fx, m_anzahl = welt.fremd(mitglied)
    n = len(welt.gc)
    nach = fx.reshape(n, m_anzahl)[welt.mitte].transpose(0, 2, 1).reshape(n * m_anzahl, pf.AKTIONEN).astype(np.int32)
    fertig = np.repeat(welt.fertig, m_anzahl, axis=0)
    gueltig = np.repeat(welt.gueltig, m_anzahl)
    return nach, fertig, pf.suche_rueckwaerts(nach, fertig, gueltig), m_anzahl


pf._kern_suche_rueckwaerts = ORIGINAL
pf.suche_rueckwaerts = suche_rueckwaerts
pf.Welt._kern_modell = ORIGINAL_MODELL
pf.Welt.modell = modell
