"""The routed strategy pop-up: clicking a strategy name in the customer
economics table (app/lib/customer_table.py) opens, for that customer,

  1 why this strategy was recommended      4 how to put it in place
  2 what makes the customer unprofitable   5 what it could be worth
  3 how the strategy fixes it

Every figure comes from the engine. The routing reason is the engine's own
(engine/core/routing.py); the customer's value is the lever module's own
customer_contributions() on this customer's worklist row, under the cautious
(low), base and optimistic (high) assumptions of
engine/config/lever_assumptions.json - the same per-customer figure the
lever pages show, which audit_lever_estimates.py checks sums to the lever's
total. Nothing here re-implements a lever formula.
"""
from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from app.lib import customer_detail as CD, theme as T
from engine.core import routing as ROUTING
from engine.levers import l1_rewards, l2_lines, l3_pricing, l4_cost_to_serve

K = "Masked Customer Number"
NEP = "trailing_12m_net_economic_profit"
MODULES = {"L1": l1_rewards, "L2": l2_lines, "L3": l3_pricing, "L4": l4_cost_to_serve}
COSTS = [("reward_expense", "Rewards"), ("funding_cost", "Funding"), ("credit_cost", "Credit loss"),
         ("cost_to_serve", "Cost to serve"), ("capital_cost", "Capital")]

# Plain names for the lever modules' value components.
COMPONENTS = {
    "group1_programme_saving": "Lower reward cost",
    "fee_revenue": "Annual fee from customers who accept",
    "downgrade_reward_saving": "Lower reward cost from downgrades",
    "closure_card_profit_lost": "Card profit lost from closures",
    "decrease_credit_loss_avoided": "Credit loss avoided on the cut line",
    "decrease_liquidity_avoided": "Liquidity cost freed",
    "decrease_slr_capital_freed": "Capital freed",
    "increase_interest": "Interest on the extra balance",
    "increase_funding_cost": "Funding the extra balance",
    "increase_extra_credit_loss": "Extra credit loss",
    "increase_extra_slr_capital": "Capital held on the added line",
    "reactivation_net": "Card profit from reactivation",
    "dormant_rightsizing": "Dormant line right-sizing",
    "extra_interest": "Extra interest, year 1",
    "card_profit_lost": "Card profit lost if the customer leaves",
    "notice_cost": "Change-in-terms notice",
    "calls_to_self_service": "Calls moved to self-service",
    "paper_to_electronic": "Paper statements moved to e-statements",
    "outreach_cost_year1": "Outreach, year 1 only",
}
# Components that price a customer leaving after the change (-share leaving x card profit).
LEAVER_COMPONENTS = ("card_profit_lost", "closure_card_profit_lost")
# The cost names in a routing reason, and the full-cost denominator routing divides by
# (engine/core/routing.py: total_cost).
ROUTING_COLUMNS = {"reward_expense": "reward_expense", "funding_cost": "funding_cost",
                   "credit_cost": "credit_cost", "capital_cost": "capital_cost",
                   "servicing cost this customer caused": "cost_to_serve_marginal"}
ROUTING_DENOMINATOR = ["reward_expense", "funding_cost", "credit_cost", "cost_to_serve_marginal",
                       "cost_to_serve_fixed_allocated", "capital_cost"]


# ------------------------------------------------------------------ data

def worklist_row(result: dict, code: str, cid: str) -> pd.Series | None:
    """This customer's row in the lever's worklist, merged with the customer
    view (worklist columns win on a name clash) - as the lever pages do."""
    wl = result["worklists"].get(code)
    if wl is None or not len(wl):
        return None
    hit = wl[wl[K] == cid]
    if hit.empty:
        return None
    cv = result["customer_view"]
    cols = [c for c in cv.columns if c == K or c not in wl.columns]
    return hit.merge(cv.loc[cv[K] == cid, cols], on=K, how="left").iloc[0]


def customer_value(result: dict, code: str, row: pd.Series) -> dict | None:
    """{scenario: contributions Series} for this one customer, or None when the
    lever has no per-customer valuation in this result."""
    size = result["sizes"].get(code)
    if code not in MODULES or size is None or not size.has_scenarios:
        return None
    try:
        return {s: MODULES[code].customer_contributions(pd.DataFrame([row]), size.inputs,
                                                        size.assumptions_used, s).iloc[0]
                for s in ("low", "base", "high")}
    except KeyError:
        return None


