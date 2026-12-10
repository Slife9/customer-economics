import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T, group_story as G  # noqa: E402
from engine.rewards.assumptions import LEVERS, LEVER_LABELS, SCENARIOS, SEGMENTS  # noqa: E402

c = S.cfg()
T.heading("Strategies and assumptions", "The reward strategies each scenario applies, how customers are assumed to "
          "respond, and the segment thresholds. Edits apply to this session only.", legend="none")
T.links("more", [("Strategy guide and regulation", "guide"), ("Data and calibration", "data"),
                 ("Downloads", "downloads")], S.PAGES)

# Who we change and how: always the Base plan, whatever scenario is chosen
# elsewhere. Filled at the end of the page, after this run's edits below.
S.require()
story = st.container()
T.html(f'<div class="pi-note">Defaults are the Reward Profitability Scenario Model v2\'s values (illustrative '
       f'industry averages, workbook sha256 {c["_source"]["workbook_sha256"][:12]}…). Download your edits below to '
       "keep them.</div>")
S.edited_badge()

with st.container(horizontal=True):
    if st.button("Reset to workbook defaults"):
        S.reset_cfg()
        for k in [k for k in st.session_state if str(k).startswith("ed_")]:
            del st.session_state[k]
        st.rerun()
    st.download_button("Download these assumptions (JSON)", json.dumps(S.cfg(), indent=2),
                       "reward_model_assumptions_edited.json", "application/json")

labels = {s: S.seg_label(s) for s in SEGMENTS}


def seg_table(block: dict, row_labels: dict, key: str) -> None:
    """Edit a {row: {segment: value}} block in place."""
    df = pd.DataFrame({labels[s]: [block[r][s] for r in row_labels] for s in SEGMENTS},
                      index=list(row_labels.values()))
    ed = st.data_editor(df, key=key, width="stretch")
    for r, rl in row_labels.items():
        for s in SEGMENTS:
            block[r][s] = float(ed.loc[rl, labels[s]])


T.section("Strategy intensity by segment",
          "Units: earn-rate cut in fraction of spend (0.0025 = 0.25 pp); fee in dollars; all others are shares "
          "(0.2 = 20%). 0 = strategy not used. Unassigned accounts never get a reward strategy.")
scn = T.scenario_control("assumptions", SCENARIOS, S.scenario())
seg_table(c["levers"][scn], {k: LEVER_LABELS[k] for k in LEVERS}, f"ed_levers_{scn}")

T.section("Customer response (the most uncertain inputs)",
          "Calibrate with a champion / challenger test: apply each change to a random 10-20% of a segment, measure "
          "closures and spend against control for 6 months, then replace these.")
seg_table(c["behaviour"], {
    "attrition_per_10pct_value_cut": "Attrition per 10% cut in perceived reward value",
    "attrition_per_100usd_fee_increase": "Attrition per $100 of annual fee increase",
    "spend_change_per_10pct_value_cut": "Spend change per 10% value cut (retained accounts)"}, "ed_behaviour")

T.section("When each strategy pays off (planning estimates)",
          "Not workbook values. The share in year 1 (0.8 = 80%) turns each strategy's annual value into a year-1 "
          "figure; the months drive the timeline on the Strategy guide and regulation page.")
tm = c["lever_timing"]
cols = {"months_to_start": "Starts (month)", "months_to_full_value": "Full value (month)",
        "year1_share": "Year-1 share"}
tdf = pd.DataFrame({lab: [float(tm[k][f]) for k in LEVERS] for f, lab in cols.items()},
                   index=[LEVER_LABELS[k] for k in LEVERS])
ted = st.data_editor(tdf, key="ed_timing", width="stretch")
for k in LEVERS:
    for f, lab in cols.items():
        val = float(ted.loc[LEVER_LABELS[k], lab])
        tm[k][f] = min(1.0, max(0.0, val)) if f == "year1_share" else val

T.section("Portfolio-wide")
pf = c["portfolio"]
pdf = pd.DataFrame({"Value": pd.Series(pf, dtype=float)})
ped = st.data_editor(pdf, key="ed_portfolio", width="stretch")
for k in pf:
    pf[k] = float(ped.loc[k, "Value"])

T.section("Segment thresholds", "Changing a threshold re-segments every account on every page.")
th = c["thresholds"]
tdf = pd.DataFrame({"Value": pd.Series(th, dtype=float)})
ted = st.data_editor(tdf, key="ed_thresholds", width="stretch")
for k in th:
    th[k] = float(ted.loc[k, "Value"])

with story:
    t_story, _, sm_story = S.run("base")
    meta = st.session_state["meta"]
    dataset = "Reward stress book" if S.is_sample() else st.session_state["label"]
    T.section("Who we change and how", f"Base plan. {dataset}, trailing 12 months to "
              f"{T.month_label(meta['last'])}. Hover on a group for its exact figures.")
    T.html(G.table_html(G.rows(t_story, sm_story, c["levers"]["base"], c["thresholds"])))
