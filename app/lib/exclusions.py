"""Customers left out of the strategies, for the Executive summary's cards.

Each customer is counted once, in the first group that applies:
1. Protected: hardship, accommodation plan or SCRA (engine/core/suppression.py;
   never in the customer view).
2. Charged off, 3. In collections (90 or more days past due)
   (engine/core/collections_recovery.py).
4. Card closed: no card account open in the latest cycle (some still hold a
   deposit or loan).

The rest are in strategy scope. Every figure is read from the loaded results;
nothing is re-derived."""
from __future__ import annotations

import pandas as pd

PROTECTED_REASONS = {"HARDSHIP": "Hardship", "ACCOMMODATION_PLAN": "Accommodation plan", "SCRA": "SCRA"}
NEP = "trailing_12m_net_economic_profit"
CARD_NEP = "card_only_net_economic_profit"
# The groups, in the order a customer is counted: (key, name, why no strategy
# applies). The key is also the ?group= value of the page that lists them
# (app/pages/03_Not_In_Strategy.py).
GROUPS = [("hardship", "Hardship", "Protected: in hardship"),
          ("accommodation-plan", "Accommodation plan", "Protected: on an accommodation plan"),
          ("scra", "SCRA", "Protected: Servicemembers Civil Relief Act"),
          ("charged-off", "Charged off", "The loss is final; only recoveries remain"),
          ("collections", "90+ days past due", "With the collections team"),
          ("card-closed-other", "Card closed, has deposit or loan", "No open card; the deposit or loan continues"),
          ("card-closed", "Card closed, no other product", "No open card")]
PROTECTED_GROUPS = {"HARDSHIP": "hardship", "ACCOMMODATION_PLAN": "accommodation-plan", "SCRA": "scra"}


def excluded_mask(cv: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """(charged off, in collections, card closed) masks over the customer view,
    mutually exclusive."""
    status = cv["collections_status"] if "collections_status" in cv.columns else pd.Series("", index=cv.index)
    charged_off = status == "CHARGED_OFF"
    in_collections = status == "IN_COLLECTIONS"
    if "card_closed" in cv.columns:  # the engine's own flag (engine/core/closed_cards.py)
        closed = cv["card_closed"].fillna(False).astype(bool)
    else:  # an older results bundle: no card row in the latest cycle, or none in the trailing 12 months
        closed = cv["latest_cycle_index"].ne(cv["latest_cycle_index"].max())
    return charged_off, in_collections & ~charged_off, closed & ~charged_off & ~in_collections


def all_customers(result: dict, columns: list[str]) -> pd.DataFrame:
    """The whole portfolio: the customer view plus the protected customers set
    aside by suppression (same columns, one row per customer)."""
    sup = result["suppressed"].suppressed
    parts = [result["customer_view"][columns]] + ([sup[columns]] if len(sup) else [])
    return pd.concat(parts, ignore_index=True)


def excluded_customers(result: dict, columns: list[str]) -> pd.DataFrame:
    """Every customer not in any strategy, one row each: `columns` plus
    `group` (a GROUPS key). Protected customers come from suppression, the
    rest from the customer view, with the same masks as summary()."""
    cv = result["customer_view"]
    sup = result["suppressed"].suppressed
    charged_off, in_collections, closed = excluded_mask(cv)
    other = (cv["holds_deposit"] | cv["holds_loan"]).astype(bool)
    group = pd.Series(None, index=cv.index, dtype=object)
    group[charged_off] = "charged-off"
    group[in_collections] = "collections"
    group[closed & other] = "card-closed-other"
    group[closed & ~other] = "card-closed"
    out = group.notna()
    parts = [cv.loc[out, columns].assign(group=group[out])]
    if len(sup):
        parts.insert(0, sup[columns].assign(group=sup["suppression_reason"].astype(str).map(PROTECTED_GROUPS)))
    return pd.concat(parts, ignore_index=True)


def summary(result: dict) -> dict:
    cv = result["customer_view"]
    sup = result["suppressed"].suppressed
    reasons = sup["suppression_reason"].astype(str).value_counts() if len(sup) else pd.Series(dtype=int)
    charged_off, in_collections, closed = excluded_mask(cv)
    out = charged_off | in_collections | closed
    below = cv["is_below_cost"].astype(bool) & ~out
    # Customers in strategy scope whose card loses money, whatever their deposits and loans:
    # the loss-making customers of the Executive summary, and the cards Rewards and Unused
    # Credit Line select from.
    card_loss = (cv[CARD_NEP] < 0) & ~out
    noncard = ["deposit_net_12m", "loan_net_12m"]
    return {
        "total": len(cv) + len(sup),
        "protected": len(sup),
        "protected_by_reason": {label: int(reasons.get(code, 0)) for code, label in PROTECTED_REASONS.items()},
        "charged_off": int(charged_off.sum()),
        "in_collections": int(in_collections.sum()),
        "card_closed": int(closed.sum()),
        # Card closed but still banking with us: their deposit and loan value stays in portfolio NEP.
        "card_closed_other": int((closed & (cv["holds_deposit"] | cv["holds_loan"])).sum()),
        "card_closed_other_nep": float(cv.loc[closed, ["deposit_net_12m", "loan_net_12m"]].sum().sum()),
        "excluded": len(sup) + int(out.sum()),
        "in_scope": int((~out).sum()),
        "out": out,
        "out_nep": float(cv.loc[out, NEP].sum()),
        "protected_nep": float(sup[NEP].sum()) if len(sup) else 0.0,
        "portfolio_nep": float(cv[NEP].sum() + (sup[NEP].sum() if len(sup) else 0.0)),
        "below_cost": int(below.sum()),
        "loss": float(-cv.loc[below, NEP].sum()),
        "card_loss": int(card_loss.sum()),
        "card_loss_amount": float(-cv.loc[card_loss, CARD_NEP].sum()),
        # What deposits and loans add across the whole portfolio, protected customers included.
        "noncard_nep": float(cv[noncard].sum().sum()
                             + (sup[noncard].sum().sum() if len(sup) and set(noncard) <= set(sup.columns) else 0.0)),
        "routes": (cv.loc[below].assign(loss=-cv.loc[below, NEP])
                   .groupby(cv.loc[below, "routed_lever"].astype(str), observed=True)
                   .agg(customers=("loss", "size"), total_loss=("loss", "sum"))
                   .sort_values("total_loss", ascending=False)),
    }
