"""Links from the Customer Economics System to the other ProfitInsight
systems. Each system is its own deployed app on its own branch; these
buttons (in the "Data loaded" strip under the header, app/lib/theme.py) only
open it, in a new browser tab. Change a link here when a system moves."""

from __future__ import annotations

SYSTEMS = [
    ("Rewards system", "https://profitinsight-l1-rewards.streamlit.app",
     "Rewards profitability: the unprofitable reward accounts and what each rewards strategy is worth."),
    ("Unused credit line system", "https://profitinsight-unused-lines.streamlit.app",
     "Which unused card lines cost money, and the four strategies to manage them."),
]
