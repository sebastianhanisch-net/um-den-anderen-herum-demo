"""End-to-End über Streamlits AppTest: Start, Regler an den Grenzen, beide Familien, fester Kopf, genau drei Regler."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import uah_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_genau_die_drei_regler_stehen_in_der_seitenleiste():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS)
    assert not list(at.button)


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value == "🧭 Um den anderen herum planen"


def test_drei_experimente_und_die_abschnitte():
    at = _app()
    texte = [s.value for s in at.subheader]
    assert [t[:1] for t in texte] == ["🔬", "🔬", "🔬", "🚧"]
    assert [e.label for e in at.expander] == ["💬 In einfachen Worten", "So funktioniert Um den anderen herum planen", "📐 Mathematische Formulierung"]
    assert len(at.metric) == 3


@pytest.mark.parametrize("key,wert", [("lager_slider", 10000), ("lager_slider", 10029), ("budget_slider", 10), ("budget_slider", 100),
                                      ("verhalten_select", "P12"), ("verhalten_select", "A1"), ("verhalten_select", "A12")])
def test_regler_an_den_grenzen(key, wert):
    at = _app()
    art = at.selectbox if key == "verhalten_select" else at.slider
    art(key=key).set_value(wert).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_permalink_spiegelt_die_regler():
    at = _app()
    at.slider(key="lager_slider").set_value(10003).run(timeout=TIMEOUT)
    assert at.query_params["lager"] == ["10003"] or at.query_params["lager"] == "10003"
