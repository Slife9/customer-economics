"""The bundled 100,000-customer sample: a pre-computed results bundle stored
as numbered parts (GitHub refuses single files over 100 MB), joined in memory
and loaded once per server for every session. The app opens on it, so every
page has results without a 'Try it' step."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.lib import results_bundle as RB

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
NAME = "demo_portfolio_100k_bundle.zip"
CUSTOMERS = 100_000


def parts() -> list[Path]:
    return sorted(SAMPLES.glob(f"{NAME}.part*"))


def available() -> bool:
    return bool(parts())


@st.cache_resource(show_spinner="Loading the 100,000-customer portfolio…", max_entries=1)
def _shared(key: tuple):
    """One copy for every session on this server. A bundle is read-only and no
    page mutates a result, so sessions can share it. `key` (part names and
    modification times) picks up a re-exported sample."""
    data = b"".join(p.read_bytes() for p in parts())
    return RB.load_bundle_from_bytes(data, NAME)


def load_into_session() -> None:
    """Put the shared sample into this session (as the old 'Try it' did)."""
    result, meta, _ = _shared(tuple((p.name, p.stat().st_mtime_ns) for p in parts()))
    st.session_state["result"] = result
    st.session_state["result_root"] = f"<bundle: {NAME}>"
    st.session_state["demo_label"] = f"{meta.portfolio_label} (pre-computed)"
    st.session_state["bundle_metadata"] = meta
    # The "Data loaded" strip and the footer (app/lib/theme.py).
    st.session_state["data_label"] = f"{CUSTOMERS:,}-customer synthetic demo"
    st.session_state["data_is_sample"] = True
    st.session_state.pop("gate_report", None)  # no negative control for this sample
    st.session_state.pop("control_result", None)
