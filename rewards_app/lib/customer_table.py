"""The customer table on Customer drill-down and its two pop-ups.

- Each screened account gets its group's plan: one name for the group's whole
  package of reward strategies (PLANS).
- Recovered, year 1: the account's change in card profit under the chosen
  scenario (model.apply, an expected value that allows for the chance the
  customer leaves) times its group's year-1 share: the group's year-1 value
  over its full annual value (model.lever_values and model.year_one, the
  first 12 months after launch, 45-day notice included). Summed over a group
  it is exactly that group's year-1 value.
- A customer ID opens the account's details (the screen, the group rules,
  card P&L before and after, recommended actions); a plan opens the plan in
  plain English for that customer's group.

The plan copy is fixed wording; every figure comes from the loaded portfolio
and the assumptions in use. Offer designs (1.5% everyday rate, $1,500 a
quarter, $25 minimum, 700+ credit score) are illustrative examples, as in
rewards_app/lib/strategy_table.py.
"""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from rewards_app.lib import group_story as G, state as S, strategy_table as ST, theme as T
from rewards_app.lib.guide import SEGMENT_ACTIONS
from engine.rewards import assumptions as A, segments as SG

PLANS = {"relationship": "Gentle changes to keep the relationship",
         "quasi_cash": "Stop points on cash-like payments",
         "bonus_chasers": "Tighter sign-up bonus rules",
         "optimizers": "Reset rewards for big spenders",
         "low_spend": "Cheaper redemptions and a simpler card",
         "unassigned": "Refer to credit and operations"}
WATCH = {"relationship": "Check the whole household before any change: if they leave, the bank also loses their "
                         "deposits and loans.",
         "quasi_cash": "Some of these payments (utilities, insurance) are ordinary everyday spending, so the excluded "
                       "payment types must be listed clearly in the card terms.",
         "bonus_chasers": "The new rules apply to new sign-ups only. Never take back a bonus already earned.",
         "optimizers": "These customers are the most likely to leave when rewards drop, because they shop around for "
                       "the best card. Check the whole relationship first.",
         "low_spend": "They are loyal customers: a change of card needs notice and fair treatment of the points "
                      "they have already earned.",
         "unassigned": "If this group grows large, the group rules need adjusting rather than the rewards."}
# What the bank does to put each strategy in place, in plain words (listed by the month it starts).
STEPS = dict(zip(ST.LEVERS, [
    "Send the 45-day notice of the lower reward rate on future purchases. Points already earned stay as they are.",
    "List the excluded payment types (wallet top-ups, money transfers, cash-like purchases, tax, gambling) in the "
    "card terms, send the 45-day notice, then stop points on them. Rent and utilities paid through a processor earn "
    "a reduced 0.5%.",
    "Send the 45-day notice of the quarterly cap on grocery, gas and dining. The saving shows from the first full "
    "quarter, once customers reach the cap.",
    "Reprice merchandise, set a $25 minimum for cash and make statement credit the default. Show every redemption "
    "value openly.",
    "Send the 45-day notice of the annual fee with the right to say no. Charge it at each card's anniversary, never "
    "in a card's first year.",
    "Sign up shops and the offers platform (about three months), then switch the offers on in the app. Nothing is "
    "taken away from the customer.",
    'Offer the move to the no-fee "Everyday" card: the same account number, limit and history, and points turned '
    "into cash at full value.",
    "Send balance-transfer and instalment offers to customers with a credit score of 700+ whose credit is not "
    "weakening.",
    "Publish the new sign-up bonus rules for new applications. They never touch a bonus already earned.",
]))
HEADERS = ["Customer ID", "Reward segment", "Programme", "Strategy", "Card profit, 12 months"]


def shares(v: pd.DataFrame, y1: pd.DataFrame) -> dict[str, float]:
    """Each group's year-1 value as a share of its full annual value, from
    model.lever_values and model.year_one (strategy x group)."""
    annual, first = v.sum(), y1.sum()
    return {g: float(first[g] / annual[g]) if annual[g] else 0.0 for g in annual.index}


def year1_shares(scn: str) -> dict[str, float]:
    return shares(*S.lever_values(scn))