def _pct(v) -> str:
    return f"{float(v):.0%}"


def _money(v: float) -> str:
    """Whole dollars, or cents when under $10 (an outreach cost of $0.50 is not $0)."""
    v = float(v)
    if abs(v) >= 10 or v == 0:
        return T.whole(v)
    return f"{T.MINUS if v < 0 else ''}${abs(v):,.2f}"


def _share(v: float, total: float) -> str:
    s = v / total
    return "under 1%" if 0 < s < 0.005 else f"{s:.0%}"


def _a(result: dict, code: str, key: str, scenario: str = "base"):
    a = result["sizes"][code].assumptions_used[key]
    return a[scenario] if isinstance(a, dict) and scenario in a else a


# ------------------------------------------------------------------ text

def why(code: str, r: pd.Series, wrow: pd.Series | None) -> str:
    """Why routing chose this strategy, from the engine's own reason."""
    reason = "" if T.is_na(r.get("routing_reason")) else str(r["routing_reason"])
    bar = f"{ROUTING.DOMINANCE_THRESHOLD:.0%}"
    rule = (f"Each loss-making customer is sent to the strategy that targets their largest cost, "
            f"provided that cost is at least {bar} of everything they cost the bank.")
    if code == "COLLECTIONS":
        dpd = float(r.get("latest_days_past_due") or 0)
        if r.get("collections_status") == "CHARGED_OFF":
            return (f"This account has been charged off ({dpd:.0f} days past due at the latest cycle). The loss "
                    "is final, so it is set aside before routing and no strategy is applied, whatever its "
                    "largest cost.")
        return (f"This account is {dpd:.0f} days past due, which puts it in collections. It is set aside "
                "before routing and no strategy is applied, whatever its largest cost.")
    if code == "CARD_CLOSED":
        return ("This customer has no card open at the latest cycle. The strategies act on an open card, so "
                "the customer is set aside before routing and no strategy is applied, whatever their largest "
                "cost.")
    if code == "STRUCTURAL":
        m = re.search(r"largest: (.+?) at (\d+%)", reason)
        if m:
            # The reason rounds to whole percent (39.8% reads "40%"); show the exact share.
            col = ROUTING_COLUMNS.get(m[1])
            total = sum(float(r[c]) for c in ROUTING_DENOMINATOR)
            share = f"{float(r[col]) / total:.1%}" if col and total > 0 else m[2]
            return (f"{rule} For this customer no cost line reaches {bar}: the largest, "
                    f"{CD.FRIENDLY.get(m[1], m[1]).lower()}, is {share}. The loss is spread across "
                    "several costs, so no single strategy fixes it.")
        m = re.match(r"(.+?) dominant at (\d+%)", reason)
        if m:
            return (f"{rule} For this customer the largest cost is {CD.FRIENDLY.get(m[1], m[1]).lower()} "
                    f"at {m[2]}, and no strategy targets that cost for a single customer.")
        return f"{rule} {T.wording(reason)}"
    m = re.match(r"credit-cost dominant \((\d+%)\), priced in line with peers", reason)
    if m:
        return (f"{rule} Credit loss is {m[1]} of this customer's cost, and their rate is in line with "
                "customers of the same credit score band. Pricing is not the problem; the size of the "
                "credit line they could lose is. So the strategy works on the line, not the rate.")
    m = re.match(r"credit-cost dominant \((\d+%)\) and charged APR is ([\d.]+) pts below the (.+?) peer median",
                 reason)
    if m:
        return (f"{rule} Credit loss is {m[1]} of this customer's cost, and their rate is {m[2]} points "
                f"below the median for the {T.band_label(m[3])} credit score band. The rate does not pay "
                "for the risk, so the strategy works on the price.")
    m = re.match(r"(.+?) dominant at (\d+%) of total cost", reason)
    if m:
        what = CD.FRIENDLY.get(m[1], m[1])
        return f"{rule} {what} is {m[2]} of this customer's cost, the largest single cost line."
    return f"{rule} {T.wording(reason)}"


