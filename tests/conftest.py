"""Gemeinsame Fixtures: die eingefrorene Zahlendatei und ein gebautes Testlager."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uah_evaluation as E  # noqa: E402
import uah_welt as W  # noqa: E402


@pytest.fixture(scope="session")
def daten():
    return E.lade()


@pytest.fixture(scope="session")
def lager():
    """Erstes Testlager (10000)."""
    return W.welt(10000)
