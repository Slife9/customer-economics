"""Why is this customer profitable or unprofitable? Opened as a pop-up by
clicking a customer ID in the customer economics table
(app/lib/customer_table.py)."""
from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from app.lib import customer_workup as CW, theme as T

NEP = "trailing_12m_net_economic_profit"
FRIENDLY = {"reward_expense": "Rewards", "funding_cost": "Funding", "credit_cost": "Credit loss",
            "capital_cost": "Capital", "servicing cost this customer caused": "Servicing this customer caused"}


PROTECTED = {"HARDSHIP": "in hardship", "ACCOMMODATION_PLAN": "on an accommodation plan",
             "SCRA": "covered by the Servicemembers Civil Relief Act (SCRA)"}


def plain_reason(lever, reason, collections_status="", protected=None, card_closed=False) -> tuple[str, str]:
    """The routing decision in plain words: (title, sentence). Reads the
    engine's own reason (engine/core/routing.py) and suppression reason
    (engine/core/suppression.py), so nothing is re-derived."""
    reason = "" if T.is_na(reason) else str(reason)
    if not T.is_na(protected) and str(protected):
        return ("No strategy: protected",
                f"This customer is {PROTECTED.get(str(protected), str(protected).lower())}, so they are set aside "
                "from every strategy whatever their economics. Their cost is an obligation, not a loss to fix; it "
                "stays in the portfolio total.")
    if lever == "COLLECTIONS" or collections_status in ("CHARGED_OFF", "IN_COLLECTIONS"):
        if collections_status == "CHARGED_OFF":
            return ("Collections and recovery: charged off",
                    "The account has been charged off, so the loss is final and only recoveries remain. "
                    "It is outside every strategy; its loss stays in the portfolio total.")
        return ("Collections and recovery: in collections",
                "The account is 90 or more days past due and belongs to the collections team. It is "
                "outside every strategy; its loss stays in the portfolio total.")
    if lever == "CARD_CLOSED" or (not T.is_na(card_closed) and bool(card_closed)):
        return ("No strategy: card closed",
                "The customer has no card open at the latest cycle. The strategies act on an open card, so "
                "none applies; any deposit or loan stays in the relationship and in the portfolio total.")
    if T.is_na(lever):
        return "No strategy needed", "This customer is not below cost, so no strategy is recommended."
    if lever == "STRUCTURAL":
        m = re.search(r"exceeds (\d+%).*largest: (.+?) at (\d+%)", reason)
        if m:
            return ("No single fixable cost",
                    f"No cost line is more than {m[1]} of this customer's cost (the largest, "
                    f"{FRIENDLY.get(m[2], m[2]).lower()}, is {m[3]}), so no single strategy fixes it.")
        return "No single fixable cost", T.wording(reason)
    title = f"Route to {T.strategy(lever).lower()}"
    m = re.match(r"credit-cost dominant \((\d+%)\), priced in line with peers", reason)
    if m:
        return title, (f"Credit loss is {m[1]} of this customer's cost and pricing is in line with peers, so "
                       "the exposure itself is the issue.")
    m = re.match(r"credit-cost dominant \((\d+%)\) and charged APR is ([\d.]+) pts below the (.+?) peer median",
                 reason)
    if m:
        return title, (f"Credit loss is {m[1]} of this customer's cost and their rate is {m[2]} points below "
                       f"the {T.band_label(m[3])} peer median, so pricing is the gap, not just the exposure.")
    m = re.match(r"(.+?) dominant at (\d+%) of total cost", reason)
    if m:
        return title, f"{FRIENDLY.get(m[1], m[1])} is {m[2]} of this customer's cost."
    return title, T.wording(reason)