def fix(code: str, r: pd.Series, wrow: pd.Series | None, result: dict) -> str:
    """How the strategy addresses the problem, for this customer's action."""
    if code == "COLLECTIONS":
        gross, rec = r.get("gross_charge_off_usd"), r.get("recoveries_usd")
        recorded = ""
        if not T.is_na(gross) and float(gross) > 0:
            recorded = (f" On record: {T.whole(float(gross))} charged off and {T.whole(float(rec or 0))} "
                        "recovered so far.")
        return ("Changing the line, the rate, the rewards or the servicing channel cannot recover money "
                "that is already in default. The account belongs to the collections team, and its loss "
                "stays in the portfolio total on the collections-and-recovery line, not in the loss a "
                "strategy is asked to fix." + recorded)
    if code == "CARD_CLOSED":
        return ("With the card closed there is no line, rate, reward or card servicing left to change. The "
                "card's past results and any deposit or loan stay in the portfolio total, not in the loss a "
                "strategy is asked to fix.")
    if code == "STRUCTURAL":
        return ("No customer-level action is expected to remove this loss. It is part of the structural "
                "floor the Executive summary reports: customers who cost more than they earn whatever "
                "the bank does to them individually.")
    if wrow is None:
        if code == "L3":
            months = float(r["Customer Tenure Years"]) * 12
            return (f"Repricing would bring the rate up to the peer median, but this account is "
                    f"{months:.0f} months old. The CARD Act blocks a rate increase in the first year, so "
                    "the account is not on the repricing list yet and no change is proposed today.")
        return "This customer is not on the strategy's worklist, so no change is proposed."
    action = str(wrow["action"])
    if action == "REVIEW_REWARD_PROGRAM_COST":
        return (f"This customer's rewards cost <b>{T.whole(r['reward_expense'])}</b> a year. The strategy "
                f"reviews the reward programme they are on (earn rates, caps, bonus categories) so the "
                f"programme costs less; the base case assumes a "
                f"{_pct(_a(result, 'L1', 'group1_reward_reduction'))} lower reward cost.")
    if action == "DECREASE_LIMIT":
        ch = l2_lines.proposed_change(wrow, result["sizes"]["L2"].assumptions_used)
        if ch["proposed_limit"] >= ch["current_limit"]:
            return (f"The aim is to shrink the credit line this customer could lose. But they already use "
                    f"most of their <b>{T.whole(ch['current_limit'])}</b> limit (peak "
                    f"{_pct(wrow['peak_utilization_12m'])}), and the limit rule keeps enough room for the "
                    "highest balance they have used and a year's spending. So the rule proposes no cut, and "
                    "an automatic limit change frees nothing. The exposure needs a credit-risk review of "
                    "the account instead.")
        return (f"Cut the credit limit from <b>{T.whole(ch['current_limit'])}</b> to "
                f"<b>{T.whole(ch['proposed_limit'])}</b>. The new limit still covers the highest balance "
                "this customer has used, with room to spare, and a year's spending, so their normal use is "
                "untouched. A smaller unused line means less to lose if they default, and less liquidity "
                "and capital the bank must hold against it.")
    if action == "INCREASE_LIMIT":
        ch = l2_lines.proposed_change(wrow, result["sizes"]["L2"].assumptions_used)
        return (f"Raise the credit limit from <b>{T.whole(ch['current_limit'])}</b> to "
                f"<b>{T.whole(ch['proposed_limit'])}</b>. This customer runs close to their limit "
                f"({_pct(wrow['peak_utilization_12m'])} at the peak); the base case assumes they use "
                f"{_pct(_a(result, 'L2', 'headroom_used'))} of the extra room, and the interest on it is "
                "set against its funding, credit loss and capital.")
    if action == "HOLD_LIMIT_RISK_REVIEW":
        return (f"This customer runs close to their <b>{T.whole(wrow['current_limit'])}</b> limit (peak "
                f"{_pct(wrow['peak_utilization_12m'])}) and would otherwise qualify for an increase. But the "
                "relationship is below cost and credit loss is its largest cost, so more room would add to "
                "the problem. The limit is held, with no increase and no cut, and the account goes to a "
                "credit-risk review with an offer to help pay the balance down.")
    if action == "REACTIVATION_CAMPAIGN":
        return ("Run a reactivation campaign before any limit cut: get the idle card back into use so it "
                "earns its keep.")
    if action == "REPRICE_TO_PEER_MEDIAN":
        rev = float(wrow["latest_purchase_balance"]) * (1 - float(wrow["transactor_share_12m"]))
        text = (f"Raise the rate from <b>{wrow['current_apr']:.2f}%</b> to the peer median "
                f"<b>{wrow['target_apr']:.2f}%</b>, so the price matches the risk. The new rate applies to new "
                "transactions only, so the gain builds up as the balance turns over.")
        if rev <= 0:
            text += (" This customer pays in full, so there is no interest to gain: the account is flagged "
                     "but not targeted.")
        return text
    calls = int(wrow.get("avoidable_calls", 0) or 0)
    paper = int(wrow.get("paper_statements", 0) or 0)
    calls_12 = float(wrow.get("annual_avoidable_calls_t12", 0) or 0)
    paper_12 = float(wrow.get("annual_paper_statements_t12", 0) or 0)
    recent = (f" In the last 12 months: {calls_12:.0f} avoidable calls and {paper_12:.0f} paper statements. "
              "Only those count toward the value below.")
    if action == "ENABLE_SELF_SERVICE":
        return (f"This customer made <b>{calls}</b> avoidable calls (billing, rewards, rate) over the data "
                "window. Showing them how to do these in the app or online moves the contact to a channel "
                "that costs a fraction of a call." + recent)
    if action == "MIGRATE_TO_DIGITAL_STATEMENTS":
        return (f"This customer received <b>{paper}</b> paper statements over the data window. Moving them "
                "to e-statements removes print and postage cost." + recent)
    if action == "REVIEW":
        return (f"Servicing this customer caused is their largest cost, but no single avoidable activity "
                f"crosses the self-service or e-statement thresholds ({calls} avoidable calls, {paper} paper "
                "statements over the data window). The account needs a servicing review to find what is "
                "driving the contacts." + recent)
    return T.wording(str(wrow.get("reason", "")))


