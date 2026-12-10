"""ProfitInsight Customer Economics System - app entrypoint.

    streamlit run app/Home.py

Loads the bundled 100,000-customer sample into the session when nothing else
is loaded (app/lib/sample.py), draws the header and the "Data loaded" strip
(app/lib/theme.py, the design mock-up's layout), and runs the selected page
from the hidden navigation (app/lib/nav.py). The default page is the front
door to the three systems (app/pages/01_Systems.py), which needs neither the
sample nor the header; the Executive summary is app/pages/00_Landing.py
(/executive-summary). The file name is kept as the entrypoint because
render.yaml's startCommand and the docs launch it.
"""
from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.lib import nav, other_systems as OS, sample, theme as T  # noqa: E402

st.set_page_config(page_title="Profit Insight — Customer Economics System",
                   page_icon="💳", layout="wide", initial_sidebar_state="collapsed")
registry = nav.pages()
page = st.navigation(list(registry.values()), position="hidden")
current = next((path for path, p in registry.items() if p is page or p.url_path == page.url_path), nav.SYSTEMS)
if current == nav.SYSTEMS:  # the front door draws its own header and needs no data
    page.run()
    st.stop()
if "result" not in st.session_state and sample.available():
    sample.load_into_session()
T.chrome(nav.header_page(current), OS.SYSTEMS)
page.run()
