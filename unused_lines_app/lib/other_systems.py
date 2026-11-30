"""Links to the other ProfitInsight systems: buttons on the Executive summary
and in every page's sidebar. Each system is its own Streamlit app; if a URL
changes, change it here."""
import streamlit as st

SYSTEMS = [
    ("💳 Customer Economics system", "https://profitinsight-customer-economics.streamlit.app",
     "The general system: the whole portfolio's customer economics and the six levers."),
    ("🎁 Rewards system", "https://profitinsight-l1-rewards.streamlit.app",
     "L1 Rewards Profitability: the unprofitable reward accounts and what each rewards lever is worth."),
]


def buttons(where=st) -> None:
    for col, (label, url, about) in zip(where.columns(len(SYSTEMS)), SYSTEMS):
        col.link_button(label, url, help=about, width="stretch")


def sidebar() -> None:
    st.sidebar.header("Other ProfitInsight systems")
    for label, url, about in SYSTEMS:
        st.sidebar.link_button(label, url, help=about, width="stretch")
