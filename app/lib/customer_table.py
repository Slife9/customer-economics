"""The customer economics table (design mock-up, page 2): five filters
(Segment, Credit score band, Value band, Profit or loss, Routed strategy), the
"Showing N customers, largest loss first" line and the table: every matching
customer in one scrolling grid. Used on Portfolio economics and on the
Customer table page."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.lib import customer_detail as CD, strategy_detail as SD, theme as T

ALL = "All"
NOT_ROUTED = "Not routed"
# Only these columns are copied when filtering (the customer view has ~130).
COLUMNS = ["Masked Customer Number", "Segment", "Credit Score Band", "cev_band", "net_band", "routed_lever",
           "trailing_12m_net_economic_profit"]


def filters(cv: pd.DataFrame, key: str) -> pd.DataFrame:
    """The five filters in one row; returns the matching customers, largest
    loss first."""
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
    st.html(f'<div class="pi-note">Showing {which}, largest loss first. Scroll the table to see more. '
            "Click a customer ID to see why they are profitable or unprofitable, or a routed strategy to "
            "see why it was chosen, how to carry it out and what it could be worth.</div>")


NEP = "trailing_12m_net_economic_profit"
ID, STRATEGY, PROFIT = "Customer ID", "Routed strategy", "Net profit, 12 months ($)"
ROW_HEIGHT = 35


def _view(rows: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        ID: rows["Masked Customer Number"].astype(str).to_numpy(),
        "Segment": rows["Segment"].astype(str).to_numpy(),
        "Credit score band": rows["Credit Score Band"].astype(str).map(T.band_label).to_numpy(),
        "Value band": rows["cev_band"].astype(str).to_numpy(),
        STRATEGY: rows["routed_lever"].map(T.strategy).to_numpy(),
        PROFIT: rows[NEP].astype(float).round(0).to_numpy()})


def table(rows: pd.DataFrame, result: dict, key: str, visible_rows: int = 20) -> None:
    """Every matching customer in one scrolling grid (only the rows on screen
    are drawn, so the whole book fits; no pandas Styler colours, which take
    seconds to compute for 97k rows on every rerun). Clicking a customer ID
    opens the customer's details (app/lib/customer_detail.py); clicking a
    routed strategy opens what it would do for them (app/lib/strategy_detail.py)."""
    showing(len(rows), len(result["customer_view"]))
    if rows.empty:
        st.html('<div class="pi-note">No customers match these filters.</div>')
        return
    view = _view(rows)
    # A new grid (and a fresh selection) whenever the filters change the rows.
    grid = f"{key}_grid_{len(view)}_{view[ID].iat[0]}"
    event = st.dataframe(
        view, key=grid, on_select="rerun", selection_mode="single-cell", hide_index=True,
        width="stretch", height=ROW_HEIGHT * (visible_rows + 1) + 3, row_height=ROW_HEIGHT,
        column_config={
            ID: st.column_config.TextColumn(ID, help="Click to see why this customer is profitable or unprofitable"),
            STRATEGY: st.column_config.TextColumn(
                STRATEGY, help="Click to see why this strategy, how to carry it out and what it could be worth"),
            PROFIT: st.column_config.NumberColumn(PROFIT, format="localized")})
    cells = event.selection.cells if event else []
    last = f"{key}_last_cell"
    if not cells:
        st.session_state[last] = None
        return
    i, col = cells[0]
    if st.session_state.get(last) == (grid, i, col):
        return          # already opened; a rerun must not reopen it
    st.session_state[last] = (grid, i, col)
    cid = view[ID].iat[i]
    if col == ID:
        CD.open_dialog(result["customer_view"], cid)
    elif col == STRATEGY and view[STRATEGY].iat[i]:
        SD.open_dialog(result, cid)
