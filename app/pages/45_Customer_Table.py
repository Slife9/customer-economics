"""Customer table: every scored customer, filtered as on Portfolio economics,
a page at a time. Uses the design mock-up's table (app/lib/customer_table.py)."""
from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import customer_table as CT, theme as T  # noqa: E402

PER_PAGE = 50

T.heading("Customer table", "Every scored customer, largest loss first. Filter to find the customers behind "
          "each number.", legend=None)
result = T.require_result()
cv = result["customer_view"]
shown = CT.filters(cv, "ct")
pages = max((len(shown) - 1) // PER_PAGE + 1, 1)
info, pick = st.columns([4, 1], vertical_alignment="bottom")
with info:
    CT.showing(len(shown), len(cv))
page = pick.number_input(f"Page (of {pages:,})", min_value=1, max_value=pages, value=1, step=1, key="ct_page")
CT.table(shown.iloc[(page - 1) * PER_PAGE: page * PER_PAGE], cv, "ct")
st.download_button("Download these customers (CSV)",
                   shown[CT.COLUMNS].assign(routed_lever=shown["routed_lever"].map(T.strategy))
                   .rename(columns={"Masked Customer Number": "Customer ID", "cev_band": "Value band",
                                    "net_band": "Profit or loss", "routed_lever": "Routed strategy",
                                    "trailing_12m_net_economic_profit": "Net profit, 12 months"})
                   .to_csv(index=False).encode(), "customers.csv", "text/csv")
T.footer()
