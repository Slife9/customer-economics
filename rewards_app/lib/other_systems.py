"""Links to the other ProfitInsight systems, drawn in the "Data loaded" strip
of every page (rewards_app/lib/theme.py). Each system is its own Streamlit
app; if a URL changes, change it here."""

SYSTEMS = [
    ("Customer Economics system", "https://profitinsight-customer-economics.streamlit.app",
     "The general system: the whole portfolio's customer economics and the strategies that fix it."),
    ("Unused credit line system", "https://profitinsight-unused-lines.streamlit.app",
     "Which unused card lines cost money, and the four strategies to manage them."),
]
