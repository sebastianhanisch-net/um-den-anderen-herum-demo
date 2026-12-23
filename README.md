# Um den anderen herum planen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-um-den-anderen-herum-demo.streamlit.app/)**

Neuntes Stück der Linie „Viele Fahrzeuge, eine Fläche“ und erstes von drei Stücken des Abschlusses „Wenn einer nicht mitmacht“ in der „Konzepte“-Reihe für die Website
„Sebastian Hanisch – Operations Research und Machine Learning“. In den Stücken davor (`jeder-fuer-sich-demo` bis `fahrzeug-auftraege-demo`) steuern wir alle Fahrzeuge.
Jetzt fährt ein **fremder Stapler** mit, der nach seiner eigenen Regel handelt; wir planen nach jedem Schritt neu und nehmen über ihn entweder die wahre Regel, das
Stehenbleiben oder das Geradeausfahren an. Dieses und die beiden folgenden Stücke (`wer-ist-der-andere-demo`, `der-andere-reagiert-demo`) nutzen eine eigene kleine
Lagerwelt, nicht die Fläche der Stücke 1 bis 8.

## Warum dieses Problem

Wer alle Fahrzeuge steuert, kann ihre Wege gemeinsam planen. Fährt einer mit, den man nicht steuert, muss man eine Annahme über ihn machen. Die Frage der Demo:
**Was kostet es, ihn als stehend oder als geradeaus fahrend anzunehmen, statt seine Regel zu kennen?**

## Modell

* **Lager:** 5×5 Felder, 3 Regale, 2 Paletten, 2 Stellplätze. Unser Stapler zieht oben, unten, links, rechts oder wartet und schiebt Paletten (ziehen kann er nicht).
  Ziel: beide Paletten auf den Stellplätzen. Je Schritt ziehen erst wir, dann er.
* **Der andere:** zwölf Verhaltensweisen je Familie. **Patrouille (P):** geradeaus, vor einem Hindernis dreht er rechts, links oder kehrt. **Aufträge (A):** er pendelt
  zwischen zwei von drei Stationen. Er fährt jeden oder jeden zweiten Schritt, mit oder ohne Paletten zu schieben.
* **Planer:** „steht“ nimmt an, er bleibe stehen; „geradeaus“, er fahre jeden Schritt in der zuletzt gesehenen Richtung weiter, schiebe Paletten und bleibe vor
  Hindernissen stehen (vor seiner ersten Bewegung wie „steht“); zum Vergleich ein Planer, der seine Regel samt Richtung und Takt kennt. Alle drei rechnen nach jedem
  Schritt neu (kürzester Weg bis gelöst).
* **Festlegungen:** (a) bei gleich kurzen Wegen gilt der erste Zug der Reihenfolge oben, unten, links, rechts, warten; (b) ist das Ziel unter der Annahme mit ihm
  nicht erreichbar, planen „steht“ und „geradeaus“, als wäre er nicht da („geradeaus“ versucht vorher die Annahme „steht“); (c) sehen „steht“ und „geradeaus“ dieselbe Lage
  wieder, ziehen sie zufällig, nur unter Zügen, nach denen das Lager ohne ihn lösbar bleibt.
* **Aufgaben:** die Testlager 10000 bis 10029, je Lager 3 Aufgaben je Verhalten (36 je Familie und Lager, 1080 je Familie); unser Start braucht ohne ihn mindestens
  8 Züge. Zufall aus SplitMix64, Zufalls-Seed 20261222.

Formeln, Zeichen und Literatur stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

Die App rechnet die gezeigte Aufgabe (die erste von drei je Verhalten) bei jedem Wechsel live mit allen drei Planern bis 100 Schritte. Die Zahlen unten stammen aus
der vorgerechneten Datei `uah_zahlen.json`, erzeugt und mit `--check` geprüft von `tools/messen.py`. Der Rechenkern ist aus dem gemeinsamen Kern der drei Stücke
unverändert kopiert (`pm_rng.py`, `pm_welt.py`, `pn_fremd.py`, `pn_agenten.py`); `uah_suche.py` ersetzt nur die Rückwärtssuche und den Aufbau der Übergangstabelle
durch schnellere Fassungen mit gleichem Ergebnis (im Test verglichen).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen gelten für diese Lagerwelt, die 30 Testlager und die gewählten Verhaltensweisen; „Punkte“ sind Prozentpunkte, der Standardfehler (SE) wird über die 30
Lager gebildet (Differenzen gepaart je Lager). Die Belege stehen in `tests/test_claims.py`.

