"""Customer drill-down: the worklist and one account's screen, segment rules,
P&L before and after, and the recommended actions (no mock-up page of its
own; built from the mock-up's parts)."""
import sys
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T  # noqa: E402
from rewards_app.lib.guide import SEGMENT_ACTIONS  # noqa: E402
from engine.rewards import segments as SG  # noqa: E402
from engine.rewards.assumptions import SCENARIOS  # noqa: E402

S.require()
T.heading("Customer drill-down", "Find an account: why it is in scope, its card P&L, and what the reward strategies "
          "do to it.")
S.edited_badge()
scn = T.scenario_control("customers", SCENARIOS, S.scenario())
t, post, _ = S.run(scn)
s = t[t["screened"]]

# ---------------------------------------------------- worklist
T.section("Worklist", "Screened (unprofitable) reward accounts, largest loss first")
f1, f2, f3 = st.columns(3)
order = S.seg_order(s)
segs = f1.multiselect("Segment", order, format_func=S.seg_label)
progs = f2.multiselect("Programme", sorted(s["program"].dropna().unique()), format_func=S.program_label)
search = f3.text_input("Search masked account or customer ID")
view = s
if segs:
    view = view[view["segment"].isin(segs)]
if progs:
    view = view[view["program"].isin(progs)]
if search:
    q = search.strip().upper()
    view = view[view.index.str.contains(q, regex=False) | view["customer"].str.contains(q, regex=False)]
wl = pd.DataFrame({
    "Account": view.index, "Customer": view["customer"], "Segment": view["segment"].map(S.seg_label),
    "Programme": view["program"].map(S.program_label), "Annual spend": view["spend"],
    "Card profit (12m)": view["fully_loaded_profit"],
    f"Change ({scn.capitalize()})": post.loc[view.index, "fully_loaded_profit"] - view["fully_loaded_profit"],
    "Leave probability": post.loc[view.index, "attrition"]}).sort_values("Card profit (12m)")
T.html(f'<div class="pi-note">{len(wl):,} of {len(s):,} screened accounts.</div>')
st.dataframe(wl.style.format({"Annual spend": S.usd, "Card profit (12m)": S.usd, f"Change ({scn.capitalize()})": S.usd,
                              "Leave probability": S.pct}), hide_index=True, width="stretch", height=360)
st.download_button("Download this worklist (CSV)", wl.to_csv(index=False), f"rewards_worklist_{scn}.csv", "text/csv")

# ---------------------------------------------------- one account
T.section("One account")
c1, c2 = st.columns(2)
pick = c1.selectbox("Pick an account (first 1,000 of the worklist)", [""] + wl["Account"].head(1000).tolist())
typed = c2.text_input("…or type any masked account number (screened or not)")
acct = (typed.strip().upper() or pick)
if not acct:
    T.html('<div class="pi-note">Pick an account to see why it is in scope, its P&amp;L and what each reward strategy '
           "does to it.</div>")
    st.stop()
if acct not in t.index:
    st.error(f"{acct} is not a card account in this portfolio.")
    st.stop()

row = t.loc[acct]
seg = row["segment"] if row["screened"] else None
T.html(f'<div class="pi-card-title" style="font-size:20px">{escape(acct)} &nbsp;·&nbsp; customer '
       f'{escape(str(row["customer"]))}</div>')
ic = row["effective_interchange"]
T.kpis([
    ("Segment", S.seg_label(seg) if seg else "Not screened", None, T.NAVY),
    ("Programme", S.program_label(row["program"]), None, T.ORANGE),
    ("Tenure", f"{row['tenure_months']:.0f} months", None, T.BLUE),
    ("Card profit, trailing 12 months", T.whole(row["fully_loaded_profit"]), None, T.BURNT,
     "neg" if row["fully_loaded_profit"] < 0 else ""),
])
T.kpis([
    ("Annual spend", T.whole(row["spend"]), None, T.NAVY),
    ("Earn rate vs. interchange", f"{row['earn_rate']:.2%} / {ic:.2%}" if pd.notna(ic) else "n/a", None, T.ORANGE),
    ("Paid in full (of 12 months)", f"{row['paid_in_full_months']:.0f}", None, T.BLUE),
    ("Credit inquiries, 12 months", "n/a" if pd.isna(row["inquiries_12m"]) else f"{row['inquiries_12m']:.0f}", None,
     T.NAVY),
])

