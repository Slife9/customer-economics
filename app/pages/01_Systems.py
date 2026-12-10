"""The front door: the app's first page, a tile for each Profit Insight system.

Customer Economics opens its Executive summary in this app (same tab); the
Rewards and Unused Credit Line systems are their own Streamlit apps and open
in a new tab. Loads no data (app/Home.py skips the sample and the header
here), so the address opens at once. Built from portal_app/Home.py on
feature/system-portal. If a system's address changes, change SYSTEMS below
and app/lib/other_systems.py.
"""
from html import escape

import streamlit as st

NAVY, INK, MUTED, ORANGE, LINE, TINT, PAGE = "#1c3c7e", "#1b2540", "#5e5e62", "#f1803f", "#d9dfea", "#eef2f8", "#fbfbfc"
FONT = 'Arial, "Liberation Sans", "Helvetica Neue", Helvetica, sans-serif'

# (name, address, accent colour, what it answers, what you find there)
SYSTEMS = [
    ("Customer Economics", "executive-summary", NAVY,
     "Which customers make or lose money across cards, deposits and loans, and which strategy fits each one.",
     ["Executive overview of the whole portfolio", "Customer table and one customer's full picture",
      "The strategies, the customers in each and what they are worth"]),
    ("Rewards Profitability", "https://profitinsight-l1-rewards.streamlit.app", ORANGE,
     "Which reward cards lose money, why, and what changing the rewards would recover.",
     ["Overview of the loss and the reward strategies", "The six groups of unprofitable reward cards",
      "Who we change and how, and the strategy guide"]),
    ("Unused Credit Line", "https://profitinsight-unused-lines.streamlit.app", "#487ec6",
     "Which cards hold unused credit that costs more than it earns, and how to manage it.",
     ["The problem and how the cards were selected", "Where the cost of unused credit sits",
      "Who we change and how, what it is worth and the roll-out"]),
]

st.html(f"""<style>
html, body, .stApp, .stApp p, .stApp div, .stApp span, .stApp a {{ font-family: {FONT}; }}
.stApp {{ background: {PAGE}; color: {INK}; }}
header[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none !important; }}
.stApp {{ --pi-g: max(40px, calc((100vw - 1376px) / 2)); }}
.stMainBlockContainer {{ max-width: none; padding: 0 var(--pi-g) 48px; }}
[data-testid="stElementContainer"]:has(> .stHtml style:only-child) {{ display: none; }}
.pi-top {{ background: {NAVY}; height: 59px; margin: 0 calc(-1 * var(--pi-g)); padding: 0 var(--pi-g);
  display: flex; align-items: center; gap: 16px; }}
.pi-logo {{ background: #fff; border-radius: 4px; padding: 6px 12px; font-size: 15px; font-weight: 700; color: {NAVY};
  line-height: 19px; white-space: nowrap; }}
.pi-logo b {{ color: {ORANGE}; }}
.pi-top .s {{ color: #fff; font-size: 16px; font-weight: 700; }}
.pi-strip {{ background: {TINT}; border-bottom: 1px solid {LINE}; margin: 0 calc(-1 * var(--pi-g));
  padding: 12px var(--pi-g); font-size: 13px; color: {MUTED}; }}
.pi-title {{ font-size: 34px; font-weight: 700; color: {NAVY}; margin: 34px 0 0; line-height: 1.15; }}
.pi-sub {{ font-size: 16px; color: {MUTED}; margin-top: 10px; max-width: 900px; line-height: 24px; }}
.pi-tiles {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 21px; margin-top: 30px; }}
@media (max-width: 900px) {{ .pi-tiles {{ grid-template-columns: minmax(0, 1fr); }} }}
a.pi-tile {{ display: flex; flex-direction: column; background: #fff; border: 1px solid {LINE}; border-top: 4px solid;
  border-radius: 6px; padding: 24px 26px 22px; text-decoration: none !important; color: {INK} !important;
  transition: box-shadow .15s, transform .15s; }}
a.pi-tile:hover {{ box-shadow: 0 6px 18px rgba(28,60,126,.12); transform: translateY(-2px); }}
.pi-tile .n {{ font-size: 22px; font-weight: 700; color: {NAVY}; }}
.pi-tile .q {{ font-size: 15px; line-height: 23px; margin-top: 12px; }}
.pi-tile ul {{ margin: 16px 0 0; padding: 14px 0 0 18px; border-top: 1px solid {LINE}; font-size: 14px;
  line-height: 22px; color: {MUTED}; flex: 1; }}
.pi-tile .go {{ margin-top: 20px; align-self: flex-start; background: {NAVY}; color: #fff; font-size: 14px;
  font-weight: 700; padding: 10px 18px; border-radius: 4px; }}
.pi-note {{ font-size: 13px; color: {MUTED}; margin-top: 26px; line-height: 20px; }}
</style>""")

tiles = "".join(
    f'<a class="pi-tile" href="{escape(url)}" '
    + ('target="_self"' if not url.startswith("http") else 'target="_blank" rel="noopener"')
    + f' style="border-top-color:{accent}">'
    f'<span class="n">{escape(name)}</span><span class="q">{escape(question)}</span>'
    f'<ul>{"".join(f"<li>{escape(x)}</li>" for x in inside)}</ul>'
    f'<span class="go">Open {escape(name)} &rarr;</span></a>'
    for name, url, accent, question, inside in SYSTEMS)
st.html(f"""
<div class="pi-top"><span class="pi-logo">Profit <b>Insight</b></span><span class="s">Profitability systems</span></div>
<div class="pi-strip">Three systems on the same synthetic bank data. Rewards and Unused Credit Line open in a new tab.</div>
<div class="pi-title">Profit Insight systems</div>
<div class="pi-sub">Where the bank makes and loses money on its customers, and what to do about it. Start with
Customer Economics for the whole portfolio, then go deeper into rewards or unused credit lines.</div>
<div class="pi-tiles">{tiles}</div>
<div class="pi-note">Figures in every system come from synthetic data and illustrative assumptions; they are not a
forecast for any real bank. A system that has been idle may take a minute to wake up.</div>
""")