def recovered(t: pd.DataFrame, post: pd.DataFrame, share: dict[str, float]) -> pd.Series:
    """Recovered, year 1, for every screened account (0 for Unassigned)."""
    s = t[t["screened"]]
    change = post.loc[s.index, "fully_loaded_profit"] - s["fully_loaded_profit"]
    return change * s["segment"].map(share).fillna(0.0)


def rows(t: pd.DataFrame, post: pd.DataFrame, scn: str) -> pd.DataFrame:
    """Every screened account for the table, indexed by account, largest loss first."""
    s = t[t["screened"]]
    change = post.loc[s.index, "fully_loaded_profit"] - s["fully_loaded_profit"]
    return pd.DataFrame({
        "customer": s["customer"], "segment": s["segment"], "segment_name": s["segment"].map(S.seg_label),
        "program": s["program"], "programme": s["program"].map(S.program_label), "plan": s["segment"].map(PLANS),
        "profit": s["fully_loaded_profit"], "change": change, "recovered": recovered(t, post, year1_shares(scn)),
        "leave": post.loc[s.index, "attrition"],
    }, index=s.index).sort_values("profit")


def recovered_header(scn: str) -> str:
    return f"Recovered, year 1 ({scn.capitalize()})"


# ------------------------------------------------------------ helpers shared by the pop-ups
def _trace_table(rules: list[dict]) -> str:
    cols = [c for c in pd.DataFrame(rules).columns if c != "met"]
    mark = lambda b: ("Met", "") if b else ("Not met", "neg")  # noqa: E731
    return T.table_html([(c.replace("_", " ").capitalize(), "l") for c in cols] + [("Result", "l")],
                        [[(str(r[c]), "plain") for c in cols] + [mark(r["met"])] for r in rules], first="plain")


def _title(text: str) -> None:
    T.html(f'<div class="pi-card-title" style="margin-top:18px">{escape(text)}</div>')


def _para(text: str) -> None:
    T.html(f'<div style="font-size:14px;line-height:22px;color:{T.INK};margin-top:6px">{text}</div>')


def _customer_kpis(acct: str, t: pd.DataFrame, post: pd.DataFrame, scn: str, recovered: float) -> None:
    row, p = t.loc[acct], post.loc[acct]
    change = p["fully_loaded_profit"] - row["fully_loaded_profit"]
    T.kpis([
        ("Card profit today, 12 months", T.whole(row["fully_loaded_profit"]), None, T.BURNT,
         "neg" if row["fully_loaded_profit"] < 0 else ""),
        (f"With the {scn.capitalize()} plan, a year", T.whole(p["fully_loaded_profit"]), None, T.NAVY,
         "neg" if p["fully_loaded_profit"] < 0 else ""),
        ("Recovered in year 1", T.whole(recovered, plus=True), "first 12 months, notice included", T.BLUE),
        ("Full yearly change", T.whole(change, plus=True), f"chance of leaving {T.pct(p['attrition'])}", T.ORANGE),
    ])


def _recovered(acct: str, t: pd.DataFrame, post: pd.DataFrame, scn: str) -> float:
    seg = t.loc[acct, "segment"]
    change = post.loc[acct, "fully_loaded_profit"] - t.loc[acct, "fully_loaded_profit"]
    return float(change * year1_shares(scn).get(seg, 0.0))


