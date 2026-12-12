"""Customer drill-down: the customer table, in the Customer Economics
System's customer table style. A customer ID opens the account's details; a
strategy opens its group's plan in plain English (rewards_app/lib/customer_table.py)."""
import sys
from html import escape
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import customer_grid as GRID, customer_table as CT, state as S, theme as T  # noqa: E402
from engine.rewards.assumptions import SCENARIOS  # noqa: E402

VISIBLE_ROWS = 20
S.require()
T.heading("Customer drill-down", "Every unprofitable reward card: its group, the strategy for that group, and what the "
          "strategy recovers.")
S.edited_badge()
scn = T.scenario_control("customers", SCENARIOS, S.scenario())
t, post, sm = S.run(scn)
table = CT.rows(t, post, scn)

T.section("Customer table", "Screened (unprofitable) reward accounts, largest loss first")
f1, f2, f3 = st.columns(3)
order = S.seg_order(t[t["screened"]])
segs = f1.multiselect("Reward segment", order, format_func=S.seg_label)
progs = f2.multiselect("Programme", sorted(table["program"].dropna().unique()), format_func=S.program_label)
search = f3.text_input("Search account or customer ID")
view = table
if segs:
    view = view[view["segment"].isin(segs)]
if progs:
    view = view[view["program"].isin(progs)]
q = search.strip().upper()
if q:
    view = view[view.index.str.contains(q, regex=False) | view["customer"].str.contains(q, regex=False)]

which = f"{len(view):,} of {len(table):,} screened accounts" if len(view) < len(table) else \
    f"all {len(table):,} screened accounts"
T.html(f'<div class="pi-note">Showing {which}, largest loss first. Scroll the table to see more. Click a customer ID '
       "for the card's details, or a strategy for the problem, the plan, how it is put in place and what it is "
       "worth.</div>")
clicked = None
if len(view):
    clicked = GRID.render(view, CT.HEADERS + [CT.recovered_header(scn)], f"cust_grid_{scn}", VISIBLE_ROWS)
else:
    T.html('<div class="pi-note">No screened accounts match these filters.</div>')
    if q in t.index:  # a card outside the screened population can still be opened
        T.html(f'<div class="pi-note">{escape(q)} is a card account, but not in the screened (unprofitable) '
               "population.</div>")
        if st.button(f"Open {q}"):
            CT.customer_dialog(q, t, post, scn)
T.html(f'<div class="pi-note"><b>{escape(CT.recovered_header(scn))}</b>: what the strategy adds to this card\'s '
       "profit in the first 12 months after launch, with the 45-day notice period inside those 12 months. It is an "
       "expected value: it allows for the chance that the customer leaves. Cards in Unassigned get no reward change, "
       "so nothing is recovered from them here.</div>")
st.download_button(
    "Download this table (CSV)",
    view.assign(segment=view["segment_name"], program=view["programme"])
        .rename(columns={"customer": "Customer", "segment": "Reward segment", "program": "Programme",
                         "plan": "Strategy", "profit": "Card profit (12m)",
                         "change": f"Full yearly change ({scn.capitalize()})",
                         "recovered": CT.recovered_header(scn), "leave": "Leave probability"})
        .drop(columns=["segment_name", "programme"]).rename_axis("Account").reset_index()
        .to_csv(index=False),
    f"rewards_customers_{scn}.csv", "text/csv")

if clicked:
    kind, acct = clicked.split(":", 1)
    if kind == "c":
        CT.customer_dialog(acct, t, post, scn)
    elif kind == "s":
        CT.strategy_dialog(acct, t, post, sm, scn)
S.caveat()
