"""The customer economics table (design mock-up, page 2): five filters
(Segment, Credit score band, Value band, Profit or loss, Routed strategy), the
"Showing N of M customers, largest loss first" line and the styled table.
Used on Portfolio economics (first rows) and on the Customer table page
(every row, a page at a time)."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from app.lib import customer_detail as CD, theme as T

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
    st.html(f'<div class="pi-note">Showing {n:,} of {total:,} customers, largest loss first. '
            "Click a customer ID to see why that customer is profitable or unprofitable.</div>")


# Column widths: Customer ID, then the other five (Routed strategy is wider
# than the mock-up's lever column, to fit the strategy names).
ID_WIDTH = 15.7
REST = "15fr 15fr 13.7fr 21.6fr 19fr"


def table(rows: pd.DataFrame, cv: pd.DataFrame, key: str) -> None:
    """The table, one row per customer. Each customer ID is a button that
    opens the customer's details (app/lib/customer_detail.py)."""
    def band_pill(b):
        fill, ink = T.VALUE_BAND_PILL.get(b, (T.TINT, T.INK))
        return (f'<span class="pi-pill" style="background:{fill};border-color:{fill};color:{ink};'
                f'font-size:12px;padding:3px 8px">{escape(b)}</span>')

    def cells(values: list[str]) -> str:
        return (f'<div class="pi-trow" style="grid-template-columns:{REST}">'
                + "".join(f"<div>{v}</div>" for v in values) + "</div>")

    with st.container(key=f"pi_ctable_{key}"):
        with st.container(key=f"pi_cthead_{key}"):
            a, b = st.columns([ID_WIDTH, 100 - ID_WIDTH], gap="small", vertical_alignment="center")
            a.html('<div class="pi-th">Customer ID</div>')
            b.html(cells([f'<span class="pi-th">{h}</span>' for h in
                          ("Segment", "Credit score band", "Value band", "Routed strategy", "Net profit, 12 months")]))
        if rows.empty:
            st.html('<div class="pi-note" style="padding:11px 14px">No customers match these filters.</div>')
        for _, r in rows.iterrows():
            cid = str(r["Masked Customer Number"])
            nep = r["trailing_12m_net_economic_profit"]
            with st.container(key=f"pi_ctrow_{key}_{cid}"):
                a, b = st.columns([ID_WIDTH, 100 - ID_WIDTH], gap="small", vertical_alignment="center")
                if a.button(cid, key=f"{key}_open_{cid}", type="tertiary",
                            help="See why this customer is profitable or unprofitable"):
                    CD.open_dialog(cv, cid)
                b.html(cells([escape(str(r["Segment"])), T.band_label(r["Credit Score Band"]),
                              band_pill(str(r["cev_band"])),
                              escape(T.strategy(r["routed_lever"])),
                              f'<span class="{"neg" if nep < 0 else "pos"}">{T.whole(nep)}</span>']))