| Frage | Befund (P = Patrouille, A = Aufträge) |
|---|---|
| Wie viel wird in 30 Schritten gelöst? | P: bekannt 92,5 %, „steht“ 78,0 %, „geradeaus“ 78,3 %. A: bekannt 84,0 %, „steht“ 69,1 %, „geradeaus“ 68,3 % (je 1080 Aufgaben). |
| Wie groß ist der Abstand zu „bekannt“? | Bei 30 Schritten: „steht“ 14,5 ± 1,4 (P) und 14,9 ± 1,6 (A) Punkte, „geradeaus“ 14,2 ± 1,5 (P) und 15,6 ± 1,5 (A). |
| „steht“ oder „geradeaus“? | Bei 30 Schritten gleichauf: „geradeaus“ minus „steht“ ist 0,4 ± 0,7 (P) und −0,7 ± 1,2 (A) Punkte. |
| Was macht das Schieben aus? | Schiebt er keine Paletten, fehlen bei 30 Schritten 5,6 („steht“) und 6,9 („geradeaus“) Punkte in P und 10,0 und 10,6 in A; schiebt er, sind es 23,5 und 21,5 in P und 19,8 und 20,7 in A. |
| Wie viele Schritte mehr? | Lösen „bekannt“ und der Planer eine Aufgabe in 30 Schritten, braucht „steht“ in 67,0 % (P) und 59,9 % (A) der Fälle keinen Schritt mehr, „geradeaus“ in 66,2 % und 59,9 %. Im Mittel sind es 1,48 (P) und 1,80 (A) Schritte mehr mit „steht“. |
| Warum geht es schief? | Von den Aufgaben, die mit bekanntem Verhalten in höchstens 100 Schritten lösbar sind, die „steht“ aber in 30 Schritten nicht schafft, gibt es bei 121 von 174 (P) und 105 von 188 (A) dann keinen Weg mehr, auch nicht mit bekanntem Verhalten; davon wären 113 (P) und 89 (A) auch ohne ihn nicht mehr lösbar. „geradeaus“: 107 von 170 (P) und 102 von 196 (A). |
| Reicht mehr Zeit? | Bei 100 Schritten fehlen noch 11,6 („steht“) und 10,7 („geradeaus“) Punkte in P und 10,4 und 11,0 in A. |
| Und bei wenig Zeit? | Bei 10 Schritten werden auch mit bekanntem Verhalten nur 27,8 % (P) bzw. 23,0 % (A) der Aufgaben gelöst. |
| Wozu der Zufallszug? | Ohne ihn löst „steht“ in 30 Schritten 75,1 % (P) und 60,7 % (A), „geradeaus“ 76,5 % und 58,4 %. In A sind das 8,3 und 9,9 Punkte weniger, in P 2,9 und 1,9. |
| Braucht es die Aktion „warten“? | Kaum: Bei bekanntem Verhalten bringt sie in 0 von 1016 (P) und 1 von 934 (A) lösbaren Aufgaben einen kürzeren Weg. Ob Abwarten als solches hilft, sagt diese Zahl nicht: Stehen bleiben kann unser Stapler auch ohne die Aktion, indem er gegen Wand, Regal oder den anderen fährt. |

## Befunde und Korrekturen gegenüber dem Plan

Die Hypothesen samt Schwellen standen vor der Messung fest:

* **H1 bestätigt:** „steht“ und „geradeaus“ liegen mindestens 10 Punkte und mehr als 2 SE hinter „bekannt“ (beide Familien).
* **H2 bestätigt:** Zwischen „steht“ und „geradeaus“ liegt weniger als 2 SE.
* **H3 bestätigt:** Ohne Zufallszug verliert A mindestens 5 Punkte, P weniger als A.
* **H4 bestätigt:** Der Abstand ist bei 100 Schritten mindestens 8 Punkte und ändert sich von 50 auf 100 um höchstens 2,5.
* **H5 bestätigt:** Mindestens die Hälfte der offenen „steht“-Aufgaben hat auch mit bekanntem Verhalten keinen Weg mehr.
* **H6 nur für P bestätigt:** „Ohne Schieben ist der Abstand unter der Hälfte des Abstands mit Schieben.“ In P ja. In A ist er knapp **nicht** unter der Hälfte
  (10,0 gegen 9,9 bei „steht“, 10,6 gegen 10,4 bei „geradeaus“), der Unterschied mit und ohne Schieben ist aber deutlich. Die App sagt deshalb nur für P „schrumpft“.
