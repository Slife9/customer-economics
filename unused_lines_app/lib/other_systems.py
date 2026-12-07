"""Links to the other ProfitInsight systems, drawn in the "Data loaded" strip
of every page (unused_lines_app/lib/theme.py). Each system is its own
Streamlit app; if a URL changes, change it here."""

SYSTEMS = [
    ("Customer Economics system", "https://profitinsight-customer-economics.streamlit.app",
     "The general system: the whole portfolio's customer economics and the strategies that fix it."),
    ("Rewards system", "https://profitinsight-l1-rewards.streamlit.app",
     "Rewards profitability: the unprofitable reward accounts and what each reward strategy is worth."),
]
