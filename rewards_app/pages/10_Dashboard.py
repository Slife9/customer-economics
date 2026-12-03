"""Scenario dashboard: the design mock-up's second page."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T  # noqa: E402
from engine.rewards.assumptions import SCENARIOS  # noqa: E402

S.require()
T.heading("Scenario dashboard", "Compare the three strategy scenarios on the accounts that lose money today.")
S.edited_badge()

with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    scn = T.scenario_control("dashboard", SCENARIOS, S.scenario())
    T.html('<span class="pi-note" style="font-size:13px">Sets the scenario for the segment detail on this page</span>',
           width="content")

results = {s: S.run(s) for s in SCENARIOS}
t = results["base"][0]
sel = results[scn][2].loc["total"]
T.kpis([
    (f"Change in fully loaded card profit, {scn.capitalize()}", T.short(sel.change_fully_loaded_profit, plus=True),
     "Full annual value once every strategy is in place", T.NAVY),
    ("Accounts lost", f"{sel.accounts_lost:,.0f}", f"{sel.attrition_rate:.1%} of the screened accounts", T.ORANGE),
    ("Reward cost as % of revenue", T.pct(sel.post_reward_share_of_revenue),
     f"Down from {T.pct(sel.baseline_reward_share_of_revenue)} (rewards only, sign-up bonuses excluded)", T.BLUE),
])

# ---------------------------------------------------- all scenarios
last = T.month_label(st.session_state["meta"]["last"])
T.section("Scenario comparison",
          f"All screened (unprofitable) reward accounts, annual, trailing 12 cycles to {last}. Baseline is measured; "
          "scenario columns apply the strategies and response assumptions at full annual value. Year 1 phases each "
          "strategy in by its year-1 share.")
base = results["base"][2].loc["total"]
cols = {s: results[s][2].loc["total"] for s in SCENARIOS}
year1 = {s: S.lever_values(s, t=results[s][0])[1].values.sum() for s in SCENARIOS}
money, count = T.money_cell, (lambda v: "" if T.is_na(v) else f"{v:,.0f}")
rows = [
    ("Contribution (variable)", base.baseline_contribution, lambda x, s: x.post_contribution, money),
    ("Fully loaded card profit", base.baseline_fully_loaded_profit, lambda x, s: x.post_fully_loaded_profit, money),
    ("Fully loaded profit per account", base.baseline_profit_per_account, lambda x, s: x.post_profit_per_account, money),
    ("Year 1 change in card profit", None, lambda x, s: year1[s], money),
    ("Change in fully loaded card profit", None, lambda x, s: x.change_fully_loaded_profit, money),
    ("Change in relationship-adjusted profit", None, lambda x, s: x.change_relationship_adjusted_profit, money),
    ("Relationship-adjusted profit", base.baseline_relationship_adjusted_profit,
     lambda x, s: x.post_relationship_adjusted_profit, money),
    ("Total revenue", base.baseline_revenue, lambda x, s: x.post_revenue, money),
    ("Reward cost", base.baseline_reward_cost, lambda x, s: x.post_reward_cost, money),
    ("Sign-up bonus cost", base.baseline_signup_bonus, lambda x, s: x.post_signup_bonus, money),
    ("Reward cost as % of revenue", base.baseline_reward_share_of_revenue, lambda x, s: x.post_reward_share_of_revenue,
     T.pct),
    ("Accounts", base.accounts, lambda x, s: x.accounts - x.accounts_lost, count),
    ("Account attrition", None, lambda x, s: x.attrition_rate, T.pct),
    ("Accounts lost", None, lambda x, s: x.accounts_lost, count),
]
body = [[name, fmt(b) if b is not None else ""] + [fmt(f(cols[s], s)) for s in SCENARIOS] for name, b, f, fmt in rows]
T.html('<div class="pi-legend">' + T.pill("measured") + '<span>Baseline column</span>' + T.pill("diagnostic")
       + '<span>Scenario columns</span></div>')
T.html(T.table_html([("", "l"), ("Baseline (measured)", "r")]
                    + [(f"{s.capitalize()} (selected)" if s == scn else s.capitalize(), "r") for s in SCENARIOS],
                    body, on=2 + SCENARIOS.index(scn), widths=["38%", "19%", "14%", "16%", "13%"]))

# ---------------------------------------------------- selected scenario by segment
sm = results[scn][2]
s_ = t[t["screened"]]
order = S.seg_order(s_)
T.section(f"{scn.capitalize()} scenario by segment")
left, right = st.columns([840, 498], gap="small")
seg_rows = []
for k in order + ["total"]:
    x = sm.loc[k]
    seg_rows.append(["Total" if k == "total" else S.seg_label(k), f"{x.accounts:,.0f}",
                     money(x.baseline_fully_loaded_profit), money(x.post_fully_loaded_profit),
                     money(x.change_fully_loaded_profit, plus=True)])
T.html(T.table_html([("Segment", "l"), ("Accounts", "r"), ("Baseline card profit", "r"),
                     (f"After, {scn.capitalize()}", "r"), ("Change", "r")], seg_rows, total=True, tight=True)
       + '<div class="pi-note" style="margin-top:14px">Unassigned accounts get no reward strategy; they are routed to '
         "credit or operations strategies. Their baseline is shown so the total reconciles.</div>", where=left)
with T.card("segchange", right):
    ch = sm.loc[order, "change_fully_loaded_profit"]
    T.html(T.card_head(f"Change in card profit by segment, {scn.capitalize()}", "diagnostic", "A year, fully loaded")
           + T.bars_html([(S.seg_label(k), a, f"<b>{T.short(a, plus=True)}</b>", T.SEGMENT_COLOURS[k])
                          for k, a in ch.items()], label_px=172, value_px=84))

# ---------------------------------------------------- stress test
T.section("Stress test: customers more reactive than assumed",
          "Guidance: re-run at 1.5× before approval, and proceed only if the scenario still improves profit.")
stress = {m: S.run(scn, multiplier=m)[2].loc["total"] for m in (1.0, 1.5, 2.0)}
left, right = st.columns([868, 471], gap="small")
T.html(T.table_html([("Customer response", "l"), ("Change in card profit", "r"),
                     ("Change in relationship-adjusted profit", "r"), ("Attrition", "r")],
                    [[f"{m:.1f}×" + (" (as assumed)" if m == 1.0 else ""),
                      money(x.change_fully_loaded_profit, plus=True), money(x.change_relationship_adjusted_profit, plus=True),
                      T.pct(x.attrition_rate)] for m, x in stress.items()],
                    widths=["24%", "24%", "40%", "12%"]), where=left)
x15, x2 = stress[1.5], stress[2.0]
if x15.change_fully_loaded_profit > 0:
    verdict = ("<b>Passes the 1.5× test.</b> " + (
        f"Even if customers react twice as strongly as assumed, the {scn.capitalize()} scenario still adds "
        f"<b>{T.short(x2.change_fully_loaded_profit)}</b> a year, with attrition rising to {T.pct(x2.attrition_rate)}."
        if x2.change_fully_loaded_profit > 0 else
        f"At twice the assumed response it no longer improves profit ({T.short(x2.change_fully_loaded_profit)} a "
        f"year), so watch attrition closely in the pilot."))
else:
    verdict = (f"<b>Fails the 1.5× test.</b> If customers react 1.5 times as strongly as assumed, the "
               f"{scn.capitalize()} scenario changes card profit by <b>{T.short(x15.change_fully_loaded_profit)}</b> "
               f"a year. Do not proceed without revising the strategies.")
T.html(f'<div class="pi-callout">{verdict}</div>', where=right)
