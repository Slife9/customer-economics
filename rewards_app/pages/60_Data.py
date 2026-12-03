import sys
from html import escape
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T  # noqa: E402

S.require()
t = S.frame()
meta = st.session_state["meta"]
root = Path(st.session_state["root"])
c = S.cfg()
T.heading("Data and calibration", "Where every figure comes from, how it reconciles, and what the model cannot do.")

T.section("Where every figure comes from")
T.html(T.table_html([("What", "l"), ("Source", "l"), ("Basis", "l")], [
    ["Card P&L lines", "Engine card ledger (engine.core.ledger), trailing 12 cycles", "Measured"],
    ["Sign-up bonus", "Table26_Signup_Bonus: bonus earned in the trailing 12 cycles",
     "Measured from data; not in the engine's profit"],
    ["Spend, earn rate, bonus-category share, quasi-cash share", "Table5 purchases (cash advances excluded), "
     "Table16, Table25", "Measured"],
    ["Paid in full, revolving balance, APR, line", "Table4 account cycles", "Measured"],
    ["Non-card relationship profit, deposits", "Engine deposit and loan ledgers; Table6b", "Measured"],
    ["Credit inquiries (confirming indicator)", "Table27_Bureau_Inquiries", "Synthetic, generated"],
    ["Strategies, customer response, portfolio rates", "Reward Profitability Scenario Model v2",
     "Assumption, illustrative"],
], wrap=True, widths=["32%", "43%", "25%"]))

T.section("Reconciliation")
diff = (t["fully_loaded_profit"] + t["signup_bonus"] - t["engine_nep"]).abs().max()
if S.prebuilt(root) and not meta.get("profile"):
    where = (f"This is a <b>prepared account file</b> uploaded by you, built from "
             f"<code>{escape(str(meta.get('data_dir')))}</code>: the per-account figures, without the raw tables.")
elif S.prebuilt(root):
    where = (f"This sample is a <b>prebuilt account frame</b> (<code>{escape(root.name)}</code>): the per-account "
             f"figures, built from a generator run of the <code>{escape(str(meta.get('profile')))}</code> profile with "
             f"{meta.get('customers', 0):,} customers (seed {meta.get('seed')}). The raw tables of a 100,000-customer "
             f"book run to several GB, so they are not shipped; rebuild with "
             f"<code>python -m rewards_app.build_sample</code>.")
else:
    present = {n: (root / n).exists() for n in ["Table25_MCC_Reference.csv", "Table26_Signup_Bonus.csv",
                                                 "Table27_Bureau_Inquiries.csv", "build_manifest.json"]}
    where = "Tables present: " + ", ".join(f"{'✅' if v else '❌'} {escape(k)}" for k, v in present.items())
    if st.session_state.get("added_tables"):
        where += "<br>Computed at load: " + escape(", ".join(st.session_state["added_tables"]))
T.html(f'<div class="pi-callout">Fully loaded card profit + sign-up bonus = the engine\'s net economic profit, for '
       f"every account: largest difference <b>${diff:,.2f}</b> across {len(t):,} accounts.<br><br>{where}</div>")

T.section("Model check against the workbook")
T.html('<div class="pi-sd">Fed the workbook\'s own five segments, this system\'s model reproduces the workbook\'s Calc '
       "sheets exactly (90 values, 3 scenarios × 5 segments, largest difference $0.00; "
       "<code>audit/audit_l1_rewards_system.py</code>). Differences on this page come from the data, not the "
       "formulas.</div>")

T.section("Known limitations")
T.html('<div class="pi-sd"><ul style="margin:0;padding-left:20px">'
       "<li><b>Assumptions are illustrative.</b> No customer response has been measured on this portfolio.</li>"
       "<li><b>The ledger has no separate network / processing line</b> (the workbook charges 0.1% of spend), so that "
       "line is $0 here.</li>"
       "<li><b>Segment-level strategies.</b> Every account in a segment gets the same strategy settings, as in the "
       "workbook; results are expected values.</li>"
       "<li><b>Single-year steady state</b>: no 45-day notice lag, ramp-up or multi-year customer value.</li>"
       "<li><b>Unassigned</b> is large on this data, mainly flat-rate cash-back transactors the workbook's rules do "
       "not cover.</li>"
       "<li>The bundled <i>reward stress</i> book is a deliberately skewed synthetic portfolio built to populate every "
       "segment, not a realistic US book.</li></ul></div>")
T.html(f'<div class="pi-note">Portfolio: {escape(st.session_state["label"])} ({meta["first"]} to {meta["last"]}). '
       f'Assumptions: workbook {escape(c["_source"]["workbook"])} (sha256 {c["_source"]["workbook_sha256"][:16]}…)'
       + (", edited in this session." if S.cfg_edited() else ".") + "</div>")
