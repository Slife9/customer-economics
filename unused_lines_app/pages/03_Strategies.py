"""The four strategies: the design mock-up's third page - who we change and
how (the six groups in plain sentences), the customer table (every selected
card, its main strategy and what it recovers, by scenario; Dec 2026), what the
strategies are worth, and how they roll out. Removed at the user's request (Dec 2026): the strategy
cards, the 90-day warning table, "What we deliberately don't do", the
pilot boxes, the detail and analyst panels, and the "More detail" footer
(Home.py skips it on this page)."""
import sys
from html import escape
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, results as R, group_story as GS  # noqa: E402
from unused_lines_app.lib import customer_grid as GRID, customer_table as CT  # noqa: E402

S.header("The four strategies", "What each strategy does, who it reaches, what it is worth, and how it rolls out.")
cfg = S.cfg()
base = S.run("base")
st_ = base["strategies"]
ap = st_["approved_combined"]
tb = st_["table"]
defs = cfg["strategies"]["definitions"]
order = cfg["strategies"]["order"]
f = S.frame()
pb = R.problem(f)

# Who we change and how: the six groups in plain sentences, always the Base case.
T.section("Who we change and how", f"Base plan. {S.DATASET_NAMES[S.dataset()]}. Hover on a group for its exact "
          "figures.")
T.html(GS.table_html(GS.rows(f, cfg, st_)))

# Customer table: every selected card, its main strategy and what the four strategies recover, by scenario
# (unused_lines_app/lib/customer_table.py, structured as the Rewards system's Customer drill-down).
VISIBLE_ROWS = 20
T.section("Customer table", "Every selected card: its group, its main strategy and what the four strategies "
          "recover, largest loss first.")
scn = T.scenario_control("customers", cfg["scenarios"], S.scenario())
acc = S.accounts(scn)
table = CT.rows(f, acc, cfg)
c1, c2, c3 = st.columns(3)
groups = c1.multiselect("Group", [g for g in GS.ORDER if (table["group"] == g).any()], format_func=GS.NAMES.get)
plans = c2.multiselect("Strategy", list(dict.fromkeys(sorted(table["plan"].unique()))))
search = c3.text_input("Search account or customer ID")
view = table
if groups:
    view = view[view["group"].isin(groups)]
if plans:
    view = view[view["plan"].isin(plans)]
q = search.strip().upper()
if q:
    view = view[view.index.str.contains(q, regex=False) | view["customer"].str.contains(q, regex=False)]
which = (f"{len(view):,} of {len(table):,} selected cards" if len(view) < len(table)
         else f"all {len(table):,} selected cards")
T.html(f'<div class="pi-note">Showing {which}, largest loss first. Scroll the table to see more. Click a customer ID '
       "for the card's details, or a strategy for the problem, what changes for this customer, how it is put in "
       "place and what it is worth.</div>")
clicked = None
if len(view):
    clicked = GRID.render(view, CT.HEADERS + [CT.recovered_header(scn)], f"cust_grid_{scn}", VISIBLE_ROWS)
else:
    T.html('<div class="pi-note">No selected cards match these filters.</div>')
T.html(f'<div class="pi-note"><b>{escape(CT.recovered_header(scn))}</b>: what the four strategies add to this card '
       "in the first 12 months, as change in card profit plus lower expected loss from unused credit drawn before a "
       "default. All four strategies count, including the unused-card actions that still need your decision and "
       "stopping automatic increases. Expected values: they allow for the chance the customer responds, leaves or defaults. "
       "The strategy shown is the one worth the most for that card; the pop-up lists every step that reaches it."
       "</div>")
st.download_button(
    "Download this table (CSV)",
    view.assign(group=view["group_name"])
        .rename(columns={"customer": "Customer", "group": "Group", "unused": "Unused credit", "plan": "Strategy",
                         "profit": "Card profit (12m)", "full": f"Full yearly value ({scn.capitalize()})",
                         "recovered": CT.recovered_header(scn)})
        .drop(columns=["group_name", "main"]).rename_axis("Account").reset_index().to_csv(index=False),
    f"unused_line_customers_{scn}.csv", "text/csv")
