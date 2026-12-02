"""The customer economics table (design mock-up, page 2): five filters
(Segment, Credit score band, Value band, Profit or loss, Routed strategy), the
"Showing N of M customers, largest loss first" line and the styled table.
Used on Portfolio economics (first rows) and on the Customer table page
(every row, a page at a time)."""
from __future__ import annotations

from html import escape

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


def showing(n: int, total: int, first: int, last: int) -> None:
    which = f"{first:,}–{last:,} of " if last else "0 of "
    which += f"{n:,} matching customers ({total:,} in all)" if n < total else f"{total:,} customers"
    st.html(f'<div class="pi-note">Showing {which}, largest loss first. '
            "Click a customer ID to see why they are profitable or unprofitable, or a routed strategy to "
            "see why it was chosen, how to carry it out and what it could be worth.</div>")


def paged(shown: pd.DataFrame, result: dict, key: str, per_page: int) -> None:
    """The "Showing" line, a page picker and one page of the table."""
    pages = max((len(shown) - 1) // per_page + 1, 1)
    info, pick = st.columns([4, 1], vertical_alignment="bottom")
    page = pick.number_input(f"Page (of {pages:,})", min_value=1, max_value=pages, value=1, step=1,
                             key=f"{key}_page")
    start = (page - 1) * per_page
    rows = shown.iloc[start: start + per_page]
    with info:
        showing(len(shown), len(result["customer_view"]), start + 1 if len(rows) else 0, start + len(rows))
    table(rows, result, key)


# Column widths: Customer ID, Segment, Credit score band, Value band, Routed
# strategy, Net profit (Routed strategy is wider than the mock-up's lever
# column, to fit the strategy names).
WIDTHS = [15.7, 15, 15, 13.7, 21.6, 19]
HEADERS = ["Customer ID", "Segment", "Credit score band", "Value band", "Routed strategy", "Net profit, 12 months"]


def table(rows: pd.DataFrame, result: dict, key: str) -> None:
    """The table, one row per customer. The customer ID opens the customer's
    details (app/lib/customer_detail.py); the routed strategy opens what the
    strategy would do for that customer (app/lib/strategy_detail.py)."""
    cv = result["customer_view"]

    def band_pill(b):
        fill, ink = T.VALUE_BAND_PILL.get(b, (T.TINT, T.INK))
        return (f'<span class="pi-pill" style="background:{fill};border-color:{fill};color:{ink};'
                f'font-size:12px;padding:3px 8px">{escape(b)}</span>')

    with st.container(key=f"pi_ctable_{key}"):
        with st.container(key=f"pi_cthead_{key}"):
            for col, h in zip(st.columns(WIDTHS, gap="small", vertical_alignment="center"), HEADERS):
                col.html(f'<div class="pi-th{" r" if h == HEADERS[-1] else ""}">{h}</div>')
        if rows.empty:
            st.html('<div class="pi-note" style="padding:11px 14px">No customers match these filters.</div>')
        for _, r in rows.iterrows():
            cid = str(r["Masked Customer Number"])
            nep = r["trailing_12m_net_economic_profit"]
            with st.container(key=f"pi_ctrow_{key}_{cid}"):
                c = st.columns(WIDTHS, gap="small", vertical_alignment="center")
                if c[0].button(cid, key=f"{key}_open_{cid}", type="tertiary",
                               help="Why is this customer profitable or unprofitable?"):
                    CD.open_dialog(cv, cid)
                c[1].html(f'<div class="pi-td">{escape(str(r["Segment"]))}</div>')
                c[2].html(f'<div class="pi-td">{T.band_label(r["Credit Score Band"])}</div>')
                c[3].html(f'<div class="pi-td">{band_pill(str(r["cev_band"]))}</div>')
                if T.is_na(r["routed_lever"]):
                    c[4].html('<div class="pi-td"></div>')
                elif c[4].button(T.strategy(r["routed_lever"]), key=f"{key}_strat_{cid}", type="tertiary",
                                 help="Why this strategy, how to carry it out, and what it could be worth"):
                    SD.open_dialog(result, cid)
                c[5].html(f'<div class="pi-td r"><span class="{"neg" if nep < 0 else "pos"}">'
                          f'{T.whole(nep)}</span></div>')
