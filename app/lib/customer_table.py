"""The customer economics table (design mock-up, page 2): five filters
(Segment, Credit score band, Value band, Profit or loss, Routed strategy), the
"Showing N customers, largest loss first" line and the table: every matching
customer in one scrolling grid, on Portfolio economics."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.lib import customer_detail as CD, customer_grid as GRID, strategy_detail as SD, theme as T

ALL = "All"
NOT_ROUTED = "Not routed"
# Only these columns are copied when filtering (the customer view has ~130).
COLUMNS = ["Masked Customer Number", "Segment", "Credit Score Band", "cev_band", "net_band", "routed_lever",
           "trailing_12m_net_economic_profit"]


def in_collections(cv: pd.DataFrame) -> pd.Series:
    """Customers in collections (90+ days past due) or charged off
    (engine/core/collections_recovery.py). They belong to the collections team,
    not to a strategy, so the table never lists them; a note gives the count."""
    if "in_collections_recovery" not in cv.columns:
        return pd.Series(False, index=cv.index)
    return cv["in_collections_recovery"].fillna(False).astype(bool)


def filters(cv: pd.DataFrame, key: str) -> pd.DataFrame:
    """The five filters in one row; returns the matching customers, largest
    loss first. Customers in collections or charged off are left out."""
    cv = cv.loc[~in_collections(cv)]
    c = st.columns(5, gap="small")
    seg = c[0].selectbox("Segment", [ALL] + sorted(cv["Segment"].dropna().astype(str).unique()), key=f"{key}_seg")
    bands = sorted(cv["Credit Score Band"].dropna().unique(), key=T.band_sort_key)
    band = c[1].selectbox("Credit score band", [ALL] + bands, format_func=lambda b: b if b == ALL else T.band_label(b),
                          key=f"{key}_band")
    present = set(cv["cev_band"].astype(str))
    value = c[2].selectbox("Value band", [ALL] + [b for b in T.VALUE_BANDS if b in present], key=f"{key}_value")
    net = c[3].selectbox("Profit or loss", [ALL, "Profit", "Neutral", "Loss"], key=f"{key}_net")
    levers = sorted(cv["routed_lever"].dropna().astype(str).unique())
    lever = c[4].selectbox("Routed strategy", [ALL] + levers + [NOT_ROUTED], key=f"{key}_lever",
                           format_func=lambda v: v if v in (ALL, NOT_ROUTED) else T.strategy(v))

    mask = pd.Series(True, index=cv.index)
    if seg != ALL:
        mask &= cv["Segment"].astype(str) == seg
    if band != ALL:
        mask &= cv["Credit Score Band"] == band
    if value != ALL:
        mask &= cv["cev_band"].astype(str) == value
    if net != ALL:
        mask &= cv["net_band"] == net
    if lever == NOT_ROUTED:
        mask &= cv["routed_lever"].isna()
    elif lever != ALL:
        mask &= cv["routed_lever"].astype(str) == lever
    return cv.loc[mask, COLUMNS].sort_values("trailing_12m_net_economic_profit")


def showing(n: int, total: int) -> None:
    which = f"{n:,} matching customers ({total:,} in all)" if n < total else f"all {total:,} customers"
    T.html(f'<div class="pi-note">Showing {which}, largest loss first. Scroll the table to see more. '
            "Click a customer ID to see why they are profitable or unprofitable, or a routed strategy to "
            "see why it was chosen, how to carry it out and what it could be worth.</div>")


def table(rows: pd.DataFrame, result: dict, key: str, visible_rows: int = 20) -> None:
    """Every matching customer in one scrolling table (app/lib/customer_grid.py).
    A customer ID opens the customer's details (app/lib/customer_detail.py);
    a routed strategy opens what it would do for them (app/lib/strategy_detail.py)."""
    coll = int(in_collections(result["customer_view"]).sum())
    showing(len(rows), len(result["customer_view"]) - coll)
    clicked = None
    if rows.empty:
        T.html('<div class="pi-note">No customers match these filters.</div>')
    else:
        clicked = GRID.render(rows, f"{key}_grid", visible_rows)
    if coll:
        T.html(f'<div class="pi-note">Not listed: {coll:,} customers in collections (90 or more days past due) '
                "or charged off. They belong to the collections team, not to a strategy.</div>")
    if not clicked:
        return
    kind, cid = clicked.split(":", 1)
    if kind == "c":
        CD.open_dialog(result, cid)
    elif kind == "s":
        SD.open_dialog(result, cid)
