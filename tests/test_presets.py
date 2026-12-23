"""Permalink: Werte begrenzen, Unbekanntes übergehen; Standardwerte."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

import uah_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**params) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _werte(at):
    return at.slider(key="lager_slider").value, at.selectbox(key="verhalten_select").value, at.slider(key="budget_slider").value


def test_standardwerte():
    assert _werte(_app()) == (10000, "P1", 30)


def test_permalink_wird_uebernommen_und_begrenzt():
    assert _werte(_app(lager="10007", verhalten="A12", budget="50")) == (10007, "A12", 50)
    assert _werte(_app(lager="1", verhalten="Z9", budget="abc")) == (10000, "P1", 30)
    assert _werte(_app(lager="99999", budget="1")) == (10029, "P1", 10)


def test_verhalten_zerlegen():
    assert P.verhalten_zerlegen("P1") == ("P", 0)
    assert P.verhalten_zerlegen("A12") == ("A", 11)
    assert len(P.VERHALTEN) == 24