* **H7 bis H9 bestätigt:** Mindestens die Hälfte der gemeinsam gelösten Aufgaben braucht keinen Schritt mehr; die Aktion „warten“ verkürzt in höchstens 1 %; bei 10 Schritten löst
  „bekannt“ unter 30 %.
* **H10** (höchstens 2 Sekunden Rechenzeit je Klick lokal): beim wiederholten Rechnen 1,2 bis 1,8 Sekunden, beim ersten Aufruf 2,8 Sekunden (Messung dieser README,
  nicht im Test; Rechnung und Abbildung ohne Streamlit, ein Rechner, sechs Lager mit je vier Verhalten).

Weitere Abweichungen vom Plan: Die kopierten Kerndateien behalten ihre Namen (die Importe hängen daran). Der Plan beschreibt den Rückfall nur als „planen, als wäre er
nicht da“; „geradeaus“ versucht vorher die Annahme „steht“. Der Plan nennt als Ursache des Festfahrens „Palette an Wand oder Regal“; die App sagt nur, was gemessen ist
(auch ohne ihn nicht mehr lösbar).

## Ehrliche Grenzen

* Ein ausgedachtes Modell mit einem anderen Stapler und selbst entworfenen Verhaltensweisen; über wirkliche Lager sagt die Demo nichts.
* Die Aussagen gelten für 5×5-Lager und die gewählten 24 Verhaltensweisen. Größere Lager, mehrere andere oder ein anderer, der schon auf unsere Nähe reagiert, sind nicht gemessen (stehen wir ihm im Weg, wartet er oder dreht ab wie vor jedem Hindernis).
* „Bekannt“ ist der Vergleichswert, kein erreichbares Verfahren: Er kennt Regel, Richtung und Takt des anderen. Sein Weg ist der kürzeste bei bekanntem Verhalten in
  diesem Modell.
* „steht“ und „geradeaus“ sind zwei einfache Annahmen; ein Planer, der mehrere Verhaltensweisen gleichzeitig bedenkt oder aus dem Verlauf schließt, fehlt hier
  (dafür ist `wer-ist-der-andere-demo` gedacht).

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

117 Tests (Laufzeit auf einem Rechner unter 2 Minuten). Darin: ein zweiter, unabhängig geschriebener Rechenweg (Punkte statt Feldnummern, Vorwärtssuchen statt Rückwärtstabellen) für die Regeln der Welt und
die Planer, das Handbeispiel auf 3×3 Feldern (bekannt 4, „steht“ 8, „geradeaus“ 7 Schritte), Prüfsummen der kopierten Kerndateien, der Vergleich der schnellen
Fassungen mit dem Kern, ein nachgemessenes Lager je Familie, die Verdikte beidseits ihrer Schwellen, AppTest-Rauchtests und jede Zahl dieser README, soweit nicht als
„nicht im Test“ bezeichnet.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App: drei Experimente, Grenzen, Formeln |
| `pm_rng.py`, `pm_welt.py`, `pn_fremd.py`, `pn_agenten.py` | unverändert kopierter Rechenkern (Zufall, Lager, Verhaltensweisen, Planer) |
| `uah_constants.py` | Testlager, Familien, Budgets, Farben |
| `uah_welt.py` | Lager, Aufgaben, Planer und Namen der Verhaltensweisen |
| `uah_lauf.py` | eine Aufgabe spielen und aufzeichnen |
| `uah_suche.py` | schnellere Rückwärtssuche und Übergangstabelle, gleiches Ergebnis |
| `uah_messung.py`, `tools/messen.py` | Messung und Datei `uah_zahlen.json` (`--check` rechnet neu und vergleicht) |
| `uah_zahlen.json` | alle vorgerechneten Zahlen |
| `uah_evaluation.py` | Kennzahlen und Verdikte |
| `uah_visualization.py` | Abbildungen |
| `uah_layout.py`, `uah_presets.py` | fester Kopf, Regler und Permalink |
| `modul_frisch.py` | lädt geänderte Module nach einem Update neu |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Kein Planen mit mehreren Verhaltensweisen oder mit Raten aus dem Verlauf, kein reagierender anderer (Stücke 10 und 11).
* Keine größeren Lager, keine mehreren fremden Stapler, keine Presets, kein PDF-Export: die Seite stellt eine Frage mit drei Reglern.
* Keine Aussage über eine Neuheit oder über wirkliche Lager.

## Lokal ausführen

```bash
pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
