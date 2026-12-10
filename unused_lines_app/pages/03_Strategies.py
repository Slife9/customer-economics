"""The four strategies: the design mock-up's third page - what each strategy
does and for whom, what they are worth, and how they roll out."""
import sys
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, guide as G, results as R, group_story as GS  # noqa: E402
from engine.unused_lines import levers as L, strategies as ST, treatment as TR  # noqa: E402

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

# How the mock-up shortens a strategy on the value chart and the timeline.
CHART_NAME = {"use_it_or_lose_it": "Dormant cards"}
LANE = {"right_size": "1. Right-size unused limits", "re_engage": "2. Re-engage low-use customers",
        "use_it_or_lose_it": "3. “Use it or lose it”", "stop_auto_increases": "4. Stop automatic increases"}
STEP_TEXT = {"Act (if approved)": "Act, if approved", "Don't reissue at expiry (if approved)": "Don’t reissue"}


def main_status(key: str) -> str:
    s = tb.loc[tb["strategy"] == key, "status"]
    return "awaiting_decision" if (s == "awaiting_decision").any() else s.iloc[0]


def money(v: float) -> str:
    return f'<span class="{"pi-neg" if v < 0 else ""}">{R.signed_short(v)}</span>'


# 1. headline sentence
said = {"approved": "approved", "approved_test_only": "approved for testing only", "proposed": "proposed"}
parts = []
for k in order:
    n, s = defs[k]["number"], main_status(k)
    if s == "awaiting_decision":
        parts.append(f"Strategy {n}’s invite approved with its actions awaiting a decision")
    else:
        parts.append(f"Strategy {n} {said[s]}")
T.headline("Four strategies, each matched to a customer problem: " + "; ".join(parts) + ".")


# 2. one card per strategy (what, who, why, status, value)
def strategy_card(key: str) -> str:
    d, v, txt = defs[key], st_["strategies"][key], G.strategy_text(key, cfg)
    status = main_status(key)
    extra = ""
    if key == "use_it_or_lose_it":
        steps = []
        for s in d["steps"]:
            ss = ST.step_status(cfg, d, s)
            val = v["components"][s["name"]]
            steps.append(f'<div style="border-left-color:{T.NAVY if ss == "approved" else T.ORANGE}"><b>'
                         f'{escape(s["name"])}</b><span class="jv{" pi-neg" if val < 0 else ""}">'
                         f'{R.signed_short(val)}</span> <span class="jn">a year</span></div>')
        extra = f'<div class="pi-journey">{"".join(steps)}</div>'
    who = "".join(f"<li>{escape(x)}</li>" for x in txt["who"])
    return (f'<div class="pi-strat" style="border-top-color:{T.STATUS_ACCENT[status]}"><div class="top"><div>'
            f'<div class="t">{d["number"]}. {escape(d["name"])}</div>{T.status_pill(status, v["status_label"])}</div>'
            f'<div><div class="v{" pi-neg" if v["headline_value"] < 0 else ""}">{R.signed_short(v["headline_value"])}'
            f'</div><div class="vn">a year, Base case</div></div></div>'
            f'<p><b>What:</b> {escape(txt["what"])}</p><p><b>Who:</b></p><ul>{who}</ul>{extra}'
            f'<p class="why"><b>Why:</b> {escape(txt["why"])}</p></div>')


T.html('<div style="display:grid;grid-template-columns:1fr 1fr;gap:21px">'
       + "".join(strategy_card(k) for k in order) + "</div>")

