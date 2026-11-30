"""Links from the Customer Economics System (the entry point) to the other
ProfitInsight systems. Each system is its own deployed app on its own branch;
these buttons only open it, in a new browser tab. Change a link here when a
system moves."""

from __future__ import annotations

import streamlit as st

SYSTEMS = [
    ("🎁 Rewards system", "https://profitinsight-l1-rewards.streamlit.app",
     "L1 Rewards Profitability: the unprofitable reward accounts and what each rewards lever is worth."),
    ("📉 Unused Credit Line system", "https://profitinsight-unused-lines.streamlit.app",
     "Which unused card lines cost money, and the four strategies to manage them."),
]


def buttons(where=st) -> None:
    """One button per system, side by side."""
    for col, (label, url, about) in zip(where.columns(len(SYSTEMS)), SYSTEMS):
        col.link_button(label, url, help=about, width="stretch")


def sidebar() -> None:
    """The same buttons, stacked, for the sidebar."""
    st.sidebar.header("Other ProfitInsight systems")
    for label, url, about in SYSTEMS:
        st.sidebar.link_button(label, url, help=about, width="stretch")