def render(cv: pd.DataFrame, customer_id: str) -> None:
    r = cv.loc[cv["Masked Customer Number"] == customer_id].iloc[0]
    nep = float(r[NEP])
    other = float(r["deposit_net_12m"]) + float(r["loan_net_12m"])
    drivers = [("Card revenue", float(r["card_revenue"])), ("Deposit and loan value", other),
               ("Rewards", -float(r["reward_expense"])), ("Funding", -float(r["funding_cost"])),
               ("Credit loss", -float(r["credit_cost"])), ("Cost to serve", -float(r["cost_to_serve"])),
               ("Capital", -float(r["capital_cost"]))]
    costs = [(n, v) for n, v in drivers[2:] if v < 0]
    largest = min(costs, key=lambda d: d[1]) if costs else None
    top = max(max(abs(v) for _, v in drivers), 1.0)
    title, sentence = plain_reason(r.get("routed_lever"), r.get("routing_reason"),
                                   r.get("collections_status", ""), r.get("suppression_reason"),
                                   r.get("card_closed", False))

    T.html(f'<div style="display:flex;align-items:center;gap:12px"><span style="font-size:13px;font-weight:700;'
            f'color:{T.MUTED}">Customer</span><b style="font-size:16px;color:{T.NAVY}">{customer_id}</b>'
            f'{T.pill("measured")}</div>')
    left, right = st.columns([534, 748], gap="medium")
    facts = [("Segment", r["Segment"]), ("Credit score band", T.band_label(r["Credit Score Band"])),
             ("Value band", r["cev_band"]), ("Products held", int(r["products_held"]))]
    T.scaled(left).html(
        f'<div style="background:{T.TINT};border-radius:6px;padding:16px 17px 18px">'
        f'<div style="font-size:13px;font-weight:700;color:{T.MUTED}">Net economic profit, 12 months</div>'
        f'<div style="font-size:36px;font-weight:700;line-height:44px;color:{T.BURNT if nep < 0 else T.NAVY}">'
        f'{T.whole(nep)}</div></div><div style="margin-top:14px">'
        + "".join(f'<div style="display:flex;justify-content:space-between;font-size:14px;padding:8px 0;'
                  f'border-top:1px solid {T.LINE}"><span style="color:{T.MUTED}">{k}</span>'
                  f'<b style="color:{T.INK}">{v}</b></div>' for k, v in facts)
        + f'</div><div style="background:#f5f8fd;border:1px solid {T.BLUE_LIGHT};border-radius:6px;'
          f'padding:14px 16px;margin-top:14px"><div style="display:flex;align-items:center;gap:12px">'
          f'{T.pill("recommendation")}<b style="font-size:15px;color:{T.NAVY}">{title}</b></div>'
          f'<div style="font-size:14px;color:{T.INK};margin-top:10px;line-height:21px">{sentence}</div></div>')
    bars = "".join(
        f'<div style="font-size:13px;color:{T.INK}">{n}</div><div><div style="height:16px;border-radius:2px;'
        f'min-width:{3 if v else 0}px;width:{abs(v) / top * 100:.1f}%;background:'
        f'{T.BLUE if v >= 0 else (T.BURNT if largest and n == largest[0] else T.ORANGE)}"></div></div>'
        f'<div style="font-size:13px;font-weight:700;color:{T.INK};text-align:right">{T.driver(v)}</div>'
        for n, v in drivers)
    deposit_part = (f"<b>{T.whole(other)}</b> from deposits and loans" if other > 0 else
                    "nothing from deposits or loans" if other == 0 else
                    f"lost <b>{T.whole(-other)}</b> on deposits and loans")
    text = f"This customer earned <b>{T.whole(drivers[0][1])}</b> on the card and {deposit_part}."
    if largest:
        text += f" {largest[0]} of <b>{T.whole(-largest[1])}</b> was the single largest cost."
    T.scaled(right).html(f'<div style="font-size:14px;font-weight:700;color:{T.NAVY}">What drives the result</div>'
               f'<div style="display:grid;grid-template-columns:170px 1fr 80px;column-gap:12px;row-gap:12px;'
               f'align-items:center;margin-top:12px">{bars}</div>'
               f'<div style="font-size:14px;color:{T.INK};margin-top:18px;line-height:21px">{text}</div>')


@st.dialog("Why is this customer profitable or unprofitable?", width="large")
def open_dialog(result: dict, customer_id: str) -> None:
    cv = result["customer_view"]
    if not (cv["Masked Customer Number"] == customer_id).any():  # a protected customer, set aside by suppression
        cv = result["suppressed"].suppressed
    render(cv, customer_id)
    # The lever pages' Full Economic Workup, in full (app/lib/customer_workup.py).
    T.html(f'<div class="pi-section" style="margin-top:12px">Full economic workup</div>'
            f'<div class="pi-note" style="margin-top:8px">Everything this view is built on: the customer\'s '
            "own transactions, the month-by-month P&amp;L that produced their 12-month number, and the "
            "underlying ledger rows, so a decision is never taken on the summary's word alone.</div>")
    CW.render_workup_body(result, customer_id)
