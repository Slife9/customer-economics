"""ProfitInsight Customer Economics System - app entrypoint.

    streamlit run app/Home.py

Builds the sidebar (view switch, links to the other ProfitInsight systems)
and the navigation (app/lib/nav.py), loads the bundled 100,000-customer
sample into the session when nothing else is loaded (app/lib/sample.py), and
runs the selected page. The landing page itself is app/pages/00_Landing.py.
The file name is kept as the entrypoint because render.yaml's startCommand
and the docs launch it.
"""
from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.lib import nav, other_systems as OS, sample  # noqa: E402

st.set_page_config(page_title="ProfitInsight — Customer Economics System",
                   page_icon="💳", layout="wide")
st.session_state.setdefault("view", "executive")
with st.sidebar:
    st.radio("View", list(nav.VIEWS), key="view", format_func=nav.VIEWS.get, horizontal=True,
             help="Executive: the four summary pages. Analyst: every lever page, downloads, the "
                  "playbook and the upload controls.")
OS.sidebar()
if "result" not in st.session_state and sample.available():
    sample.load_into_session()
st.navigation(nav.sections()).run()
