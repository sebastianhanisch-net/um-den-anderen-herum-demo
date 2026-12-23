"""Der Rechenkern ist aus `planen-neben-anderen-planung/kern` unverändert kopiert; die Prüfsummen (SHA-256 nach Zeilenende-Angleichung) stehen hier,
weil die CI den Planungsordner nicht kennt. Liegt er daneben, wird zusätzlich Zeichen für Zeichen verglichen."""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KERN = ROOT.parent / "planen-neben-anderen-planung" / "kern"
SUMMEN = {
    "pm_rng.py": "76eb2bca74ed0acf557f780937f4f2bf8b07178ec9a36f6b27da0f28e8cdd186",
    "pm_welt.py": "008e066fd18ea507e009cc6757963b203997607da50aa9d2c8b0de5f56a06eb1",
    "pn_fremd.py": "185967c398fc119761765c627c0545ef25e2d201b8d4900fdf1331ff488fc960",
    "pn_agenten.py": "afe67aefabec1b397d7e75a935afb97cfb79d050499f728d7d0c6dcee1579643",
}


def _text(pfad: Path) -> bytes:
    return pfad.read_bytes().replace(b"\r\n", b"\n")


@pytest.mark.parametrize("name", sorted(SUMMEN))
def test_pruefsumme(name):
    assert hashlib.sha256(_text(ROOT / name)).hexdigest() == SUMMEN[name]


@pytest.mark.parametrize("name", sorted(SUMMEN))
def test_gleich_dem_planungsordner(name):
    if not (KERN / name).exists():
        pytest.skip("Planungsordner nicht vorhanden (CI)")
    assert _text(ROOT / name) == _text(KERN / name)