# the warning step | what we deliberately don't do
wt = G.strategy_text("use_it_or_lose_it", cfg)["warning"]
reset = cfg["warning"]
warn = (T.band("The 90-day warning (Strategy 3)", "diagnostic", "What we assume customers do; to be tested in the pilot")
        + '<div style="margin-top:14px">'
        + T.table_html([("Response", "l"), ("Share of customers warned", "r")],
                       [[a, f"{b:.0%}"] for a, b in wt], first="plain")
        + f'</div><div class="pi-note" style="margin-top:10px">A customer who responds to the Invite is not warned. Each '
          f'letter costs ${reset["letter_cost_usd"]:,.2f}; the warning never carries a fee. Letters in the Base case: '
          f'{st_["warning_letters"]:,.0f}.</div>')
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,726fr) minmax(0,613fr);gap:21px;align-items:start">'
       f'<div>{warn}</div>{T.list_box("What we deliberately don’t do", [escape(p) + "." for p in cfg["strategies"]["not_done"]])}'
       "</div>")

# ---------------------------------------------------- what they are worth
lo = S.run("conservative")["strategies"]["approved_combined"]["headline_value"]
hi = S.run("aggressive")["strategies"]["approved_combined"]["headline_value"]
stv = S.stress("base")
g = stv.attrs["go_no_go"]
T.section("What the strategies are worth")
T.headline(f"If all four strategies go ahead, the value is about <b>{R.short(st_['total_potential'])} a year</b> in the "
           f"Base case: {R.short(ap['headline_value'])} approved, {R.short(st_['proposed'])} proposed and "
           f"{R.short(st_['awaiting_decision'])} awaiting a decision.")
T.kpis([
    ("Approved", R.signed_short(ap["headline_value"]), "A year: Strategies 1 and 2 and the Invite, together", T.NAVY),
    ("Proposed", R.signed_short(st_["proposed"]), "A year: Strategy 4, stop automatic increases", T.BLUE),
    ("Awaiting a decision", R.signed_short(st_["awaiting_decision"]),
     "A year: Strategy 3’s actions, after the 90-day warning", T.ORANGE),
    ("Total potential", R.signed_short(st_["total_potential"]), "A year if all four go ahead", T.NAVY),
])

# one chart: stand-alone value per strategy, coloured by status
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
    colour = T.BURNT if v < 0 else T.STATUS_BAR[status]
    left = zero - w if v < 0 else zero
    txt_left = f"calc({zero:.2f}% + 8px)" if v < 0 else f"calc({zero + w:.2f}% + 8px)"
    rows.append(f'<div class="lab">{escape(label)}<br>{T.status_pill(status, ST.STATUS_LABELS[status])}</div>'
                f'<div class="plot"><div class="axis" style="left:{zero:.2f}%"></div>'
                f'<div class="bar" style="left:{left:.2f}%;width:{w:.2f}%;background:{colour}"></div>'
                f'<div class="txt{" pi-neg" if v < 0 else ""}" style="left:{txt_left}">{R.signed_short(v)}</div></div>')
T.html(f'<div class="pi-box">{T.card_head("What each strategy is worth a year, on its own", "diagnostic", "Base case")}'
       f'<div class="pi-signed">{"".join(rows)}</div><div class="pi-note" style="margin-top:22px">Values are for each '
       "strategy on its own. Strategies 1 and 2 (with the Invite) together give the approved "
       f"{R.short(ap['headline_value'])}: some customers receive more than one action, so the parts do not add up "
       "exactly. Negative bars are approved but lose money at today’s offer costs, so they are tested only.</div></div>")