if clicked:
    kind, account = clicked.split(":", 1)
    if kind == "c":
        CT.customer_dialog(account, f, acc, cfg, scn)
    elif kind == "s":
        CT.strategy_dialog(account, f, acc, cfg, scn, S.run(scn)["strategies"])

# How the mock-up shortens a strategy on the value chart and the timeline.
CHART_NAME = {"use_it_or_lose_it": "Dormant cards"}
LANE = {"right_size": "1. Right-size unused limits", "re_engage": "2. Re-engage low-use customers",
        "use_it_or_lose_it": "3. “Use it or lose it”", "stop_auto_increases": "4. Stop automatic increases"}
STEP_TEXT = {"Act (if approved)": "Act", "Don't reissue at expiry (if approved)": "Don’t reissue"}


# ---------------------------------------------------- what they are worth
lo = S.run("conservative")["strategies"]["approved_combined"]["headline_value"]
hi = S.run("aggressive")["strategies"]["approved_combined"]["headline_value"]
stv = S.stress("base")
g = stv.attrs["go_no_go"]
T.section("What the strategies are worth")

# one chart: stand-alone value per strategy (no approval-status labels or
# status colours, at the user's request: navy gains, burnt losses)
bars = []
for key in order:
    part = tb[tb["strategy"] == key]
    d = defs[key]
    split = part["status"].nunique() > 1
    for status, grp in part.groupby("status", sort=False):
        label = f"{d['number']}. {d['name']}"
        if split:
            label = (f"{d['number']}. {CHART_NAME.get(key, d['name'])}: "
                     + ("Invite" if (grp["step"] == "invite").all() else "actions after the warning"))
        bars.append((label, status, float(grp["headline_value"].sum())))
neg = max([-v for *_, v in bars if v < 0], default=0.0)
pos = max([v for *_, v in bars if v > 0], default=0.0)
span = (neg + pos) or 1.0
zero = 1 + neg / span * 86
rows = []
for label, status, v in bars:
    w = abs(v) / span * 86
    colour = T.BURNT if v < 0 else T.NAVY
    left = zero - w if v < 0 else zero
    txt_left = f"calc({zero:.2f}% + 8px)" if v < 0 else f"calc({zero + w:.2f}% + 8px)"
    rows.append(f'<div class="lab">{escape(label)}</div>'
                f'<div class="plot"><div class="axis" style="left:{zero:.2f}%"></div>'
                f'<div class="bar" style="left:{left:.2f}%;width:{w:.2f}%;background:{colour}"></div>'
                f'<div class="txt{" pi-neg" if v < 0 else ""}" style="left:{txt_left}">{R.signed_short(v)}</div></div>')
T.html(f'<div class="pi-box">{T.card_head("What each strategy is worth a year, on its own", "diagnostic", "Base case")}'
       f'<div class="pi-signed">{"".join(rows)}</div><div class="pi-note" style="margin-top:22px">Values are for each '
       "strategy on its own. Strategies 1 and 2 (with the Invite) together give "
       f"{R.short(ap['headline_value'])} a year: some customers receive more than one action, so the parts do not add "
       "up exactly. Negative bars lose money at today’s offer costs, so they are tested only.</div></div>")

