import json
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T  # noqa: E402
from engine.rewards.assumptions import SCENARIOS  # noqa: E402

S.require()
T.heading("Downloads", "The results behind these pages, for the scenario chosen below.", legend="none")
S.edited_badge()
scn = T.scenario_control("downloads", SCENARIOS, S.scenario())
t, post, sm = S.run(scn)

acct = t[t["screened"]][["customer", "segment", "program", "spend", "revenue", "reward", "signup_bonus",
                          "fully_loaded_profit", "noncard_profit"]].join(
    post[["perceived_value_cut", "attrition", "spend_change", "fully_loaded_profit",
          "relationship_adjusted_profit"]].rename(columns=lambda c: f"{scn}_{c}"))
acct.index.name = "Masked Account Number"

with T.card("files"):
    st.download_button(f"Account-level results, {scn.capitalize()} (CSV)", acct.to_csv(),
                       f"l1_rewards_accounts_{scn}.csv", "text/csv")
    T.html('<div class="pi-note">One row per screened account: segment, measured trailing-12-month P&amp;L, and the '
           "scenario's expected leave probability, spend change and post-change profit.</div>")
    st.download_button(f"Segment summary, {scn.capitalize()} (CSV)", sm.to_csv(), f"l1_rewards_segments_{scn}.csv",
                       "text/csv")
    st.download_button("Assumptions in use (JSON)", json.dumps(S.cfg(), indent=2),
                       "reward_model_assumptions_in_use.json", "application/json")
S.caveat()