# the approved actions in detail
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
           f'{"Most of the value is lower risk." if lower_risk else "Where the value comes from."}</b> The approved '
           f'{R.short(ap["headline_value"])} is {R.short(ap["drawdown_reduction"])} less expected drawdown loss and '
           f'{R.short(ap["card_profit_change"])} of card profit {"lost" if ap["card_profit_change"] < 0 else "gained"} '
           "to campaign costs and customers spending less or leaving. "
           + ("On card profit alone it is slightly negative. " if ap["card_profit_change"] < 0 else "")
           + "Capital freed is a one-time amount and is never added to the annual value.</p></div>")
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,776fr) minmax(0,563fr);gap:21px;align-items:start">'
       f'<div><div class="pi-card-title" style="margin-bottom:14px">The approved actions in more detail</div>{detail}'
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
    status = main_status(key)
    segs = []
    for step in im["by_strategy"][key]:
        colour = ("dash" if status == "approved_test_only" else
                  T.PEACH if "if approved" in step["step"] else T.STATUS_BAR[status])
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
T.html(f'<div class="pi-box">{T.card_head("Implementation timeline", "recommendation", f"{M} months from approval")}'
       f'<div class="pi-tl" style="--m:{M}">{"".join(cells)}</div>'
       + T.legend_row([("Approved", T.NAVY), ("Approved: test only", "outline"), ("Awaiting decision", T.ORANGE),
                       ("Proposed", T.BLUE), ("Preparation", T.GREY)])
       + '<div class="pi-note" style="margin-top:14px">Strategy 2 is tested, not scaled, because it loses money at '
         "today’s offer costs. Strategy 3’s actions start only after the dormant-card decision and the 90-day warning. "
         "Timing is indicative, from approval.</div></div>")
T.html('<div style="display:grid;grid-template-columns:1fr 1fr;gap:21px">'
       + T.list_box("Before the pilot (prepare)", [escape(p) for p in G.PREPARE])
       + T.list_box("Pilot design and success criteria", [escape(p.format(holdout=hold)) for p in G.PILOT], "peach")
       + "</div>")

# details
rows_ = R.strategy_rows(st_)
with st.expander("Each strategy: value, components, customers"):
    st.dataframe(pd.DataFrame({
        "Strategy": rows_["number"].astype(str) + ". " + rows_["name"], "Status": rows_["status"],
        "Annual value (on its own)": rows_["value"].map(S.signed), "Made up of": rows_["components"],
        "Customers affected": rows_["customers"].map(lambda v: f"{v:,}"),
        "Expected to leave": rows_["leaving"].map(lambda v: f"{v:,.0f}"),
        "Unused credit removed": rows_["unused_removed"].map(R.short),
        "Capital freed (one time)": rows_["capital"].map(R.short),
    }), width="stretch", hide_index=True, column_config={"Made up of": st.column_config.TextColumn(width="large")})
    S.cap("Strategy 4 removes no existing credit: it avoids next year's increases, shown as unused credit avoided; it "
          "frees no capital today.")
with st.expander("Safeguards on every cut, and points to settle"):
    S.md("\n".join(f"- **{a}:** {b}" for a, b in G.safeguards(cfg)[:2]))
    S.md("**Points to settle:**\n- Whether one small purchase resets the clock (today's setting: "
         + ("one transaction" if cfg["warning"]["min_use_to_reset"] == "one_transaction"
            else f"at least ${cfg['warning']['min_spend_to_reset_usd']:,.0f} of spend") + ").\n"
         "- The warning wording, which compliance must approve.\n"
         "- The response shares to the warning, measured in the pilot.")
with st.expander("Who does what, what we measure, the four phases"):
    st.dataframe(pd.DataFrame(G.ROLES, columns=["Team", "Role"]), width="stretch", hide_index=True)
    st.dataframe(pd.DataFrame(G.MEASURES, columns=["Measure", "What it tells us", "Compared with"]), width="stretch",
                 hide_index=True)
    st.dataframe(pd.DataFrame([(p["name"], f"{p['start']}–{p['end']}", p["what"]) for p in im["phases"]],
                              columns=["Phase", "Months", "What happens"]), width="stretch", hide_index=True)
