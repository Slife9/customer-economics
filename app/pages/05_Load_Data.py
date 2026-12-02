"""Load data: upload another portfolio and run the engine on it, load a
pre-computed results bundle, or go back to the bundled sample. Opened from
the Levers page (it has no header link of its own)."""

from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import pipeline_runner as PR, results_bundle as RB, sample, theme as T  # noqa: E402
from engine.core.contract import DataContractViolation  # noqa: E402

# This deployment runs under one fixed leverage regime rather than letting
# each session pick one: Case A, the Supplementary Leverage Ratio (SLR),
# Category III - unused card lines ARE charged capital here, unlike under
# risk-based capital's 0% CCF or the basic Tier 1 leverage ratio (Case B),
# which doesn't charge them at all. See engine/config/
# leverage_capital_policy.case_a_slr_category_iii.json for the policy itself.
LEVERAGE_POLICY_NAME = "case_a_slr_category_iii"

T.heading("Load data", "Analyse another portfolio, load pre-computed results, or return to the "
          "bundled sample.", legend=None)


def _loaded(label: str, is_sample: bool) -> None:
    st.session_state["data_label"] = label
    st.session_state["data_is_sample"] = is_sample


c1, c2, c3 = st.columns(3)
with c1:
    with T.card("upload"):
        T.html(T.card_head("Run the analysis on a portfolio", None,
                            "A zip of the portfolio's table CSVs (e.g. generator/out/demo zipped up)."))
        demo_zip = st.file_uploader("Portfolio to analyse (.zip)", type="zip", key="demo_zip")
        run_clicked = st.button("Run analysis", type="primary", disabled=demo_zip is None)
with c2:
    with T.card("bundle"):
        T.html(T.card_head("Load pre-computed results", None,
                            "For a portfolio too large to analyse here: export one locally with "
                            "python -m engine.export_bundle, then load the bundle."))
        # The key changes after each successful load, so Streamlit drops the
        # uploaded zip (~180 MB at 100k customers) instead of holding it in memory
        # next to the result built from it for the rest of the session.
        bundle_zip = st.file_uploader("Results bundle (.zip)", type="zip",
                                      key=f"bundle_zip_{st.session_state.get('bundle_loads', 0)}")
        load_bundle_clicked = st.button("Load bundle", disabled=bundle_zip is None)
with c3:
    with T.card("sample"):
        T.html(T.card_head(f"Back to the bundled sample", None,
                            f"The {sample.CUSTOMERS:,}-customer synthetic demo, pre-computed. No "
                            "negative-control gate on this sample; see Governance & fairness."))
        sample_clicked = st.button(f"Reload the {sample.CUSTOMERS:,}-customer sample",
                                   disabled=not sample.available())

if sample_clicked:
    # The shared, pre-computed sample (one copy per server); drop any other
    # result first so two don't stack in memory.
    st.session_state.pop("result", None)
    PR._cached_pipeline.clear()
    sample.load_into_session()
    st.rerun()

if run_clicked and demo_zip is not None:
    with st.spinner("Validating data contract, building the ledger, routing strategies…"):
        try:
            result, root = PR.run_pipeline_for_upload(demo_zip, "demo", LEVERAGE_POLICY_NAME)
            st.session_state["result"] = result
            st.session_state["result_root"] = str(root)
            st.session_state["demo_label"] = demo_zip.name
            _loaded(demo_zip.name, False)
        except DataContractViolation as e:
            st.error(f"**Data contract violation — refusing to run.**\n\n{e}")
            st.stop()
    # No negative-control upload for a user-supplied portfolio - clear any
    # stale gate from a previous sample-portfolio run so the Governance page
    # doesn't show a gate that belongs to a different portfolio.
    st.session_state.pop("control_result", None)
    st.session_state.pop("gate_report", None)
    st.session_state.pop("bundle_metadata", None)
    st.rerun()

if load_bundle_clicked and bundle_zip is not None:
    with st.spinner("Validating and loading the pre-computed results bundle…"):
        # Drop this session's own reference to whatever was loaded before
        # (a live run or an earlier bundle), and clear the engine's shared
        # result cache, BEFORE building the new one - a bundle load doesn't
        # need either, and on a memory-constrained host, leaving a previous
        # multi-hundred-MB result resident while loading a new one is
        # exactly what pushes total memory over the instance's limit.
        st.session_state.pop("result", None)
        st.session_state.pop("control_result", None)
        PR._cached_pipeline.clear()
        try:
            result, bundle_meta, gate_report = RB.load_bundle_from_bytes(
                bundle_zip.getvalue(), bundle_zip.name)
            st.session_state["result"] = result
            st.session_state["result_root"] = f"<bundle: {bundle_zip.name}>"
            st.session_state["demo_label"] = f"{bundle_meta.portfolio_label} (pre-computed)"
            st.session_state["bundle_metadata"] = bundle_meta
            _loaded(f"{bundle_meta.portfolio_label} (pre-computed)", False)
            if gate_report is not None:
                st.session_state["gate_report"] = gate_report
            else:
                st.session_state.pop("gate_report", None)
        except RB.BundleValidationError as e:
            st.error(f"**Could not load this bundle — refusing to load.**\n\n{e}")
            st.stop()
    # Rerun with a fresh uploader key (see above) before rendering anything
    # heavy, so the uploaded zip is released first.
    st.session_state["bundle_loads"] = st.session_state.get("bundle_loads", 0) + 1
    st.rerun()

T.html("""<div class="pi-section">What happens when you run it</div>
<div class="pi-note" style="font-size:14px;color:#1b2540;margin-top:14px;line-height:24px">
<b>1. Data contract.</b> Every table and column is validated; anything shaped like a latent trait or a
planted defect answer key is refused, not warned about.<br>
<b>2. Economic ledger.</b> One row per account per month: interest, interchange, fees and deposit margin,
less rewards (at measured cost), funding, expected credit loss, cost to serve and cost of capital.<br>
<b>3. Customer view.</b> Rolled up across every product a customer holds, scored and banded.<br>
<b>4. Suppression.</b> Hardship, accommodation-plan and SCRA customers are removed before anything else runs.<br>
<b>5. Routing.</b> Every below-cost customer is attributed to whichever cost dominates their account, then
sent to the one strategy that addresses it.<br>
<b>6. Six strategies.</b> Each priced where the data honestly supports it, and left empty, never a fabricated
number, where it doesn't.<br>
<b>7. Governance.</b> A four-fifths fairness test on both the score and the treatment, plus (when a run is
paired with its own negative control, see engine/export_bundle.py --compare-to) the circularity gate.
</div>""")
T.footer()
