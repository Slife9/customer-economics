"""The customer table on Customer drill-down and its two pop-ups.

- Each screened account gets its group's plan: one name for the group's whole
  package of reward strategies (PLANS).
- Each strategy's value for each account (account_values): the model's own
  split of the change between strategies (model.lever_values), kept per
  account. Expected values that allow for the chance the customer leaves.
- Recovered, year 1: those values times each strategy's year-1 share (the
  first 12 months after launch, 45-day notice included; model.year_one).
  Summed over a group it is exactly that group's year-1 value.
- A customer ID opens the account's details (the screen, the group rules,
  card P&L before and after, recommended actions); a plan opens the plan in
  plain English for that customer's group.

The plan copy is fixed wording; every figure comes from the loaded portfolio
and the assumptions in use. Offer designs (1.5% everyday rate, $1,500 a
quarter, $25 minimum, 700+ credit score) are illustrative examples, as in
rewards_app/lib/strategy_table.py.
"""
from __future__ import annotations

import re
from html import escape
from math import factorial

import numpy as np
import pandas as pd
import streamlit as st

from rewards_app.lib import group_story as G, state as S, strategy_table as ST, theme as T
from engine.rewards import assumptions as A, model as M, segments as SG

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


def account_values(t: pd.DataFrame, cfg: dict, levers: dict) -> pd.DataFrame:
    """Each strategy's value for each account in a reward group (accounts x
    strategies): model.lever_values' Shapley split, kept per account instead
    of summed per group, with the model's own formulas (model._inputs,
    model._lines). A row adds up to the account's change under model.apply;
    a group's column sums are model.lever_values."""
    m = cfg["portfolio"]["behavioural_response_multiplier"]
    s_all = t[t["segment"].isin(A.SEGMENTS)]
    out = pd.DataFrame(0.0, index=s_all.index, columns=A.LEVERS)
    for seg in A.SEGMENTS:
        s = s_all[s_all["segment"] == seg]
        on = [k for k in A.LEVERS if levers[k][seg] != 0]
        if s.empty or not on:
            continue
        x, n, zero = M._inputs(s, cfg), len(on), np.zeros(len(s))
        v = []
        for mask in range(2 ** n):
            L = {k: zero for k in A.LEVERS}
            L.update({k: np.full(len(s), float(levers[k][seg])) for i, k in enumerate(on) if mask >> i & 1})
            v.append(np.asarray(M._lines(x, cfg, L, m)["fully_loaded_profit"], dtype=float))
        weight = [factorial(j) * factorial(n - j - 1) / factorial(n) for j in range(n)]
        for i, k in enumerate(on):
            out.loc[s.index, k] = sum(weight[bin(mask).count("1")] * (v[mask | 1 << i] - v[mask])
                                      for mask in range(2 ** n) if not mask >> i & 1)
    return out


