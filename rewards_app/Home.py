"""Rewards Profitability System - standalone app.

    streamlit run rewards_app/Home.py --server.maxUploadSize 4000

Only the rewards strategy: segment the unprofitable reward accounts and value
the Reward Profitability Scenario Model v2's reward strategies on a
portfolio's own data (engine/rewards). The Customer Economics app (app/) is
separate and unchanged.

Loads the bundled sample when nothing else is loaded, draws the header and the
"Data loaded" strip (rewards_app/lib/theme.py, the design mock-up's layout) and
runs the selected page from the hidden navigation.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rewards_app.lib import other_systems as OS, state as S, theme as T  # noqa: E402

st.set_page_config(page_title="Profit Insight — Rewards Profitability System", page_icon="🎁", layout="wide",
                   initial_sidebar_state="collapsed")

P = Path(__file__).parent / "pages"
PAGES = [("05_Overview.py", "Overview", "overview"),
         ("10_Dashboard.py", "Scenario dashboard", "dashboard"),
         ("20_Segments.py", "Segments", "segments"),
         ("40_Customers.py", "Customer drill-down", "customers"),
         ("30_Assumptions.py", "Strategies and assumptions", "assumptions"),
         ("00_Load.py", "Analyse a new portfolio", "upload"),
         ("50_Lever_Guide.py", "Strategy guide and regulation", "guide"),
         ("60_Data.py", "Data and calibration", "data"),
         ("70_Downloads.py", "Downloads", "downloads")]
S.PAGES.update({u: st.Page(P / f, title=title, url_path=u, default=u == "overview") for f, title, u in PAGES})
page = st.navigation(list(S.PAGES.values()), position="hidden")

# The upload page must still open when there is no bundled sample to load.
if page.url_path != "upload" or S.SAMPLES[S.DEFAULT_SAMPLE].exists():
    S.require()
T.chrome(page.url_path or "overview", S.PAGES, S.data_line(), OS.SYSTEMS)
page.run()
T.footer()
