"""ML Credit Limit Recommendation - CES's first real machine-learning
diagnostic. See engine/ml/MODEL_CARD.md for the full model card: training
data, target definitions, anti-leakage measures, and what this explicitly
does not claim.

Forecasts (risk of 30+ DPD, 3-month spend, 3-month peak balance) come from
a model trained OFFLINE on this repo's own generator output and committed
to the repo (engine/ml/artifacts/) - never retrained here. A hand-written
rules engine (engine/ml/decisions.py) turns those forecasts into an action
and a recommended limit; the model never sets a dollar figure itself.

Kept separate from L2 (which already does credit-line INCREASE/DECREASE via
pure rules, no ML) and from NEP/CEV, same discipline as every other
diagnostic in this app. Suppressed customers (hardship/accommodation/SCRA)
are already excluded from result["customer_view"] by the time this page
reads it - engine/run.py merges the ml_* columns in BEFORE suppression
runs, so this page needs no suppression logic of its own, exactly like the
liquidity section (both now tabs of the L2 page).
"""
from __future__ import annotations
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from app.lib import charts as C
from app.lib import lever_ui as UI


def render(result: dict):
    cv = result["customer_view"]

    if not result.get("ml_available"):
        st.info("No trained model bundle found. Train one with "
               "`python -m engine.ml.train_credit_limit_model`, then rerun the analysis - "
               "nothing else needs to change.")
        return

    if "ml_action" not in cv.columns or cv["ml_action"].isna().all():
        st.info("This portfolio has no card accounts the model could score. This page will "
               "populate automatically once that data is present.")
        return

    evidence_path = Path(__file__).resolve().parents[3] / "engine" / "ml" / "artifacts" / "model_evidence.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.exists() else {}

    ml_policy = result.get("ml_policy", {})
    ml_warnings = result.get("ml_policy_warnings", [])

    banner_bits = []
    if evidence:
        banner_bits.append(f"trained {evidence.get('trained_at_utc', '?')[:10]}")
        banner_bits.append(f"bundle `{evidence.get('bundle_sha256', '?')[:12]}…`")
        deployed = {k: v.get("deployed", "?") for k, v in evidence.get("targets", {}).items()}
        banner_bits.append("deployed: " + ", ".join(f"{k}={v}" for k, v in deployed.items()))
    st.info("**Trained on simulated data — not evidence of real-world accuracy.** "
           + (" · ".join(banner_bits) if banner_bits else ""))

    if ml_warnings:
        with st.expander(f"⚠️ {len(ml_warnings)} policy warning(s)", expanded=False):
            for w in ml_warnings:
                st.caption(f"- {w}")

    has_ml = cv["ml_action"].notna()
    actionable = cv["ml_action"].isin(["INCREASE", "DECREASE_UNUSED_EXPOSURE", "FREEZE_NO_INCREASE"])

    st.subheader("Portfolio summary")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Customers scored", f"{int(has_ml.sum()):,}")
    m2.metric("Actionable recommendations", f"{int(actionable.sum()):,}",
             help="INCREASE, DECREASE_UNUSED_EXPOSURE, or FREEZE_NO_INCREASE — the three actions "
                 "that actually change what a customer experiences.")
    m3.metric("Sent to manual review", f"{int((cv['ml_action'] == 'MANUAL_REVIEW').sum()):,}")
    m4.metric("Risk-adjusted value proxy (3mo)", f"${cv.loc[has_ml, 'ml_risk_adjusted_value_proxy'].sum():,.0f}",
             help="Interchange + released capacity − expected loss. See the caption below the money "
                 "figures table — this total is NOT a profit forecast.")

    i1, i2 = st.columns(2)
    increase_grp = cv[cv["ml_action"] == "INCREASE"]
    decrease_grp = cv[cv["ml_action"] == "DECREASE_UNUSED_EXPOSURE"]
    increase_total = (increase_grp["ml_recommended_limit"] - increase_grp["current_limit"]).sum()
    decrease_total = (decrease_grp["ml_recommended_limit"] - decrease_grp["current_limit"]).sum()
    i1.metric("📈 Customers to increase", f"{len(increase_grp):,}",
             f"+${increase_total:,.0f} total added capacity", delta_color="off",
             help="Count of accounts flagged INCREASE, and the sum of ml_recommended_limit minus "
                 "current_limit across all of them — how much credit line this recommends adding, "
                 "not just the direction.")
    i2.metric("📉 Customers to decrease", f"{len(decrease_grp):,}",
             f"-${abs(decrease_total):,.0f} total removed capacity", delta_color="off",
             help="Count of accounts flagged DECREASE_UNUSED_EXPOSURE, and the sum of "
                 "ml_recommended_limit minus current_limit across all of them — how much credit "
                 "line this recommends trimming, not just the direction.")

    st.divider()
    st.plotly_chart(C.ml_action_distribution_chart(cv), width="stretch")

    st.plotly_chart(C.ml_change_magnitude_chart(cv), width="stretch")
    st.caption("Banded by the percentage change **actually delivered** "
              "(`ml_recommended_limit` vs. `current_limit`), not the policy's nominal "
              "small/moderate/large band — the amount offered can be capped below that "
              "nominal band by the product's own maximum limit, the absolute dollar "
              "ceiling, or (for increases) the demand-based floor. Decrease magnitude "
              "is capped at 25% of the current limit by policy; increase magnitude has "
              "no symmetric cap, so a handful of accounts can land well past 20%.")

    n_deferred = int(cv.loc[has_ml, "ml_pilot_cap_deferred"].sum()) if "ml_pilot_cap_deferred" in cv.columns else 0
    if n_deferred:
        st.caption(f"**{n_deferred} customers** qualified for a reduction but were held back by the "
                  f"portfolio pilot cap (safest {ml_policy.get('maximum_reduction_share_per_review', 0.05):.0%} "
                  f"of the book per review cycle, prioritized by lowest need) — "
                  f"reason code `REDUCTION_CANDIDATE_OUTSIDE_PILOT_CAP`.")

    st.divider()
    st.subheader("Strategy breakdown — probable revenue effect by action")
    st.caption("What adopting each recommendation actually does, and the measured dollar effect of taking "
              "that specific action on that specific group — not a portfolio-wide snapshot.")

    STRATEGIES = {
        "INCREASE": {
            "icon": "📈",
            "definition": "Raise the limit for customers with low predicted risk AND strong forecast "
                         "demand — sized to land at a target utilization, not a blanket percentage, and "
                         "capped by four simultaneous ceilings (band %, absolute $, product max, demand).",
            "trigger": "risk ≤ 8% · not under stress · pressure score ≥ 38 · forecast 3-month spend ≥ 70% of current limit",
        },
        "DECREASE_UNUSED_EXPOSURE": {
            "icon": "📉",
            "definition": "Trim the limit on accounts with very low utilization, flawless payment history, "
                         "and no sign of ramping up — floored by four measures of actual need, capped at a "
                         "25% cut per review, and limited to the safest 5% of the book per review cycle.",
            "trigger": "12+ months on file · avg utilization ≤5%, peak ≤15% · zero missed/late payments · risk ≤ 8%",
        },
        "FREEZE_NO_INCREASE": {
            "icon": "🧊",
            "definition": "Stop any further credit-line growth — the existing limit is left exactly as is, "
                         "but no increase will be considered until behavior improves. The most common "
                         "preventative action for emerging risk, not a punitive one.",
            "trigger": "risk ≥ 18%, OR severe stress (e.g. maxed out + minimum-only payments), OR currently delinquent",
        },
    }

    has_freeze = False
    for action, meta in STRATEGIES.items():
        grp = cv[cv["ml_action"] == action]
        if not len(grp):
            continue
        if action == "FREEZE_NO_INCREASE":
            has_freeze = True
        with st.container(border=True):
            st.markdown(f"#### {meta['icon']} {action.replace('_', ' ').title()} — {len(grp):,} customers")
            st.caption(meta["definition"])
            st.caption(f"**Trigger:** {meta['trigger']}")
            k1, k2, k3, k4 = st.columns(4)
            change = grp["ml_recommended_limit"] - grp["current_limit"]
            k1.metric("Avg limit change", f"${change.mean():,.0f}")
            k2.metric("Total limit change", f"${change.sum():,.0f}")
            k3.metric("Expected 3mo interchange", f"${grp['ml_expected_3m_interchange_proxy'].sum():,.0f}",
                     help="Forecast spend × interchange rate — independent of the limit change itself in "
                         "this version (see caveat below the table).")
            delta = grp["ml_expected_loss_delta_proxy"].sum()
            k4.metric("Expected loss: avoided (−) / taken on (+)", f"${delta:,.0f}",
                     help="The MARGINAL change in expected loss this specific action causes, versus "
                         "leaving the limit untouched — not the absolute post-action figure.")

    if has_freeze:
        st.caption("**Why FREEZE shows $0 above:** the limit itself doesn't change on a freeze, so there's "
                  "nothing to compare against — its real value is preventative (stopping a risky account "
                  "from growing further), which this before/after snapshot can't capture by itself.")
    st.caption("**Caveat on interchange:** the spend forecast is a pure behavioral projection in this "
              "version — it does not yet model whether an INCREASE unlocks spend beyond what the customer "
              "would have done anyway. The revenue shown for INCREASE is a conservative floor, not an "
              "upside case; a future version could model incremental spend response directly.")

    st.divider()
    st.subheader("Credit line management vs. ML — do the two recommendation engines agree?")
    st.caption("Credit line management (this page's Overview tab) decides credit-line changes from pure rules "
              "on observed trailing-12m behavior. This page decides from a trained model's forecasts. They are "
              "two independent engines over the same strategy surface — agreement is a sanity check, "
              "not a requirement.")
    l2_worklist = result["worklists"].get("L2")
    if l2_worklist is not None and len(l2_worklist):
        l2_actions = l2_worklist[["Masked Customer Number", "action"]].rename(
            columns={"action": "Credit line management action"})
        compare = cv.loc[has_ml, ["Masked Customer Number", "ml_action"]].merge(
            l2_actions, on="Masked Customer Number", how="left")
        compare["Credit line management action"] = compare["Credit line management action"].fillna(
            "No credit line management action")
        cross = pd.crosstab(compare["ml_action"], compare["Credit line management action"])
        st.dataframe(cross, width="stretch")
    else:
        st.caption("No credit line management worklist available this run.")

    st.divider()
    st.subheader("Fairness (ML treatment)")
    st.caption("The four-fifths test on who receives an actionable ML recommendation now lives on the **Governance & Fairness** page, next to the score and strategy-treatment tests.")
    UI.page_link("pages/30_Governance_and_Fairness.py", label="Open ML treatment fairness", icon="🛡️")

    st.divider()
    st.subheader("Portfolio-wide money figures (diagnostic — see the caveat before reading the total)")
    mm1, mm2, mm3, mm4 = st.columns(4)
    mm1.metric("Expected 3mo interchange", f"${cv.loc[has_ml, 'ml_expected_3m_interchange_proxy'].sum():,.0f}")
    mm2.metric("Expected loss (post-action, unconditional)",
              f"${cv.loc[has_ml, 'ml_expected_loss_proxy'].sum():,.0f}",
              help="The absolute snapshot after every action is applied — most of this loss exists "
                  "regardless of what we do, and is NOT the effect of adopting these recommendations.")
    mm3.metric("Expected loss: net marginal effect",
              f"${cv.loc[has_ml, 'ml_expected_loss_delta_proxy'].sum():,.0f}",
              help="The sum of every action's OWN before/after delta — this is the actual, isolated "
                  "effect of adopting all the recommendations on this page, nothing else blended in.")
    mm4.metric("Released capacity value (3mo)", f"${cv.loc[has_ml, 'ml_released_capacity_value_proxy_3m'].sum():,.0f}")
    st.caption("**Two different expected-loss numbers, on purpose:** the post-action figure is what the "
              "book looks like after every action — most of that loss already exists today and isn't "
              "caused by anything on this page. The **net marginal effect** is the one that actually "
              "answers \"what does adopting these recommendations change\" — it's the figure used in the "
              "strategy breakdown above, summed across every action. Interchange and released capacity are "
              "legitimately comparable revenue-like figures; neither should be summed against the absolute "
              "expected-loss snapshot, only against the marginal delta — comparing this total between two "
              "policy configurations is valid, reading any single version as a profit forecast is not.")

    st.divider()
    st.subheader("Customer-level detail")
    f1, f2 = st.columns(2)
    action_opts = f1.multiselect("Action", C.ML_ACTION_ORDER)
    risk_opts = f2.multiselect("Risk category", ["Low", "Moderate", "High", "Unavailable"])

    filtered = cv[has_ml].copy()
    if action_opts:
        filtered = filtered[filtered["ml_action"].isin(action_opts)]
    if risk_opts:
        filtered = filtered[filtered["ml_risk_category"].isin(risk_opts)]

    st.caption(f"Showing {len(filtered):,} of {int(has_ml.sum()):,} scored customers")
    # Degree of change is only a meaningful concept for the two actions that
    # actually move the limit - MAINTAIN (and every other non-action) always
    # means "no change", even on the rare account whose current_limit sits
    # below its product's configured minimum and so gets nudged by the
    # engine's own min/max clip. Leaving it blank there instead of showing a
    # number the action itself denies changing is the honest choice.
    changes_limit = filtered["ml_action"].isin(["INCREASE", "DECREASE_UNUSED_EXPOSURE"])
    pct = pd.Series(pd.NA, index=filtered.index, dtype="object")
    pct[changes_limit] = (
        (filtered.loc[changes_limit, "ml_recommended_limit"]
        - filtered.loc[changes_limit, "current_limit"])
        / filtered.loc[changes_limit, "current_limit"].replace(0, pd.NA))
    filtered["degree of change (%)"] = pct.map(lambda v: f"{v:+.1%}" if pd.notna(v) else "—")
    show_cols = ["Masked Customer Number", "current_limit", "ml_action", "ml_primary_reason",
                "ml_recommended_limit", "degree of change (%)", "ml_expected_3m_interchange_proxy",
                "ml_expected_loss_delta_proxy", "predicted_risk_probability", "ml_risk_category",
                "ml_pressure_score", "ml_confidence"]
    show_cols = [c for c in show_cols if c in filtered.columns]
    st.dataframe(filtered[show_cols].sort_values("ml_pressure_score", ascending=False),
                width="stretch", height=420)

    with st.expander("Model card and training evidence"):
        model_card_path = Path(__file__).resolve().parents[3] / "engine" / "ml" / "MODEL_CARD.md"
        if model_card_path.exists():
            st.markdown(model_card_path.read_text(encoding="utf-8"))


def render_fairness(result: dict):
    """Moved from the ML Credit Limit page to Governance & Fairness."""
    st.subheader("Fairness of the ML credit-limit recommendations")
    ml_fairness = result.get("ml_fairness")
    if ml_fairness:
        st.caption(ml_fairness["proxy_method"])
        tf = ml_fairness["treatment_fairness"]
        if len(tf):
            st.dataframe(
                tf.rename(columns={"group": "Metro", "n": "N", "selection_rate": "Selection rate",
                                   "ratio_to_population": "Ratio to population", "passes": "Passes 4/5ths"})
                .style.format({"Selection rate": "{:.1%}", "Ratio to population": "{:.2f}"}),
                width="stretch", height=240)
            if ml_fairness["treatment_any_failure"]:
                st.warning("At least one geography group fails the four-fifths threshold on who "
                          "receives an actionable ML recommendation. See the score and "
                          "treatment fairness sections above for the methodology "
                          "and its stated BISG limitation.")
        else:
            st.caption("No group had enough customers (≥30) to test.")
    else:
        st.caption("Fairness check unavailable this run.")