trace = SG.segment_trace(t, acct, S.cfg())
mark = lambda b: ("Met", "") if b else ("Not met", "neg")


def trace_table(rules: list[dict]) -> str:
    cols = [c for c in pd.DataFrame(rules).columns if c != "met"]
    return T.table_html([(c.replace("_", " ").capitalize(), "l") for c in cols] + [("Result", "l")],
                        [[(str(r[c]), "plain") for c in cols] + [mark(r["met"])] for r in rules], first="plain")


T.html('<div class="pi-card-title">The screen</div>')
T.html(trace_table(trace["screen"]))
T.html('<div class="pi-card-title">Segment rules, in priority order</div>'
       '<div class="pi-note" style="margin-top:4px">The first segment whose rules are all met wins.</div>')
for sgt in trace["segments"]:
    with st.expander(f"{'✅' if sgt['all_met'] else '▫️'} {S.seg_label(sgt['segment'])}",
                     expanded=bool(seg and sgt["segment"] == seg)):
        T.html(trace_table(sgt["rules"]))

if not seg:
    T.html('<div class="pi-callout">Not in the screened population, so no reward strategy is valued for this '
           "account.</div>")
    st.stop()

# ---------------------------------------------------- P&L before / after
T.section(f"Card P&L: measured baseline vs. {scn.capitalize()}",
          "Post-change values are expected values (probability-weighted), not a prediction for this customer. "
          "Costs are shown as positive amounts.")
p = post.loc[acct]
lines = [("Interchange", "interchange", "interchange"), ("Net interest (after funding)", "net_interest", "net_interest"),
         ("Promo cost on new balance", None, "promo_cost"), ("Annual fee", "annual_fee", "annual_fee"),
         ("Other fees", "other_fee", "other_fee"), ("Reward cost", "reward", "reward"),
         ("Sign-up bonus (reward-model cost)", "signup_bonus", "signup_bonus"), ("Credit loss", "credit_loss", "credit_loss"),
         ("Variable operating cost", "variable_opex", "variable_opex"), ("Capital", "capital", "capital"),
         ("Migrated-account contribution", None, "migrated_contribution"), ("Fixed cost (held constant)", "fixed_cost", "fixed_cost"),
         ("Fully loaded card profit", "fully_loaded_profit", "fully_loaded_profit"),
         ("Non-card relationship profit", "noncard_profit", "noncard_profit"),
         ("Relationship-adjusted profit", "relationship_adjusted_profit", "relationship_adjusted_profit")]
T.html(T.table_html([("Line", "l"), ("Baseline (measured)", "r"), (scn.capitalize(), "r"), ("Change", "r")],
                    [[n, T.money_cell(row[b] if b else 0.0), T.money_cell(p[a]),
                      T.money_cell(p[a] - (row[b] if b else 0.0), plus=True)] for n, b, a in lines],
                    widths=["46%", "18%", "18%", "18%"]))
T.kpis([
    ("Perceived reward value cut", T.pct(p["perceived_value_cut"]), None, T.ORANGE),
    ("Probability of leaving", T.pct(p["attrition"]), None, T.BURNT),
    ("Spend change if staying", T.pct(p["spend_change"]), None, T.BLUE),
])

g = SEGMENT_ACTIONS[seg]
T.html(f'<div class="pi-callout"><b>Why this segment:</b> {escape(g["why"])}<br><br>{T.pill("recommendation")}'
       f'&nbsp; <b>Recommended actions</b><ul style="margin:8px 0 0 0">'
       + "".join(f"<li>{escape(a)}</li>" for a in g["actions"])
       + f'</ul><br><b>Watch-out:</b> {escape(g["watch"])}</div>')
S.caveat()