def steps(code: str, r: pd.Series, wrow: pd.Series | None) -> list[str]:
    """How to put the strategy in place, with the safeguards the lever page lists."""
    if code == "COLLECTIONS":
        if r.get("collections_status") == "CHARGED_OFF":
            return ["Take no strategy action: the account is charged off.",
                    "Leave it with the recovery process (in-house recovery, an agency, or a debt sale).",
                    "Track recoveries against the charge-off on record."]
        return ["Take no strategy action while the account is in collections.",
                "Leave it with the collections team: settlement, a hardship or workout plan, or "
                "charge-off at 180 days past due.",
                "If the customer catches up, the account returns to routing at the next run."]
    if code == "CARD_CLOSED":
        return ["Take no card strategy action: the customer has no open card.",
                "Keep serving any deposit or loan as usual.",
                "If the customer opens a card again, they return to routing at the next run."]
    if code == "STRUCTURAL":
        return ["Take no customer-level action: no strategy is estimated to fix this loss.",
                "Keep the account on its current terms and count it in the structural floor.",
                "Address shared costs (servicing overhead, capital, funding) at portfolio level, not "
                "customer by customer."]
    if wrow is None:
        if code == "L3":
            return ["Do not change the rate now: the CARD Act blocks an increase in the first year "
                    "(Reg Z, 12 CFR 1026.55).",
                    "Re-check the account once it is past 12 months; it then joins the repricing list "
                    "if it is still priced below its peers."]
        return ["No action: the customer is not on the worklist."]
    action = str(wrow["action"])
    if action == "REVIEW_REWARD_PROGRAM_COST":
        return ["Review the reward programme behind this customer's earn: rates, caps and bonus categories.",
                "Design the change for the programme, not for this one customer, and check it treats "
                "protected groups consistently (ECOA / Reg B).",
                f"Give {int(wrow.get('notice_days_required', 45))} days' notice of any changed terms, and "
                "honour the customer's right to reject (Reg Z, 12 CFR 1026.9).",
                "Pilot with a test group against a control group before a full roll-out.",
                "Track reward cost, spend and closures monthly against the control."]
    if action == "DECREASE_LIMIT" and float(l2_lines.decrease_target_limit(pd.DataFrame([wrow])).iloc[0]) \
            >= float(wrow["current_limit"]):
        return ["Do not cut the limit automatically: the limit rule proposes no change for this account.",
                "Refer the account to credit risk to review the exposure (payment history, balance trend, "
                "any hardship signals).",
                "If the review leads to a decrease, send the adverse-action notice first (ECOA / Reg B, "
                "12 CFR 1002.9) and follow the limit-reduction rules (Reg Z, 12 CFR 1026.9(g)(4)).",
                "Document the reason for whatever is decided."]
    if action == "DECREASE_LIMIT":
        return ["Confirm the proposed limit against the customer's recent balances and spending.",
                "Send the adverse-action notice before the change takes effect (ECOA / Reg B, 12 CFR 1002.9) "
                "and follow the limit-reduction rules (Reg Z, 12 CFR 1026.9(g)(4)).",
                "Document the reason for the decision.",
                "Apply the new limit and watch balances and payments for the next few cycles.",
                "Check who is cut against the fair-lending tests on Governance & fairness."]
    if action == "INCREASE_LIMIT":
        return ["Confirm the customer is in good standing and the increase passes credit policy.",
                "Document the reason for the increase (no adverse-action notice is needed).",
                "Apply the new limit and track the balance, payments and losses over the next cycles.",
                "Check who is raised against the fair-lending tests on Governance & fairness."]
    if action == "HOLD_LIMIT_RISK_REVIEW":
        return ["Keep the limit where it is: no increase and no cut (no notice is needed).",
                "Refer the account to credit risk to review the exposure (payment history, balance trend, "
                "any hardship signals).",
                "Offer balance-paydown help or a payment plan.",
                "If the review leads to a decrease, send the adverse-action notice first (ECOA / Reg B, "
                "12 CFR 1002.9) and follow the limit-reduction rules (Reg Z, 12 CFR 1026.9(g)(4)).",
                "Document the reason for whatever is decided."]
    if action == "REACTIVATION_CAMPAIGN":
        tactics = str(wrow.get("suggested_engagement_tactics", "") or "")
        return [T.wording(t.strip()) for t in tactics.split(";") if t.strip()] or ["Run a reactivation campaign."]
    if action == "REPRICE_TO_PEER_MEDIAN":
        return ["Confirm the account is past its first year (Reg Z, 12 CFR 1026.55).",
                f"Send a {int(wrow.get('notice_days_required', 45))}-day change-in-terms notice "
                "(Reg Z, 12 CFR 1026.9(c)(2)).",
                "Apply the new rate to new transactions only; the existing balance keeps the old rate "
                "(Reg Z, 12 CFR 1026.55(b)).",
                "Run a fair-lending review of the repricing list and a champion/challenger test before "
                "a broad roll-out.",
                "Re-evaluate the increase at least every six months (Reg Z, 12 CFR 1026.59)."]
    if action in ("ENABLE_SELF_SERVICE", "MIGRATE_TO_DIGITAL_STATEMENTS", "REVIEW"):
        out = []
        if action == "ENABLE_SELF_SERVICE":
            out += ["Look at why this customer calls (billing, rewards, rate) and point them to the app or "
                    "online pages that answer those questions.",
                    "Contact them once by their preferred digital channel; no notice is needed for this."]
        elif action == "MIGRATE_TO_DIGITAL_STATEMENTS":
            out += ["Ask the customer to switch to e-statements and get their consent before stopping paper "
                    "(E-SIGN Act, 15 U.S.C. 7001(c); Reg Z, 12 CFR 1026.5(a)(1)(iii))."]
        else:
            out += ["Review this customer's servicing history (calls, disputes, digital sessions) to find "
                    "what drives the cost.",
                    "Apply self-service or e-statements if the review finds a fit."]
        out += ["Keep paper and phone service for anyone who needs it (UDAAP; accessibility).",
                "Track their call and statement volumes over the next 12 cycles."]
        return out
    return []


