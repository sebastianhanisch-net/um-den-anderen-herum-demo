"""Erzeugt `uah_zahlen.json` (alle vorgerechneten Zahlen der Seite) oder prüft die Datei.

    python tools/messen.py                  # messen und schreiben
    python tools/messen.py --check          # neu messen und mit der Datei vergleichen (Rückgabewert 1 bei Abweichung)
    python tools/messen.py --prozesse 3     # Zahl der Rechenprozesse (Vorgabe 3)

Gemessen: Testlager 10000 bis 10029, je Familie 36 Aufgaben je Lager (3 je Verhalten), Planer bekannt, steht, geradeaus sowie steht und
geradeaus ohne Zufallszug, bis 100 Schritte. Dauer mit einem Prozess rund 10 bis 20 Minuten."""

import argparse
import json
import math
import os
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uah_constants as C  # noqa: E402
import uah_evaluation as E  # noqa: E402
import uah_messung as M  # noqa: E402


def messen(prozesse: int) -> dict:
    auftraege = [(n, fam) for n in C.LAGER for fam in C.FAMILIEN]
    ergebnisse, t0 = {}, time.time()
    pool = Pool(prozesse) if prozesse > 1 else None
    lauf = pool.imap_unordered(M.messe_auftrag, auftraege) if pool else map(M.messe_auftrag, auftraege)
    for i, (nummer, fam, erg) in enumerate(lauf, 1):
        ergebnisse[(nummer, fam)] = erg
        print(f"{i}/{len(auftraege)}: Lager {nummer} {fam} ({time.time() - t0:.0f} s)", flush=True)
    if pool:
        pool.close()
        pool.join()
    roh = M.zusammenfuehren(ergebnisse)
    return {
        "meta": {
            "lager": list(C.LAGER), "familien": list(C.FAMILIEN), "je_verhalten": C.JE, "horizont": C.HORIZONT,
            "budget_standard": C.BUDGET_STANDARD, "zufalls_seed": M.SEED,
            "reihenfolge": "Listen je Fall: [Lager 10000..10029][Aufgabe e 0..35], Verhalten j = e // 3; Zufall des Planers: "
                           "pf.Zufall(pf.STROM_AGENT, (Lager * 64 + e) % 65536)",
        },
        "steht": E.steht_block(roh),
        "auswertung": E.auswertung(roh),
        "roh": roh,
    }


def text(daten: dict) -> str:
    """JSON mit Einrückung, Zahlenlisten auf einer Zeile."""
    roh = json.dumps(daten, ensure_ascii=False, indent=1)
    return re.sub(r"\[[\s\d,.eE+-]*?\]", lambda m: "[" + ",".join(t.strip() for t in m.group(0)[1:-1].split(",")) + "]", roh) + "\n"


def unterschiede(a, b, pfad="") -> list:
    """Abweichungen zweier JSON-Bäume; Gleitkommazahlen mit relativer Toleranz 1e-9."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return [f"{pfad}: Schlüssel {sorted(set(a) ^ set(b))}"]
        return [u for k in a for u in unterschiede(a[k], b[k], f"{pfad}.{k}")]
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{pfad}: Länge {len(a)} gegen {len(b)}"]
        return [u for i, (x, y) in enumerate(zip(a, b)) for u in unterschiede(x, y, f"{pfad}[{i}]")]
    if isinstance(a, float) or isinstance(b, float):
        return [] if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9) else [f"{pfad}: {a} gegen {b}"]
    return [] if a == b else [f"{pfad}: {a} gegen {b}"]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--prozesse", type=int, default=3)
    args = p.parse_args()
    daten = messen(max(1, args.prozesse))
    neu = text(daten)
    if args.check:
        alt = E.lade()
        abweichungen = unterschiede(alt, json.loads(neu))
        for u in abweichungen[:20]:
            print("ABWEICHUNG", u)
        print(f"GESAMT: {len(abweichungen)} Abweichungen")
        return 1 if abweichungen else 0
    ziel = E.ZAHLEN
    ziel.write_text(neu, encoding="utf-8", newline="\n")
    print(f"geschrieben: {ziel} ({len(neu) / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