# ------------------------------------------------------------ customer pop-up
@st.dialog("This customer's card", width="large")
def customer_dialog(acct: str, t: pd.DataFrame, post: pd.DataFrame, scn: str) -> None:
    row = t.loc[acct]
    seg = row["segment"] if row["screened"] else None
    T.html(f'<div class="pi-card-title" style="font-size:20px">Customer {escape(str(row["customer"]))} &nbsp;·&nbsp; '
           f'account {escape(acct)}</div>')
    ic = row["effective_interchange"]
    T.kpis([
        ("Reward segment", S.seg_label(seg) if seg else "Not screened", None, T.NAVY),
        ("Programme", S.program_label(row["program"]), None, T.ORANGE),
        ("Tenure", f"{row['tenure_months']:.0f} months", None, T.BLUE),
        ("Card profit, trailing 12 months", T.whole(row["fully_loaded_profit"]), None, T.BURNT,
         "neg" if row["fully_loaded_profit"] < 0 else ""),
    ])
    T.kpis([
        ("Annual spend", T.whole(row["spend"]), None, T.NAVY),
        ("Earn rate vs. interchange", f"{row['earn_rate']:.2%} / {ic:.2%}" if pd.notna(ic) else "n/a", None, T.ORANGE),
        ("Paid in full (of 12 months)", f"{row['paid_in_full_months']:.0f}", None, T.BLUE),
        ("Credit inquiries, 12 months", "n/a" if pd.isna(row["inquiries_12m"]) else f"{row['inquiries_12m']:.0f}",
         None, T.NAVY),
    ])
    trace = SG.segment_trace(t, acct, S.cfg())
    _title("The screen")
    T.html(_trace_table(trace["screen"]))
    _title("Segment rules, in priority order")
    T.html('<div class="pi-note" style="margin-top:4px">The first segment whose rules are all met wins.</div>')
    for sgt in trace["segments"]:
        with st.expander(f"{'✅' if sgt['all_met'] else '▫️'} {S.seg_label(sgt['segment'])}",
                         expanded=bool(seg and sgt["segment"] == seg)):
            T.html(_trace_table(sgt["rules"]))
    if not seg:
        T.html('<div class="pi-callout">Not in the screened population, so no reward strategy is valued for this '
               "account.</div>")
        return

    _title(f"Card P&L: measured baseline vs. {scn.capitalize()}")
    T.html('<div class="pi-note" style="margin-top:4px">Post-change values are expected values (probability-weighted), '
           "not a prediction for this customer. Costs are shown as positive amounts.</div>")
    p = post.loc[acct]
    lines = [("Interchange", "interchange", "interchange"), ("Net interest (after funding)", "net_interest", "net_interest"),
             ("Promo cost on new balance", None, "promo_cost"), ("Annual fee", "annual_fee", "annual_fee"),
             ("Other fees", "other_fee", "other_fee"), ("Reward cost", "reward", "reward"),
             ("Sign-up bonus (reward-model cost)", "signup_bonus", "signup_bonus"),
             ("Credit loss", "credit_loss", "credit_loss"), ("Variable operating cost", "variable_opex", "variable_opex"),
             ("Capital", "capital", "capital"), ("Migrated-account contribution", None, "migrated_contribution"),
             ("Fixed cost (held constant)", "fixed_cost", "fixed_cost"),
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
        ("Recovered in year 1", T.whole(_recovered(acct, t, post, scn), plus=True), None, T.NAVY),
    ])
    g = SEGMENT_ACTIONS[seg]
    T.html(f'<div class="pi-callout"><b>Why this segment:</b> {escape(g["why"])}<br><br>{T.pill("recommendation")}'
           f'&nbsp; <b>{escape(PLANS[seg])}</b><ul style="margin:8px 0 0 0">'
           + "".join(f"<li>{escape(a)}</li>" for a in g["actions"])
           + f'</ul><br><b>Watch-out:</b> {escape(g["watch"])}</div>')
    S.caveat()


# ------------------------------------------------------------ strategy pop-up
def _example(acct: str, t: pd.DataFrame, post: pd.DataFrame, scn: str, recovered: float) -> str:
    row, p = t.loc[acct], post.loc[acct]
    before, after = row["fully_loaded_profit"], p["fully_loaded_profit"]
    verb = lambda v: "makes" if v >= 0 else "loses"  # noqa: E731
    bonus = (f", plus <b>{T.whole(row['signup_bonus'])}</b> for the sign-up bonus" if row["signup_bonus"] > 0.5
             else "")
    today = (f"This customer spends <b>{T.whole(row['spend'])}</b> a year on the card. Today the shops pay the bank "
             f"<b>{T.whole(row['interchange'])}</b> on that spending and the card pays <b>{T.whole(row['reward'])}</b> "
             f"in rewards{bonus}. After every cost the card {verb(before)} <b>{T.whole(abs(before))}</b> a year.")
    if row["segment"] == "unassigned":
        return today + " No reward change is planned for this card, so its profit stays the same under every plan."
    return (f"{today} With "
            f"the {scn.capitalize()} plan, rewards cost <b>{T.whole(p['reward'])}</b> and the card is expected to "
            f"{'make' if after >= 0 else 'lose'} <b>{T.whole(abs(after))}</b> a year: "
            f"<b>{T.whole(after - before, plus=True)}</b> once everything is in place, and "
            f"<b>{T.whole(recovered, plus=True)}</b> in the first 12 months. These are expected values: they allow "
            f"for the {T.pct(p['attrition'])} chance that the customer leaves.")