# ------------------------------------------------------------------ pop-up

def render(result: dict, cid: str) -> None:
    cv = result["customer_view"]
    r = cv.loc[cv[K] == cid].iloc[0]
    code = r["routed_lever"]
    if T.is_na(code):
        T.html(f'<div class="pi-note">{cid} is not losing money, so no strategy is recommended.</div>')
        return
    code = str(code)
    wrow = worklist_row(result, code, cid)
    nep = float(r[NEP])

    T.html(f'<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">'
            f'<span style="font-size:26px;font-weight:700;color:{T.NAVY}">{T.strategy(code)}</span>'
            f'{T.pill("recommendation")}</div>'
            f'<div style="font-size:14px;color:{T.MUTED};margin-top:6px">For customer <b style="color:{T.NAVY}">'
            f'{cid}</b> · {r["Segment"]} · credit score {T.band_label(r["Credit Score Band"])} · '
            f'net profit, 12 months <b style="color:{T.BURNT if nep < 0 else T.NAVY}">{T.whole(nep)}</b></div>')

    # 1 why | 2 the problem
    left, right = st.columns([1, 1], gap="large")
    T.scaled(left).html(_section(1, "Why this strategy was recommended", "measured")
              + f'<div class="pi-sd-text">{why(code, r, wrow)}</div>')
    revenue = float(r["card_revenue"])
    other = float(r["deposit_net_12m"]) + float(r["loan_net_12m"])
    costs = [(name, float(r[col])) for col, name in COSTS]
    total_cost = sum(v for _, v in costs) or 1.0
    top = max([v for _, v in costs] + [1.0])
    largest = max(costs, key=lambda c: c[1])[0]
    bars = "".join(
        f'<div class="lab">{n}</div><div><div class="bar" style="width:{v / top * 100:.1f}%;background:'
        f'{T.BURNT if n == largest else T.ORANGE}"></div></div>'
        f'<div class="val"><b>{T.whole(-v)}</b> · {_share(v, total_cost)}</div>' for n, v in costs)
    T.scaled(right).html(_section(2, "What makes this customer unprofitable", "measured")
               + f'<div class="pi-sd-text">Over the last 12 months the card earned <b>{T.whole(revenue)}</b> '
                 f'and cost <b>{T.whole(total_cost)}</b>; deposits and loans added <b>{T.driver(other)}</b>. '
                 f'Net result: <b>{T.whole(nep)}</b>. The card\'s costs, and each one\'s share:</div>'
               + f'<div class="pi-bars" style="grid-template-columns:110px 1fr 120px">{bars}</div>')

    # 3 how it fixes it | 4 how to put it in place
    left, right = st.columns([1, 1], gap="large")
    T.scaled(left).html(_section(3, "How the strategy fixes it", "recommendation")
              + f'<div class="pi-sd-text">{fix(code, r, wrow, result)}</div>')
    T.scaled(right).html(_section(4, "How to put it in place", "recommendation")
               + '<ol class="pi-sd-steps">' + "".join(f"<li>{s}</li>" for s in steps(code, r, wrow))
               + "</ol>")

    # 5 what it could be worth
    T.html(_value_html(result, code, r, wrow, nep))


