"""Fester Kopf: der Hintergrund folgt dem Design."""

from uah_layout import HINTERGRUND_DUNKEL, HINTERGRUND_HELL, kopf_css


def test_hintergrund_folgt_dem_design():
    assert HINTERGRUND_HELL in kopf_css(False) and HINTERGRUND_DUNKEL in kopf_css(True)
    assert "__HINTERGRUND__" not in kopf_css(False) + kopf_css(True)
