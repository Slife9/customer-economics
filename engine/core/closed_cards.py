"""Closed cards: customers with no card account open in the latest cycle,
set aside before routing so that no strategy acts on them.

The six strategies are card strategies: rewards, credit lines, pricing,
servicing, retention and channel quality all act on an open card. A customer
whose cards are all closed (or who holds no card) has nothing for them to
act on, even when the relationship is still open through a deposit or loan.

Their figures are NOT removed. Card economics from before the closure, and
every deposit and loan, stay in trailing-12-month NEP and the portfolio
total, because the money was really made or lost. Routing gives the
below-cost ones the route "CARD_CLOSED" instead of a strategy (after
collections and recovery, which comes first), and every lever's population()
drops them (see levers/base.py), exactly as for collections and recovery.
"""
from __future__ import annotations

import pandas as pd

ROUTE = "CARD_CLOSED"


def flag(cv: pd.DataFrame, card_window: pd.DataFrame, latest_month) -> pd.DataFrame:
    """Adds card_closed: True when the customer has no card account row in the
    latest cycle of the window (every card closed, or none ever held)."""
    open_now = card_window.loc[card_window["Cycle Month"] == latest_month, "Masked Customer Number"]
    cv = cv.copy()
    cv["card_closed"] = ~cv["Masked Customer Number"].isin(set(open_now))
    return cv


def summary(cv: pd.DataFrame) -> dict:
    """Customers with a closed card who are not in collections and recovery
    (those are counted there), and how many still hold a deposit or loan."""
    if "card_closed" not in cv.columns:
        return {"customers": 0, "with_deposit_or_loan": 0, "nep_usd": 0.0, "below_cost": 0,
                "below_cost_loss_usd": 0.0}
    coll = cv["in_collections_recovery"].fillna(False).astype(bool) if "in_collections_recovery" in cv else False
    c = cv[cv["card_closed"].astype(bool) & ~coll]
    return {
        "customers": int(len(c)),
        "with_deposit_or_loan": int((c["holds_deposit"] | c["holds_loan"]).sum()),
        "nep_usd": float(c["trailing_12m_net_economic_profit"].sum()),
        "below_cost": int(c["is_below_cost"].sum()),
        "below_cost_loss_usd": float(-c.loc[c["is_below_cost"], "trailing_12m_net_economic_profit"].sum()),
    }
