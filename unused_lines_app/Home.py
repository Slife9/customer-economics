"""Unused Credit Line System - standalone app.

    streamlit run unused_lines_app/Home.py

The unused-line module (engine/unused_lines): who carries costly unused card
lines, what each line-management strategy is worth, and what each customer
would be offered, under the agreed working assumptions. It reads precomputed
samples only (samples/unused_lines/); the Customer Economics app (app/) is
separate and unchanged.

Draws the header and the "Data loaded" strip (unused_lines_app/lib/theme.py,
the design mock-up's layout) and runs the selected page from the hidden
navigation: the mock-up's four pages in the header, the analyst pages linked
under every page with the Analyst view switch.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unused_lines_app.lib import other_systems as OS, state as S, theme as T  # noqa: E402

st.set_page_config(page_title="Profit Insight — Unused Credit Line System", page_icon="💳", layout="wide",
                   initial_sidebar_state="collapsed")

P = Path(__file__).parent / "pages"
PAGES = [("01_Summary.py", "Executive summary", "summary"),
         ("02_Cost.py", "Where the cost sits", "cost"),
         ("03_Strategies.py", "The four strategies", "strategies"),
         ("04_Safeguards.py", "Safeguards and evidence", "safeguards"),
         ("40_What_If.py", "What-if", "whatif"),
         ("50_Lever_Guide.py", "Strategy guide", "guide"),
         ("70_Data.py", "Data and calibration", "data"),
         ("80_Technical.py", "Technical", "technical")]
S.PAGES.update({u: st.Page(P / f, title=title, url_path=u, default=u == "summary") for f, title, u in PAGES})
st.session_state.setdefault("view", S.DEFAULT_VIEW)
st.session_state.setdefault("dataset", S.DEFAULT_DATASET)
page = st.navigation(list(S.PAGES.values()), position="hidden")
T.chrome(page.url_path or "summary", S.PAGES, S.data_line(), OS.SYSTEMS)
page.run()
# The user removed the "More detail" footer from these pages, and the page
# footer from Where the cost sits (Dec 2026).
if page.url_path not in ("strategies", "cost"):
    S.more_detail()
if page.url_path != "cost":
    T.footer()