# the base plan (Strategies 1 and 2 and the Invite) in detail
detail = T.table_html([("Measure", "l"), ("Value", "l")], [
    ["Annual value", f"{R.short(ap['headline_value'])}: {R.short(ap['drawdown_reduction'])} less expected drawdown "
                     f"loss, {R.short(ap['card_profit_change'])} card profit"],
    ["Range, cautious to bold scenario", f"{R.short(lo)} to {R.short(hi)}"],
    [f"If customers react {g['multiplier'] - 1:.0%} more strongly than assumed",
     f"{R.short(g['headline_value'])}: {'still worth it' if g['go'] else 'not worth it'}"],
    ["Customers expected to leave", f"{ap['accounts_leaving']:,.0f} of {pb['accounts']:,}"],
    ["Unused credit removed", R.short(ap["unused_removed"])],
    ["Capital freed (one time, not annual)", R.short(ap["capital_released"])],
], first="plain", widths=["354px", "auto"], wrap=True)
lower_risk = ap["drawdown_reduction"] >= ap["headline_value"] > 0
callout = (f'<div class="pi-list" style="background:{T.TINT};height:auto"><p><b>'
           f'{"Most of the value is lower risk." if lower_risk else "Where the value comes from."}</b> The base plan’s '
           f'{R.short(ap["headline_value"])} is {R.short(ap["drawdown_reduction"])} less expected drawdown loss and '
           f'{R.short(ap["card_profit_change"])} of card profit {"lost" if ap["card_profit_change"] < 0 else "gained"} '
           "to campaign costs and customers spending less or leaving. "
           + ("On card profit alone it is slightly negative. " if ap["card_profit_change"] < 0 else "")
           + "Capital freed is a one-time amount and is never added to the annual value.</p></div>")
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,776fr) minmax(0,563fr);gap:21px;align-items:start">'
       f'<div><div class="pi-card-title" style="margin-bottom:14px">The base plan in more detail</div>{detail}'
       f'</div><div style="padding-top:0">{callout}</div></div>')

# ---------------------------------------------------- implementation
im = cfg["implementation"]
hold = cfg["treatment"]["pilot"]["holdout_share"]
ph = {p["name"]: p for p in im["phases"]}
T.section("Implementation")
T.headline(f"The plan runs in four phases over about {im['months_total']} months: prepare (months "
           f"{ph['Prepare']['start']}–{ph['Prepare']['end']}), pilot with a random {hold:.0%} holdout (months "
           f"{ph['Pilot with holdout']['start']}–{ph['Pilot with holdout']['end']}), decide on the results (month "
           f"{im['decision_month']}), then roll out what worked and monitor monthly.")

M = im["months_total"]
INK_ON = {T.NAVY: "#ffffff", T.BLUE: "#ffffff", T.GREY: "#ffffff", T.INK: "#ffffff", T.ORANGE: T.INK, T.PEACH: T.INK}
lanes = [("Prepare (all strategies)", [(ph["Prepare"]["start"], ph["Prepare"]["end"], "Prepare", T.GREY)])]
for key in order:
    segs = []
    for step in im["by_strategy"][key]:
        colour = T.NAVY  # one colour: no approval-status colours (user's request)
        segs.append((step["start"], step["end"], STEP_TEXT.get(step["step"], step["step"]), colour))
    lanes.append((LANE.get(key, f"{defs[key]['number']}. {defs[key]['name']}"), segs))
lanes.append(("Decide and scale", [(im["decision_month"], im["decision_month"], "Decide", T.INK)]))
cells = ['<div></div>'] + [f'<div class="mh">M{m}</div>' for m in range(1, M + 1)]
for r, (lane, segs) in enumerate(lanes, start=2):
    cells.append(f'<div class="lane" style="grid-row:{r};grid-column:1">{escape(lane)}</div>'
                 f'<div class="cell" style="grid-row:{r};grid-column:2 / -1"></div>')
    for a, b, text, colour in segs:
        style = "" if colour == "dash" else f"background:{colour};color:{INK_ON[colour]}"
        cells.append(f'<div class="seg{" dash" if colour == "dash" else ""}" style="grid-row:{r};'
                     f'grid-column:{a + 1} / {b + 2};{style}">{escape(text)}</div>')
T.html(f'<div class="pi-box">{T.card_head("Implementation timeline", "recommendation", f"{M} months from the start")}'
       f'<div class="pi-tl" style="--m:{M}">{"".join(cells)}</div>'
       + T.legend_row([("Strategy actions", T.NAVY), ("Preparation", T.GREY), ("Decision", T.INK)])
       + '<div class="pi-note" style="margin-top:14px">Strategy 2 is tested, not scaled, because it loses money at '
         "today’s offer costs. Strategy 3’s actions start only after the dormant-card decision and the 90-day warning. "
         "Timing is indicative, from the start.</div></div>")