def year_one(values: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Each strategy's value times its year-1 share (model.year_one, per account)."""
    return values.mul(pd.Series({k: cfg["lever_timing"][k]["year1_share"] for k in A.LEVERS}), axis=1)


def recovered(t: pd.DataFrame, cfg: dict, levers: dict) -> pd.Series:
    """Recovered, year 1, for every screened account (0 for Unassigned)."""
    s = t[t["screened"]]
    return year_one(account_values(t, cfg, levers), cfg).sum(axis=1).reindex(s.index, fill_value=0.0)


def rows(t: pd.DataFrame, post: pd.DataFrame, scn: str) -> pd.DataFrame:
    """Every screened account for the table, indexed by account, largest loss first."""
    s = t[t["screened"]]
    c = S.cfg()
    change = post.loc[s.index, "fully_loaded_profit"] - s["fully_loaded_profit"]
    return pd.DataFrame({
        "customer": s["customer"], "segment": s["segment"], "segment_name": s["segment"].map(S.seg_label),
        "program": s["program"], "programme": s["program"].map(S.program_label), "plan": s["segment"].map(PLANS),
        "profit": s["fully_loaded_profit"], "change": change, "recovered": recovered(t, c, A.levers_for(c, scn)),
        "leave": post.loc[s.index, "attrition"],
    }, index=s.index).sort_values("profit")


def recovered_header(scn: str) -> str:
    return f"Recovered, year 1 ({scn.capitalize()})"


# ------------------------------------------------------------ helpers shared by the pop-ups
def _plain(text) -> str:
    """A rule's threshold or value in words: '>= 10' -> 'at least 10', no table names."""
    s = re.sub(r"\s*\(Table\d+\)", "", str(text)).replace("$-", T.MINUS + "$").replace("/yr", " a year")
    for sign, word in ((">=", "at least"), ("<=", "at most"), (">", "more than"), ("<", "under")):
        s = re.sub(sign + r"\s*", word + " ", s)
    return s.replace(" OR ", ", or ")


def _met(b: bool):
    return ("Met", "") if b else ("Not met", "neg")


def _screen_table(trace: dict) -> str:
    """The screen: each test with this card's value."""
    return T.table_html([("Test", "l"), ("This card", "l"), ("Result", "l")],
                        [[(f"{_plain(r['rule'])}: {_plain(r['threshold'])}", "plain"), (_plain(r["actual"]), "plain"),
                          _met(r["met"])] for r in trace["screen"]],
                        first="plain", widths=["62%", "22%", "16%"], wrap=True)


def _rules_table(trace: dict, only: str | None = None) -> str:
    """The group rules in priority order, with this card's own values; the
    first group whose rules are all met is the card's group."""
    body = []
    for sgt in trace["segments"]:
        if only and sgt["segment"] != only:
            continue
        name = escape(S.seg_label(sgt["segment"])) + (" <b>(this card's group)</b>"
                                                       if trace["assigned"] == sgt["segment"] else "")
        rule = "<br>".join(escape(f"{_plain(r['rule'])}: {_plain(r['threshold'])}") for r in sgt["rules"])
        card = "<br>".join(escape(_plain(r["actual"])) + (": Met" if r["met"] else ': <span class="neg">Not met</span>')
                           for r in sgt["rules"])
        body.append([(T.Raw(name), "plain"), (T.Raw(rule), "plain"), (T.Raw(card), "plain"),
                     "Qualifies" if sgt["all_met"] else ("Does not qualify", "neg")])
    return T.table_html([("Group", "l"), ("Rule", "l"), ("This card", "l"), ("Result", "l")], body,
                        first="plain", widths=["18%", "40%", "26%", "16%"], wrap=True)


def _title(text: str) -> None:
    T.html(f'<div class="pi-card-title" style="margin-top:18px">{escape(text)}</div>')


def _para(text: str) -> None:
    T.html(f'<div style="font-size:14px;line-height:22px;color:{T.INK};margin-top:6px">{text}</div>')


def _values(acct: str, t: pd.DataFrame, scn: str) -> pd.Series:
    """This account's value per strategy, a year."""
    c = S.cfg()
    v = account_values(t.loc[[acct]], c, A.levers_for(c, scn))
    return v.loc[acct] if acct in v.index else pd.Series(0.0, index=A.LEVERS)


def _recovered(acct: str, t: pd.DataFrame, post: pd.DataFrame, scn: str) -> float:
    return float(year_one(_values(acct, t, scn).to_frame().T, S.cfg()).sum(axis=1).iloc[0])


def _for_customer(k: str, row: pd.Series, setting: float, tight: bool) -> str:
    """What strategy `k` means for this card, from its own data and the group's setting."""
    spend, reward = row["spend"], row["reward"]
    if k == "earn_rate_reduction_pp":
        return (f"This card earns {row['earn_rate']:.2%} on purchases today. From [date], future purchases earn "
                f"{max(row['earn_rate'] - setting, 0):.2%} (−{setting * 100:.2f} points). Rewards already earned are "
                "not affected.")
    if k == "excluded_spend_share":
        return ("No points on wallet top-ups, money transfers, cash-like purchases, tax or gambling, and a reduced 0.5% "
                f"on rent and utilities. The plan assumes about {T.pct(setting, 0)} of this group's rewarded spending "
                f"stops earning: about {T.whole(spend * setting)} of this customer's {T.whole(spend)} a year. Today "
                f"{T.pct(row['flagged_spend_share'], 0)} of their spending is on cash-like payments.")
    if k == "bonus_category_cap_cut":
        cap = ("3% on grocery, gas and dining up to $1,500 a quarter, then 1%." if tight else
               "2% on grocery, gas and dining up to $6,000 a year, then 1%.")
        cat = row["bonus_category_spend"]
        reach = ("well above the $6,000 a year the cap covers" if cat > 6_000 else
                 "under the $6,000 a year the cap covers, so the cap barely touches them")
        return (f"{cap} This customer spends {T.whole(cat)} a year in those categories "
                f"({T.pct(row['bonus_category_share'], 0)} of their spending), {reach}. The plan assumes the cap "
                f"removes about {ST.about(setting, {**ST.SHARES, 0.2: 'a fifth'})} of this group's rewards.")
    if k == "redemption_steering_cut":
        return ("Cash and statement credit stay at full value; merchandise is repriced to 0.7–0.8 cents a point, with "
                f"a $25 minimum for cash and statement credit by default. This card's rewards cost {T.whole(reward)} "
                f"a year today; each point redeemed gets about {T.pct(setting, 0)} cheaper for the bank.")
    if k == "annual_fee_increase_usd":
        first = (" This card is under a year old, so not before its first anniversary." if row["tenure_months"] < 12
                 else "")
        return f"A ${setting:,.0f} annual fee, charged at the card's anniversary, with the right to say no.{first}"
    if k == "merchant_funded_share":
        return ('Offers switched on in the app, such as "10% back, up to $15, at [shop]". Shops are expected to pay '
                f"about {T.pct(setting, 0)} of this customer's reward cost, about {T.whole(reward * setting)} a year. "
                "Nothing is taken away.")
    if k == "product_change_share":
        return ('An offer to move to the no-fee "Everyday" card: 1% on everything, an interest rate 2 points lower, the '
                f"same account, limit and history. About {G.one_in(setting)} customers in this group are expected to "
                "move, so the value is weighted by that chance.")
    if k == "revolving_balance_uplift":
        return ("A balance transfer at 3.99% for 12 months (3% fee) or instalments on purchases of $250+, if their "
                f"credit score is 700+. This customer carries {T.whole(row['revolving_balance'])} of interest-earning "
                f"balance today; the offer aims to raise it by about {T.pct(setting, 0)}.")
    if row["signup_bonus"] > 0.5:
        return (f"This customer's sign-up bonus cost {T.whole(row['signup_bonus'])} in the last 12 months. The new "
                "rules ($200 after $4,000 in 6 months, one bonus per card family every 4 years, none after 5+ new "
                "cards in 2 years, taken back if the card closes within 12 months) cut this group's bonus cost by "
                f"about {T.pct(setting, 0)}.")
    return ("This customer had no sign-up bonus in the last 12 months, so the new rules save nothing on this card; "
            "they shape future sign-ups.")


def _used(seg: str, levers: dict) -> list[str]:
    return [k for k in ST.LEVERS if levers[k][seg]] if seg != "unassigned" else []


def _strategies_table(acct: str, t: pd.DataFrame, scn: str) -> None:
    """The strategies for this customer: what each means for this card and
    what it is worth, with a total row."""
    c = S.cfg()
    seg = t.loc[acct, "segment"]
    levers = A.levers_for(c, scn)
    used = _used(seg, levers)
    if not used:
        T.html('<div class="pi-callout" style="margin-top:14px">No reward change for this card: its loss is not a '
               "rewards problem, so it is passed to the credit risk and operations teams.</div>")
        return
    timing = c["lever_timing"]
    mine = _values(acct, t, scn)
    mine_y1 = year_one(mine.to_frame().T, c).iloc[0]
    row = t.loc[acct]
    tight = lambda k: float(levers[k][seg]) >= max(float(x) for x in levers[k].values())  # noqa: E731
    order = sorted(used, key=lambda k: -mine[k])
    _title(f"The strategies for this customer, {scn.capitalize()}")
    T.html(T.table_html(
        [("Strategy", "l"), ("What changes for this customer", "l"), ("When the money comes in", "l"),
         ("Rules we must follow", "l"), ("Worth a year for this customer", "r"), ("Year 1", "r")],
        [[ST.NAMES[k], _for_customer(k, row, float(levers[k][seg]), tight(k)),
          f"Starts month {timing[k]['months_to_start']:g}; full value by month "
          f"{timing[k]['months_to_full_value']:g}; {timing[k]['year1_share']:.0%} in year 1",
          ST.RULES[k], T.money_cell(mine[k], plus=True), T.money_cell(mine_y1[k], plus=True)]
         for k in order]
        + [["All strategies for this customer", "", "", "", T.money_cell(mine[used].sum(), plus=True),
            T.money_cell(mine_y1[used].sum(), plus=True)]],
        wrap=True, total=True, widths=["14%", "31%", "15%", "18%", "11%", "11%"]))
    T.html('<div class="pi-note" style="margin-top:8px">Each value is what that strategy adds to this card\'s '
           "profit: its share of the card's change, what it adds on top of the others averaged over every order "
           "they could be switched on in (the same method as the group totals). The rows add up to the card's "
           "full yearly change, and the year-1 column to \"Recovered in year 1\". Expected values: they allow for "
           "the chance the customer leaves.</div>")


# ------------------------------------------------------------ customer pop-up
PL_LINES = [("Interchange (the shop fee)", "interchange", "interchange"),
            ("Net interest (after funding)", "net_interest", "net_interest"),
            ("Promo cost on new balance", None, "promo_cost"), ("Annual fee", "annual_fee", "annual_fee"),
            ("Other fees", "other_fee", "other_fee"), ("Reward cost", "reward", "reward"),
            ("Sign-up bonus", "signup_bonus", "signup_bonus"), ("Credit loss", "credit_loss", "credit_loss"),
            ("Variable operating cost", "variable_opex", "variable_opex"), ("Capital", "capital", "capital"),
            ("Contribution of a card moved to the simpler card", None, "migrated_contribution"),
            ("Fixed cost (held constant)", "fixed_cost", "fixed_cost"),
            ("Card profit after every cost", "fully_loaded_profit", "fully_loaded_profit"),
            ("Profit from the customer's other products", "noncard_profit", "noncard_profit"),
            ("Profit including other products", "relationship_adjusted_profit", "relationship_adjusted_profit")]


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
        ("Annual spend", T.whole(row["spend"]), None, T.BLUE),
        ("Card profit, 12 months", T.whole(row["fully_loaded_profit"]), None, T.BURNT,
         "neg" if row["fully_loaded_profit"] < 0 else ""),
    ])
    T.kpis([
        ("Earn rate vs. shop fee", f"{row['earn_rate']:.2%} / {ic:.2%}" if pd.notna(ic) else "n/a",
         "what the card pays in rewards / what shops pay the bank", T.NAVY),
        ("Months paid in full", f"{row['paid_in_full_months']:.0f} of 12", None, T.ORANGE),
        ("Tenure", f"{row['tenure_months']:.0f} months", None, T.BLUE),
        ("Reward cost a year", T.whole(row["reward"] + row["signup_bonus"]), "including any sign-up bonus", T.BURNT),
    ])
    trace = SG.segment_trace(t, acct, S.cfg())
    _title("Why this card was selected")
    T.html(_screen_table(trace))
    _title("Segment rules, in priority order")
    T.html('<div class="pi-note" style="margin-top:4px">The first group whose rules are all met is the card\'s group; '
           "cards that meet none are Unassigned.</div>" + _rules_table(trace))
    if not seg:
        T.html('<div class="pi-callout" style="margin-top:14px">Not in the screened population, so no reward strategy '
               "is valued for this account.</div>")
        return
    p = post.loc[acct]
    _title(f"What the card earns and costs a year: today vs. {scn.capitalize()}")
    T.html('<div class="pi-note" style="margin-top:4px">With the plan, figures are expected values (they allow for the '
           "chance the customer leaves or spends less), not a prediction. Costs are shown as positive amounts.</div>")
    T.html(T.table_html([("Line", "l"), ("Today (measured)", "r"), (scn.capitalize(), "r"), ("Change", "r")],
                        [[n, T.money_cell(row[b] if b else 0.0), T.money_cell(p[a]),
                          T.money_cell(p[a] - (row[b] if b else 0.0), plus=True)] for n, b, a in PL_LINES],
                        widths=["46%", "18%", "18%", "18%"]))
    _strategies_table(acct, t, scn)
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
    row, p = t.loc[acct], post.loc[acct]
    seg = row["segment"]
    levers = A.levers_for(c, scn)
    story = {r["key"]: r for r in G.rows(t, sm, levers, c["thresholds"])}[seg]
    recovered = _recovered(acct, t, post, scn)
    T.html(f'<div style="display:flex;align-items:center;gap:12px">{T.pill("recommendation")}'
           f'<b style="font-size:20px;color:{T.NAVY}">{escape(PLANS[seg])}</b></div>'
           f'<div class="pi-note" style="margin-top:6px">For customer {escape(str(row["customer"]))} in '
           f'{escape(S.seg_label(seg))}, {scn.capitalize()} plan.</div>')
    T.kpis([
        ("Card profit today, 12 months", T.whole(row["fully_loaded_profit"]), None, T.BURNT,
         "neg" if row["fully_loaded_profit"] < 0 else ""),
        ("Annual spend", T.whole(row["spend"]), escape(S.program_label(row["program"])), T.NAVY),
        ("Recovered in year 1", T.whole(recovered, plus=True), "first 12 months, notice included", T.BLUE),
        (f"Full yearly value, {scn.capitalize()}",
         T.whole(p["fully_loaded_profit"] - row["fully_loaded_profit"], plus=True),
         f"chance of leaving {T.pct(p['attrition'])}", T.ORANGE),
    ])
    _title("The problem")
    _para(escape(story["why"]))
    _title("Who is in this group")
    _para(escape(story["who"]))
    if seg != "unassigned":
        T.html('<div class="pi-note" style="margin-top:8px">This customer against the group\'s rules:</div>'
               + _rules_table(SG.segment_trace(t, acct, c), only=seg))
    _title("What we change for this group")
    _para(escape(story["do"]))
    used = _used(seg, levers)
    _strategies_table(acct, t, scn)
    _title("How to put it in place")
    if used:
        timing = c["lever_timing"]
        steps = sorted(used, key=lambda k: (timing[k]["months_to_start"], ST.LEVERS.index(k)))
        T.html('<ol style="margin:8px 0 0 0;padding-left:22px;font-size:14px;line-height:22px">'
               + "".join(f"<li><b>Month {timing[k]['months_to_start']:g}:</b> {escape(STEPS[k])}</li>" for k in steps)
               + "</ol>")
    else:
        _para("No reward change. Pass these cards to the credit risk and operations teams: check each card's credit "
              "loss, fraud and servicing cost, and route it to the strategy that fixes that cost. Nothing is "
              "recovered here from rewards.")
    _title("Example: this customer")
    _para(_example(acct, t, post, scn, recovered))
    _title(f"What happens to the whole group, {scn.capitalize()}")
    _para(escape(story["happens"]))
    T.html(f'<div class="pi-callout" style="margin-top:14px"><b>Watch-out:</b> {escape(WATCH[seg])}</div>')
    S.caveat()
