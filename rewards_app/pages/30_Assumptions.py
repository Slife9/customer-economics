import sys
from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T, group_story as G, strategy_table as ST  # noqa: E402
from rewards_app.lib.guide import (GUARDRAILS, LEVER_GUIDE, LEVER_TIMING, SEGMENT_ACTIONS, TIMELINE,  # noqa: E402
                                   TIMING_DRIVERS, TIMING_HEADLINE)
from engine.rewards import assumptions as A  # noqa: E402
from engine.rewards.assumptions import LEVERS, SCENARIOS  # noqa: E402
from engine.rewards.segments import ORDER  # noqa: E402

c = S.cfg()
T.heading("Strategies and assumptions", "Who each group of unprofitable reward cards is, why it loses money, what "
          "changes for it and what happens under the Base plan; then the nine reward strategies, when they pay off "
          "and the regulation that applies. Strategy terms are illustrative designs: adapt to your products, test "
          "against a holdout, and clear with Compliance before launch.", legend="none")

# Who we change and how: always the Base plan, whatever scenario is chosen elsewhere.
S.require()
t_story, _, sm_story = S.run("base")
meta = st.session_state["meta"]
dataset = S.dataset_name()

# Measured from the bank's own tables when the file was prepared (engine/rewards/data.py, measured_rates):
# the same three rates Customer Economics measures from the same ledger.
T.section("Rates measured from the bank's data",
          f"{dataset}. Computed from the bank's redemption, expiry and transaction tables. If any could not be "
          "measured, the engine stops rather than assume a rate.")
rates = meta.get("measured")
if rates:
    ic = rates.get("effective_interchange")
    T.kpis([
        ("Blended cost per reward point", f"${rates['cost_per_point_blended']:.4f}",
         "What the bank pays for each point redeemed, across every redemption channel", T.NAVY),
        ("Breakage, matured vintages", f"{rates['breakage_rate_matured_vintages']:.1%}",
         "Share of points never redeemed, in years old enough to have settled", T.NAVY),
        ("Effective interchange rate", f"{ic:.2%}" if ic is not None else "N/A",
         "Shop fees the bank earns per dollar of card spending", T.NAVY),
    ])
else:
    T.html('<div class="pi-callout">This data file was prepared before the measured rates were recorded, so they '
           "are not shown for it. Data loaded on the Load data page always carries them.</div>")

T.section("Who we change and how", f"Base plan. {dataset}, trailing 12 months to "
          f"{T.month_label(meta['last'])}. Hover on a group for its exact figures.")
T.html(G.table_html(G.rows(t_story, sm_story, c["levers"]["base"], c["thresholds"])))

# ---------------------------------------------------- the strategy guide and regulation
timing = S.cfg()["lever_timing"]
names = [g[0] for g in LEVER_GUIDE]  # LEVER_GUIDE is in LEVERS order

# The nine strategies in plain sentences: always the Base plan, like the table above.
base_values, base_year1 = S.lever_values("base")
T.section("The nine reward strategies", f"Base plan. {dataset}. Hover on a strategy for its exact figures.")
T.html(ST.table_html(ST.rows(base_values, base_year1, c["levers"]["base"],
                             {scn: A.levers_for(c, scn) for scn in SCENARIOS}, timing)))

# ---------------------------------------------------- timing
T.section("When each strategy pays off")
T.html(f'<div class="pi-callout"><b>{escape(TIMING_HEADLINE)}</b></div>')
S.edited_badge()
scn = T.scenario_control("guide", SCENARIOS, S.scenario())
annual, year1 = (v.sum(axis=1) for v in S.lever_values(scn))
A, Y1 = annual.sum(), year1.sum()
T.kpis([
    (f"Full annual value, {scn.capitalize()}", T.short(A, plus=True),
     "Change in card profit once every strategy is fully in place", T.NAVY),
    ("Year 1: first 12 months after launch", T.short(Y1, plus=True),
     f"{Y1 / A:.0%} of the annual value" if A > 0 else "", T.BLUE),
    ("Not yet earned in year 1", T.short(A - Y1), "Arrives from year 2, as fees and balance offers mature", T.ORANGE),
])

T.html(T.table_html(
    [("Strategy", "l"), ("Starts earning", "l"), ("Full annual value", "l"), ("Share in year 1", "r"),
     (f"Annual value ({scn.capitalize()})", "r"), ("Year 1", "r")],
    [[n, s_, f, f"{timing[k]['year1_share']:.0%}", T.short(annual[k], plus=True) if annual[k] else "not used",
      T.short(year1[k], plus=True) if annual[k] else "not used"]
     for n, (s_, f), k in zip(names, LEVER_TIMING, LEVERS)], wrap=True,
    widths=["17%", "33%", "20%", "9%", "11%", "10%"])
       + '<div class="pi-note" style="margin-top:14px">The year-1 share is a planning estimate, not a rule: a strategy '
         "worth $1M a year may deliver only part of that in its first year. Each strategy's annual value is its share "
         "of the scenario's total change in card profit (what it adds on top of the others, averaged over every order "
         "they could be switched on in), so the nine add up exactly to the scenario total. Timings and shares are "
         "planning estimates kept in the model's assumptions file.</div>")

