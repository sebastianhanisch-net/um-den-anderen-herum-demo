"""Konstanten: Regler-Grenzen, Messfestlegungen und Farben. Es gibt keine Presets (Schnellstart), weil der Plan keine vorsieht."""

LAGER_ERSTES, LAGER_LETZTES = 10000, 10029             # die 30 Testlager der Messung
LAGER = tuple(range(LAGER_ERSTES, LAGER_LETZTES + 1))
FAMILIEN = ("P", "A")
FAMILIE_NAME = {"P": "Patrouille", "A": "Aufträge"}
MITGLIEDER = 12                                        # Verhaltensweisen je Familie
JE = 3                                                 # Aufgaben je Verhalten und Lager
AUFGABEN = MITGLIEDER * JE                             # Aufgaben je Lager und Familie

BUDGET_MIN, BUDGET_MAX, BUDGET_STANDARD = 10, 100, 30  # Schrittbudget
HORIZONT = BUDGET_MAX                                  # gemessen wird immer bis 100 Schritte
ANTEIL_ZUFALL = 1.0                                    # Zufallszug bei wiederholter Lage: immer
GERADE_REGEL = ("bleibt", 1, True)                     # geradeaus: jeden Schritt, schiebt, bleibt vor Hindernissen stehen

PLANER = ("bekannt", "steht", "gerade")                # die drei Planer der Seite
PLANER_MESSUNG = PLANER + ("steht0", "gerade0")        # dazu die Gegenprobe ohne Zufallszug
PLANER_NAME = {
    "bekannt": "Verhalten bekannt",
    "steht": "„steht“",
    "gerade": "„geradeaus“",
    "steht0": "„steht“ ohne Zufallszug",
    "gerade0": "„geradeaus“ ohne Zufallszug",
}
PLANER_FARBE = {"bekannt": "#2F6B65", "steht": "#c96a00", "gerade": "#4c78a8"}

AKTION_NAME = ("oben", "unten", "links", "rechts", "warten")

FARBE_WIR = "#0b5cc4"
FARBE_ER = "#c0392b"
FARBE_PALETTE = "#a9793f"
FARBE_REGAL = "#6b7280"
FARBE_ZIEL = "#2F6B65"
