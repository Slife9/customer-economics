"""The customer economics table (design mock-up, page 2): five filters
(Segment, Credit score band, Value band, Profit or loss, Routed lever), the
"Showing N of M customers, largest loss first" line and the styled table.
Used on Portfolio economics (first rows) and on the Customer table page
(every row, a page at a time)."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from app.lib import theme as T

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
    lever = c[4].selectbox("Routed lever", [ALL] + levers + [NOT_ROUTED], key=f"{key}_lever")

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
    st.html(f'<div class="pi-note">Showing {n:,} of {total:,} customers, largest loss first</div>')


def table(rows: pd.DataFrame) -> None:
    def band_pill(b):
        fill, ink = T.VALUE_BAND_PILL.get(b, (T.TINT, T.INK))
        return (f'<span class="pi-pill" style="background:{fill};border-color:{fill};color:{ink};'
                f'font-size:12px;padding:3px 8px">{escape(b)}</span>')

    body = "".join(
        f'<tr><td class="id">{escape(str(r["Masked Customer Number"]))}</td><td>{escape(str(r["Segment"]))}</td>'
        f'<td>{T.band_label(r["Credit Score Band"])}</td><td>{band_pill(str(r["cev_band"]))}</td>'
        f'<td>{"" if T.is_na(r["routed_lever"]) else escape(str(r["routed_lever"]))}</td>'
        f'<td class="r {"neg" if r["trailing_12m_net_economic_profit"] < 0 else "pos"}">'
        f'{T.whole(r["trailing_12m_net_economic_profit"])}</td></tr>'
        for _, r in rows.iterrows())
    if not body:
        body = '<tr><td colspan="6" style="color:#5e5e62">No customers match these filters.</td></tr>'
    st.html('<table class="pi-table"><colgroup><col style="width:15.7%"><col style="width:17.4%">'
            '<col style="width:18.2%"><col style="width:13.7%"><col style="width:13.1%"><col></colgroup>'
            '<thead><tr><th>Customer ID</th><th>Segment</th><th>Credit score band</th><th>Value band</th>'
            '<th>Routed lever</th><th class="r">Net profit, 12 months</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')