@st.dialog("Strategy", width="large")
def strategy_dialog(acct: str, t: pd.DataFrame, post: pd.DataFrame, sm: pd.DataFrame, scn: str) -> None:
    c = S.cfg()
    seg = t.loc[acct, "segment"]
    levers = A.levers_for(c, scn)
    story = {r["key"]: r for r in G.rows(t, sm, levers, c["thresholds"])}[seg]
    recovered = _recovered(acct, t, post, scn)
    T.html(f'<div style="display:flex;align-items:center;gap:12px">{T.pill("recommendation")}'
           f'<b style="font-size:20px;color:{T.NAVY}">{escape(PLANS[seg])}</b></div>'
           f'<div class="pi-note" style="margin-top:6px">For customer {escape(str(t.loc[acct, "customer"]))} in '
           f'{escape(S.seg_label(seg))}, {scn.capitalize()} plan.</div>')
    _customer_kpis(acct, t, post, scn, recovered)

    _title("The problem")
    _para(escape(story["why"]))
    _title("Who is in this group")
    _para(escape(story["who"]))
    rules = next(s_["rules"] for s_ in SG.segment_trace(t, acct, c)["segments"] if s_["segment"] == seg) \
        if seg != "unassigned" else None
    if rules:
        T.html('<div class="pi-note" style="margin-top:8px">This customer against the group\'s rules:</div>'
               + _trace_table(rules))

    _title("What we change")
    _para(escape(story["do"]))
    used = [k for k in ST.LEVERS if levers[k][seg]] if seg != "unassigned" else []
    if used:
        v, y1 = S.lever_values(scn)
        timing = c["lever_timing"]
        new_rate = G.rate(1.5 - max(float(x) for x in levers["earn_rate_reduction_pp"].values()) * 100)
        _title(f"The strategies in this plan, {scn.capitalize()}")
        T.html(T.table_html(
            [("Strategy", "l"), ("What the customer sees", "l"), ("When the money comes in", "l"),
             ("Rules we must follow", "l"), ("Worth for this group a year", "r"), ("Year 1", "r")],
            [[ST.NAMES[k], ST.CHANGE[k].format(new=new_rate) if k == "earn_rate_reduction_pp" else ST.CHANGE[k],
              f"Starts month {timing[k]['months_to_start']:g}; full value by month "
              f"{timing[k]['months_to_full_value']:g}; {timing[k]['year1_share']:.0%} in year 1",
              ST.RULES[k], T.money_cell(v.loc[k, seg], plus=True), T.money_cell(y1.loc[k, seg], plus=True)]
             for k in sorted(used, key=lambda k: -v.loc[k, seg])],
            wrap=True, widths=["15%", "25%", "17%", "19%", "12%", "12%"]))

        _title("How to put it in place")
        steps = sorted(used, key=lambda k: (timing[k]["months_to_start"], ST.LEVERS.index(k)))
        T.html('<ol style="margin:8px 0 0 0;padding-left:22px;font-size:14px;line-height:22px">'
               + "".join(f"<li><b>Month {timing[k]['months_to_start']:g}:</b> {escape(STEPS[k])}</li>" for k in steps)
               + "</ol>")
    else:
        _title("How to put it in place")
        _para("No reward change. Pass these cards to the credit risk and operations teams: check each card's credit "
              "loss, fraud and servicing cost, and route it to the strategy that fixes that cost. Nothing is "
              "recovered here from rewards.")

    _title("Example: this customer")
    _para(_example(acct, t, post, scn, recovered))
    _title(f"What happens to the whole group, {scn.capitalize()}")
    _para(escape(story["happens"]))
    T.html(f'<div class="pi-callout" style="margin-top:14px"><b>Watch-out:</b> {escape(WATCH[seg])}</div>')
    S.caveat()
