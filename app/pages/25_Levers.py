"""Levers: the six lever pages, and the governance, download, playbook and
data-loading pages, opened from here (they have no header link of their own)."""
from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import lever_ui as UI, nav, theme as T  # noqa: E402

ABOUT = {
    "L1": "Customers who take out more in rewards than the relationship puts in.",
    "L2": "Limits trimmed where a line sits idle, raised where a good customer would use more.",
    "L3": "Pricing against full cost, not risk alone.",
    "L4": "Servicing moved to cheaper channels.",
    "L5": "The retention budget spent by customer worth. Value at risk, never in the total.",
    "L6": "Acquisition channels ranked by the value they produce, net of cost to acquire.",
}

T.heading("Strategies", "Six strategies, each with its business case, assumptions, regulation and "
          "customer list.",
          legend=None)
result = T.require_result()
routing = result["routing_summary"]
sizes, worklists = result["sizes"], result["worklists"]


def value_line(code: str) -> str:
    sz = sizes.get(code)
    if sz is None or not sz.has_scenarios:
        return "Value: pre-rebuild valuation"
    if code == "L5":
        return f"Value at risk {T.short(sz.unpriced_context_usd)} (not in the total)"
    return f"Base value {T.short(sz.scenarios['base']['total_usd'])} a year"


codes = [c for c in nav.LEVER_PAGES if c in nav.BUILT_LEVER_PAGES]
for row in (codes[:3], codes[3:]):
    for col, code in zip(st.columns(3, gap="small"), row):
        path = nav.LEVER_PAGES[code][0]
        routed = (f"{int(routing.loc[code, 'customers']):,} below-cost customers routed here, "
                  f"{T.short(routing.loc[code, 'total_loss'])} a year" if code in routing.index
                  else "No below-cost customers routed here")
        with col, T.card(f"lever_{code}"):
            T.html(f'<div class="pi-card-title">{T.strategy(code)}</div>'
                    f'<div class="pi-card-sub">{ABOUT[code]}</div>'
                    f'<div style="font-size:20px;font-weight:700;color:{T.NAVY};margin-top:14px">'
                    f'{value_line(code)}</div>'
                    f'<div class="pi-note" style="margin-top:4px">{len(worklists[code]):,} customers on the '
                    f'worklist. {routed}.</div>')
            UI.page_link(path, label=f"Open the {T.strategy(code)} page")

T.html('<div class="pi-section">More</div>')
for col, (path, label, about) in zip(st.columns(4, gap="small"), [
        (nav.GOVERNANCE, "Governance & fairness", "The four-fifths fairness test and the negative-control gate."),
        (nav.DOWNLOADS, "Downloads", "Worklists and results as files."),
        (nav.PLAYBOOK, "Strategy playbook", "How each strategy works, in plain language."),
        (nav.LOAD_DATA, "Load another portfolio", "Upload a portfolio or a pre-computed results bundle.")]):
    with col, T.card(f"more_{label[:4].lower()}"):
        T.html(f'<div class="pi-card-title">{label}</div><div class="pi-card-sub">{about}</div>')
        UI.page_link(path, label=f"Open {label.lower()}")
T.footer()