used = [k for k in annual.sort_values(ascending=False).index if annual[k]]
c1, c2 = st.columns(2, gap="small")
with T.card("annual", c1):
    T.html(T.card_head(f"Annual value vs. year 1, by strategy, {scn.capitalize()}", "diagnostic")
           + T.legend_row([("Full annual value", T.NAVY), ("Year 1", T.BLUE_LIGHT)])
           + T.pair_bars_html([(names[LEVERS.index(k)], max(annual[k], 0), max(year1[k], 0)) for k in used],
                              (T.NAVY, T.BLUE_LIGHT), lambda v: T.short(v, plus=True)))
with T.card("timeline", c2):
    T.html(T.card_head("Timeline: months after launch", "diagnostic")
           + T.legend_row([("Ramping up", T.BLUE_LIGHT), ("Full annual value", T.NAVY)]))
    end = 24
    start = [timing[k]["months_to_start"] for k in LEVERS]
    full = [timing[k]["months_to_full_value"] for k in LEVERS]
    fig = go.Figure()
    fig.add_bar(y=names, base=start, x=[f - s for s, f in zip(start, full)], orientation="h",
                marker_color=T.BLUE_LIGHT, hovertemplate="%{y}: starts month %{base}<extra></extra>")
    fig.add_bar(y=names, base=full, x=[end - f for f in full], orientation="h", marker_color=T.NAVY,
                text=[f"{timing[k]['year1_share']:.0%} in year 1" for k in LEVERS], textposition="inside",
                insidetextanchor="end", textfont=dict(color="white", size=T.fs(11)),
                hovertemplate="%{y}: full value from month %{base}<extra></extra>")
    fig.add_vline(x=12, line_color=T.BURNT, line_dash="dash", annotation_text="end of year 1",
                  annotation_position="top", annotation_font=dict(color=T.BURNT, size=T.fs(11)))
    T.plotly_layout(fig, 400, barmode="overlay", bargap=0.35, top=24)
    fig.update_xaxes(range=[0, end], dtick=3, title=dict(text="Month", font=dict(size=T.fs(12))))
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(size=T.fs(12), color=T.INK))
    T.chart(fig)

T.html('<div class="pi-kpis" style="grid-template-columns:repeat(4,minmax(0,1fr))">' + "".join(
    f'<div class="pi-kpi"><div class="l">{escape(when)}</div><div class="n" style="font-size:14px;color:{T.INK}">'
    f'{escape(what)}</div></div>' for when, what in TIMELINE) + "</div>")

T.html('<div class="pi-card-title">What drives the timing</div>')
T.html(T.table_html([("Rule or factor", "l"), ("Effect on timing", "l")], [list(r) for r in TIMING_DRIVERS], wrap=True,
                    widths=["28%", "72%"]))

# ---------------------------------------------------- segments, model, regulation
T.section("What to do, by segment")
for seg in ORDER + ["unassigned"]:
    g = SEGMENT_ACTIONS[seg]
    with st.expander(S.seg_label(seg)):
        T.html(f'<div class="pi-sd"><b>Who:</b> {escape(g["why"])}<ul>'
               + "".join(f"<li>{escape(a)}</li>" for a in g["actions"])
               + f'</ul><b>Watch-out:</b> {escape(g["watch"])}</div>')

T.section("How the model works")
T.html('<div class="pi-callout"><ul style="margin:0;padding-left:20px">'
       "<li><b>Perceived reward value cut</b> = 1 − (new earn / old earn) × (1 − excluded spend) × (1 − cap effect) "
       "× (1 − steering × pass-through). Merchant-funded offers don't reduce perceived value.</li>"
       "<li><b>Leave probability</b> = min(cap, multiplier × [cut / 10% × attrition sensitivity + fee increase / $100 "
       "× fee sensitivity]).</li>"
       "<li>Retained accounts' <b>spend</b> changes by cut / 10% × spend sensitivity. Migrated accounts earn "
       "non-rewards interchange on reduced spend and have their own product-change attrition.</li>"
       "<li><b>Fixed cost is held constant</b>: closing an account removes only its variable cost.</li>"
       "<li>Non-card relationship profit is lost when an account leaves.</li>"
       "<li>Every scenario figure is a <b>full annual value</b> (run-rate). <b>Year 1</b> = each strategy's annual "
       "value × its year-1 share.</li></ul></div>")

T.section("Regulatory guardrails (US)")
T.html('<div class="pi-callout"><ul style="margin:0;padding-left:20px">'
       + "".join(f"<li>{escape(g)}</li>" for g in GUARDRAILS) + "</ul></div>")
