import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T, group_story as G  # noqa: E402

c = S.cfg()
T.heading("Strategies and assumptions", "Who each group of unprofitable reward cards is, why it loses money, what "
          "changes for it and what happens, under the Base plan.", legend="none")
T.links("more", [("Strategy guide and regulation", "guide"), ("Data and calibration", "data"),
                 ("Downloads", "downloads")], S.PAGES)

# Who we change and how: always the Base plan, whatever scenario is chosen elsewhere.
S.require()
t_story, _, sm_story = S.run("base")
meta = st.session_state["meta"]
dataset = "Reward stress book" if S.is_sample() else st.session_state["label"]
T.section("Who we change and how", f"Base plan. {dataset}, trailing 12 months to "
          f"{T.month_label(meta['last'])}. Hover on a group for its exact figures.")
T.html(G.table_html(G.rows(t_story, sm_story, c["levers"]["base"], c["thresholds"])))