if S.analyst():
    with st.expander("Analyst: the levers inside each strategy"):
        show = tb[["number", "strategy_name", "step_name", "status_label", "headline_value", "card_profit_change",
                   "drawdown_reduction", "customers", "accounts_leaving", "unused_removed", "capital_released",
                   "letters"]].copy()
        st.dataframe(show.style.format({c: "{:,.0f}" for c in show.columns[4:]}), width="stretch", hide_index=True)
        lv = pd.DataFrame([(defs[k]["number"], s["name"], ", ".join(s["levers"]),
                            ", ".join(S.seg_label(x) for x in (s["segments"] or [])) or "any selected card")
                           for k in order for s in defs[k]["steps"]],
                          columns=["Strategy", "Step", "Levers", "Groups"])
        st.dataframe(lv, width="stretch", hide_index=True)
        S.cap("Pay-in-full right-sizing (lever transactor_rightsizing) is valued on the Strategy guide page and "
              "excluded by policy; it is in no strategy.")
    s = base["summary"]
    h = s["workbook_levers_headline"]
    with st.expander("Analyst: every lever, by segment, timing, fixed-cost setting"):
        lt = base["levers"]
        tt = TR.timing_table(lt, cfg)
        st.dataframe(pd.DataFrame({
            "Group": lt["group"], "Status": lt["status"],
            "Accounts targeted": lt["accounts_targeted"].map(lambda v: f"{v:,.0f}"),
            "Accounts leaving": lt["accounts_leaving"].map(lambda v: f"{v:,.0f}"),
            "Unused removed": lt["unused_removed"].map(S.usd), "Δ card profit": lt["card_profit_change"].map(S.signed),
            "Δ drawdown loss": lt["drawdown_change"].map(S.signed), "Full annual value": lt["headline_value"].map(S.signed),
            "Year-1 value": tt["year1_value"].map(S.signed), "Capital released (one-time)": lt["capital_released"].map(S.usd),
        }, index=lt.index), width="stretch")
        sg = base["segments"]
        st.dataframe(pd.DataFrame({
            "Annual value": sg["headline_value"].map(S.signed), "Δ card profit": sg["card_profit_change"].map(S.signed),
            "Δ relationship-adjusted": sg["relationship_adjusted_change"].map(S.signed),
            "Unused removed": sg["unused_removed"].map(S.usd), "Accounts leaving": sg["accounts_leaving"].map(lambda v: f"{v:,.1f}"),
        }, index=[S.seg_label(i) if i != "total" else "Total" for i in sg.index]), width="stretch")
        S.md(f"- Levers combined (Base): {S.signed(h['headline_value'])}; relationship-adjusted "
             f"{S.signed(h['relationship_adjusted_change'])}; value by type: "
             + ", ".join(f"{k.replace('_', ' ')} {S.signed(h[k])}" for k in L.VALUE_TYPES) + ".\n"
             f"- Robustness: {g['statement']}.")
        cur = cfg["costs"]["fixed_cost_basis"]
        other = [o for o in cfg["costs"]["fixed_cost_basis_options"] if o != cur][0]
        a = S.alt({"costs": {"fixed_cost_basis": other}})
        S.md(f"- Fixed-cost setting `{other}` (B5): approved {S.signed(a['strategies']['approved_combined']['headline_value'])}, "
             f"{a['screened']:,} cards selected (setting in use `{cur}`: {S.signed(ap['headline_value'])}, "
             f"{pb['accounts']:,}).")
        fig2 = go.Figure(go.Bar(x=[f"{m:g}x" for m in stv.index], y=stv["wb_headline_value"],
                                marker=dict(color=[T.NAVY if v > 0 else T.BURNT for v in stv["wb_headline_value"]])))
        fig2.add_scatter(x=[f"{m:g}x" for m in stv.index], y=stv["wb_card_profit_change"], name="Card profit only",
                         mode="lines+markers", line=dict(color=T.ORANGE))
        fig2.update_layout(title="Approved value by customer reaction multiplier", height=T.fs(320), showlegend=False,
                           margin=dict(t=50, b=10), yaxis=dict(tickformat="$,.0f"), font=dict(family=T.FONT))
        st.plotly_chart(fig2, width="stretch")
    with st.expander("Analyst: the pilot cells"):
        trt = S.treatment()
        st.dataframe(trt.groupby(["segment", "pilot_cell"]).size().unstack(fill_value=0).rename(index=S.seg_label),
                     width="stretch")
        S.cap(f"Seeded holdout of {hold:.0%} per group among accounts with an action (config treatment.pilot).")
