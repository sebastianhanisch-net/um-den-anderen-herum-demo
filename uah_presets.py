"""Permalink (Begrenzen) und Standardwerte der drei Regler. Es gibt keine Presets, weil der Plan keine vorsieht."""

from dataclasses import dataclass

import streamlit as st

import uah_constants as C

VERHALTEN = tuple(f"{fam}{j + 1}" for fam in C.FAMILIEN for j in range(C.MITGLIEDER))


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple = ()


SETTING_SPECS = {
    "lager_slider": SettingSpec("lager", int, C.LAGER_ERSTES, C.LAGER_ERSTES, C.LAGER_LETZTES),
    "verhalten_select": SettingSpec("verhalten", str, "P1", options=VERHALTEN),
    "budget_slider": SettingSpec("budget", int, C.BUDGET_STANDARD, C.BUDGET_MIN, C.BUDGET_MAX),
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Grenzen begrenzt; Unbekanntes wird übergangen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.options and value not in spec.options:
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def verhalten_zerlegen(code: str) -> tuple:
    """„A7“ -> ("A", 6)."""
    return code[0], int(code[1:]) - 1