def _section(n: int, title: str, kind: str) -> str:
    return (f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px">'
            f'<span class="pi-sd-n">{n}</span><span class="pi-card-title">{title}</span>{T.pill(kind)}</div>')


def _value_html(result: dict, code: str, r: pd.Series, wrow: pd.Series | None, nep: float) -> str:
    head = _section(5, "What it could be worth", "diagnostic")
    size = result["sizes"].get(code)
    whole_book = ""
    if size is not None and size.has_scenarios and code in MODULES:
        sc = size.scenarios
        n = len(result["worklists"][code])
        whole_book = (f"Across all {n:,} customers on this strategy's worklist: "
                      f"<b>{T.short(sc['base']['total_usd'])}</b> a year "
                      f"({T.short(sc['low']['total_usd'])} cautious, {T.short(sc['high']['total_usd'])} "
                      "optimistic).")
    if code in ("STRUCTURAL", "COLLECTIONS", "CARD_CLOSED") or wrow is None:
        why_none = ("No strategy is estimated to recover this loss, so no value is counted for this customer."
                    if code == "STRUCTURAL" else
                    "No strategy value is counted: the account is outside every strategy while it is in "
                    "collections or charged off." if code == "COLLECTIONS" else
                    "No strategy value is counted: the customer has no open card." if code == "CARD_CLOSED" else
                    "Nothing is counted for this customer until the account is past its first year.")
        return (head + f'<div class="pi-sd-text">{why_none}</div>'
                + (f'<div class="pi-sd-text" style="margin-top:8px">{whole_book}</div>' if whole_book else ""))
    val = customer_value(result, code, wrow)
    if val is None:
        return head + '<div class="pi-sd-text">This result has no per-customer valuation for this strategy.</div>'
    base, low, high = (float(val[s]["total"]) for s in ("base", "low", "high"))
    loss = max(-nep, 0.0)
    recovered = (f"{min(base / loss, 1.0):.0%}", f"of this customer's {T.whole(loss)} loss a year") \
        if loss > 0 and base > 0 else ("None", "This action does not reduce the loss on the base assumptions")
    tiles = T.kpi_html([
        ("This customer, a year", _money(base), "Expected value, base assumptions", "orange"),
        ("Cautious to optimistic", f"{_money(min(low, high))} to {_money(max(low, high))}",
         "Same calculation, low and high assumptions", "navy"),
        ("Loss recovered", recovered[0], recovered[1], "navy")])
    # A leaver's "card profit lost" is a gain when the card loses money: say so.
    leaving = sum(float(val["base"].get(k, 0.0)) for k in LEAVER_COMPONENTS)
    parts = [("Loss avoided if the customer leaves (the card loses money)" if k in LEAVER_COMPONENTS and v > 0
              else COMPONENTS.get(k, k), float(v))
             for k, v in val["base"].items() if k != "total" and abs(float(v)) >= 0.005]
    rows = "".join(f'<div style="display:flex;justify-content:space-between;font-size:14px;padding:7px 0;'
                   f'border-top:1px solid {T.LINE}"><span style="color:{T.MUTED}">{n}</span>'
                   f'<b style="color:{T.BURNT if v < 0 else T.INK}">{"+" if v > 0 else ""}{_money(v)}</b></div>'
                   for n, v in parts)
    verdict = ""
    if base == 0:
        verdict = (f'<div class="pi-callout" style="margin-top:12px">No value is counted for this customer: on the '
                   f'base assumptions the action changes nothing for them.</div>')
    elif abs(base) < 1:
        verdict = (f'<div class="pi-callout" style="margin-top:12px">Next to nothing is counted for this customer '
                   f'({_money(base)} a year on the base assumptions): the change has almost nothing to work on '
                   f'in their last 12 months of activity.</div>')
    elif base < 0:
        verdict = (f'<div class="pi-callout" style="margin-top:12px">On the base assumptions this action does not '
                   f'pay for itself for this customer ({_money(base)} a year). Review before acting.</div>')
    elif leaving > 0 and leaving >= base / 2:
        verdict = (f'<div class="pi-callout" style="margin-top:12px">{T.whole(leaving)} of the {T.whole(base)} '
                   f'comes from the expected chance that the customer leaves after the change: their card loses '
                   f'money, so losing it saves the bank money. The rest is what the change itself earns.</div>')
    return (head + tiles
            + (f'<div style="margin-top:14px"><div style="font-size:13px;font-weight:700;color:{T.MUTED}">'
               f'Where the base figure comes from</div>{rows}</div>' if rows else "")
            + verdict
            + f'<div class="pi-sd-text" style="margin-top:12px">{whole_book}</div>'
            + '<div class="pi-note" style="margin-top:8px">Expected value if the strategy is carried out as '
              "planned, from the engine's own per-customer calculation and the assumptions in "
              "engine/config/lever_assumptions.json. It is not a promise for this customer: how customers "
              "respond is an assumption a pilot must confirm.</div>")


@st.dialog("Routed strategy", width="large")
def open_dialog(result: dict, customer_id: str) -> None:
    render(result, customer_id)
