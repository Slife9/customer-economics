"""The single registry of app pages. app/Home.py is the entrypoint: it builds
this (hidden) navigation and draws the header's page links (app/lib/theme.py,
TOP_NAV). Every page lives in app/pages/. Paths are relative to app/ (the
entrypoint's folder), which is also what st.page_link expects.

The header shows five pages: Executive summary, Portfolio economics,
Strategy overview, Levers and Customer table. The six lever pages,
Governance & fairness, Downloads, the Lever Playbook and Load data are
opened from the Levers page.

Removed controls are deliberately NOT re-added anywhere: generator link,
Clear cache button, negative-control upload, leverage-regime dropdown.
"""
from __future__ import annotations

import streamlit as st

HOME = "pages/00_Landing.py"
LOAD_DATA = "pages/05_Load_Data.py"
PORTFOLIO_ECONOMICS = "pages/10_Portfolio_Economics.py"
STRATEGY_OVERVIEW = "pages/20_Strategy_Overview.py"
PLAYBOOK = "pages/21_Lever_Playbook.py"
LEVERS = "pages/25_Levers.py"
GOVERNANCE = "pages/30_Governance_and_Fairness.py"
DOWNLOADS = "pages/40_Downloads.py"
CUSTOMER_TABLE = "pages/45_Customer_Table.py"

# code -> (path, title, icon, url path). A lever is listed only once its page
# exists, so the Levers page never shows a placeholder.
LEVER_PAGES = {
    "L1": ("pages/31_L1_Rewards.py", "L1 Rewards & Promo Economics", "🎁", "l1-rewards"),
    "L2": ("pages/32_L2_Credit_Lines.py", "L2 Credit Lines & Unused-Line Cost", "📈", "l2-credit-lines"),
    "L3": ("pages/33_L3_Pricing.py", "L3 Value-Based Pricing", "💲", "l3-pricing"),
    "L4": ("pages/34_L4_Cost_to_Serve.py", "L4 Cost-to-Serve Migration", "⚙️", "l4-cost-to-serve"),
    "L5": ("pages/35_L5_Retention.py", "L5 Retention Targeting", "🛟", "l5-retention"),
    "L6": ("pages/36_L6_Channel_Quality.py", "L6 Channel Quality Review", "🧭", "l6-channel-quality"),
}
BUILT_LEVER_PAGES = ("L1", "L2", "L3", "L4", "L5", "L6")


def lever_page(code: str) -> str | None:
    return LEVER_PAGES[code][0] if code in BUILT_LEVER_PAGES else None


# Pages without a header link of their own light up "Levers".
_UNDER_LEVERS = {LOAD_DATA, PLAYBOOK, GOVERNANCE, DOWNLOADS} | {p for p, *_ in LEVER_PAGES.values()}


def pages() -> dict[str, st.Page]:
    """path -> st.Page. Explicit url_path on every page: Streamlit would
    otherwise infer "Home" for several pages; and the landing page is
    00_Landing.py, not 00_Home.py, because a page inferring "Home" collides
    with the Home.py entrypoint."""
    reg = {
        HOME: st.Page(HOME, title="Executive summary", default=True),
        PORTFOLIO_ECONOMICS: st.Page(PORTFOLIO_ECONOMICS, title="Portfolio economics",
                                     url_path="portfolio-economics"),
        STRATEGY_OVERVIEW: st.Page(STRATEGY_OVERVIEW, title="Strategy overview", url_path="strategy-overview"),
        LEVERS: st.Page(LEVERS, title="Levers", url_path="levers"),
        CUSTOMER_TABLE: st.Page(CUSTOMER_TABLE, title="Customer table", url_path="customer-table"),
        GOVERNANCE: st.Page(GOVERNANCE, title="Governance & fairness", url_path="governance-and-fairness"),
        DOWNLOADS: st.Page(DOWNLOADS, title="Downloads", url_path="downloads"),
        PLAYBOOK: st.Page(PLAYBOOK, title="Lever playbook", url_path="lever-playbook"),
        LOAD_DATA: st.Page(LOAD_DATA, title="Load data", url_path="load-data"),
    }
    for code, (path, title, icon, url) in LEVER_PAGES.items():
        if code in BUILT_LEVER_PAGES:
            reg[path] = st.Page(path, title=title, url_path=url)
    return reg


def header_page(path: str) -> str:
    """The header link to underline for the page at `path`."""
    return LEVERS if path in _UNDER_LEVERS else path
