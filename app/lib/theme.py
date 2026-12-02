"""The Customer Economics System's look, taken from the design mock-up
(Customer_Economics_Dashboard_Mockup.pdf, Dec 2026): colours, type sizes,
the navy header with the page links, the "Data loaded" strip with the other
systems, cards, the Measured / Diagnostic / Recommendation pills, number
formats and the footer. Every page builds on these helpers so the pages
stay identical in style."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

# Colours (read from the mock-up's PDF).
NAVY = "#1c3c7e"
NAVY_DARK = "#132a5a"
INK = "#1b2540"
MUTED = "#5e5e62"
BLUE = "#487ec6"
BLUE_LIGHT = "#a9c3e6"
ORANGE = "#f1803f"
BURNT = "#c9611f"
PEACH = "#f7b78f"
GREY = "#808084"
LINE = "#d9dfea"
GRID = "#e9edf3"
TINT = "#eef2f8"
PAGE = "#fbfbfc"
NAV_TEXT = "#c9d5ea"
BAND_GRADIENT = ["#a9c3e6", "#8fb0dc", "#7299cf", "#487ec6", "#33609f", "#1c3c7e", "#132a5a"]
FONT = 'Arial, "Liberation Sans", "Helvetica Neue", Helvetica, sans-serif'

VALUE_BANDS = ["Detractor", "Underperforming", "Core", "Valued", "Premier"]
VALUE_BAND_COLOURS = {"Detractor": BURNT, "Underperforming": PEACH, "Core": GREY,
                      "Valued": BLUE, "Premier": NAVY}
# The pill each value band wears in the customer table.
VALUE_BAND_PILL = {"Detractor": ("#fdebdf", "#9a4a14"), "Underperforming": ("#fdf1e8", "#9a4a14"),
                   "Core": ("#efeff1", MUTED), "Valued": ("#e9f1fa", "#2c5c9c"),
                   "Premier": ("#e6ecf6", NAVY)}

# Lever names as the business reads them, and the verb that agrees with each.
LEVER_NAMES = {"L1": ("Rewards", "carry"), "L2": ("Credit lines", "carry"),
               "L3": ("Pricing", "carries"), "L4": ("Cost to serve", "carries"),
               "L5": ("Retention", "carries"), "L6": ("Channel quality", "carries")}

# The strategy each routed lever stands for, in plain words (customer table and pop-up).
STRATEGY_NAMES = {"L1": "Rewards and promotions review", "L2": "Credit line management",
                  "L3": "Value-based pricing", "L4": "Lower-cost servicing",
                  "L5": "Retention targeting", "L6": "Acquisition channel review",
                  "STRUCTURAL": "No single fix (structural)"}


def strategy(code) -> str:
    """Plain name of a routed lever; blank when the customer is not routed."""
    return "" if is_na(code) else STRATEGY_NAMES.get(str(code), str(code))

# Top navigation: (label, page path relative to app/).
TOP_NAV = [("Executive summary", "pages/00_Landing.py"),
           ("Portfolio economics", "pages/10_Portfolio_Economics.py"),
           ("Strategy overview", "pages/20_Strategy_Overview.py"),
           ("Levers", "pages/25_Levers.py"),
           ("Customer table", "pages/45_Customer_Table.py")]

PILLS = {"measured": ("Measured", "#e6ecf6", "#b9c7e2", NAVY),
         "diagnostic": ("Diagnostic", "#fdebdf", "#f6c3a1", "#9a4a14"),
         "recommendation": ("Recommendation", "#e9f1fa", "#a9c3e6", "#2c5c9c")}
LEGEND = [("measured", "from the bank's uploaded data"),
          ("diagnostic", "policy-based estimate"),
          ("recommendation", "lever or routing output")]

CSS = f"""
<style>
html, body, .stApp, .stApp p, .stApp div, .stApp span, .stApp a, .stApp label, .stApp input,
.stApp button, .stApp table, .stApp td, .stApp th {{ font-family: {FONT}; }}
.stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded {{ font-family: "Material Symbols Rounded"; }}
.stApp {{ background: {PAGE}; color: {INK}; }}
header[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none !important; }}
.stMain {{ overflow-x: hidden; }}
/* 40px gutters; past 1440px wide the content stays 1360px, centred */
.stApp {{ --pi-g: max(40px, calc((100vw - 1376px) / 2)); }}
.stMainBlockContainer {{ max-width: none; padding: 0 var(--pi-g) 0 var(--pi-g); }}
[data-testid="stLayoutWrapper"]:has(> .st-key-pi_chrome) {{ width: auto !important; max-width: none !important;
  margin: 0 calc(-1 * var(--pi-g)); }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-card_"]) {{ flex: 1 1 auto; }}
.stMainBlockContainer > div > [data-testid="stVerticalBlock"],
.stMainBlockContainer > [data-testid="stVerticalBlock"] {{ gap: 28px; }}
[data-testid="stElementContainer"]:has(> .stHtml style:only-child) {{ display: none; }}

/* header bar and data strip, full width */
.st-key-pi_chrome {{ gap: 0; }}
.st-key-pi_topbar {{ background: {NAVY}; height: 59px !important; min-height: 59px; padding: 0 var(--pi-g);
  align-items: stretch; }}
.st-key-pi_brand, .st-key-pi_links {{ height: 59px !important; }}
.st-key-pi_brand {{ align-items: center; gap: 16px; }}
.st-key-pi_links {{ gap: 34px; align-items: stretch; }}
.st-key-pi_links [data-testid="stElementContainer"] {{ height: 59px; display: flex; }}
.st-key-pi_links [data-testid="stPageLink"], .st-key-pi_links [data-testid="stPageLink"] > div {{ height: 100%; display: flex; }}
.st-key-pi_links a[data-testid="stPageLink-NavLink"] {{ background: transparent !important; border-radius: 0;
  padding: 0 2px; margin: 0; height: 100%; display: flex; align-items: center; border-bottom: 3px solid transparent;
  box-sizing: border-box; padding-top: 3px; }}
.st-key-pi_links a[data-testid="stPageLink-NavLink"] p,
.st-key-pi_links a[data-testid="stPageLink-NavLink"] span {{ color: {NAV_TEXT}; font-size: 14px; font-weight: 400; }}
.st-key-pi_links a[data-testid="stPageLink-NavLink"]:hover p {{ color: #ffffff; }}
[class*="st-key-pi_navon"] a[data-testid="stPageLink-NavLink"] {{ border-bottom-color: {ORANGE}; }}
[class*="st-key-pi_navon"] a[data-testid="stPageLink-NavLink"] p,
[class*="st-key-pi_navon"] a[data-testid="stPageLink-NavLink"] span {{ color: #ffffff !important; font-weight: 700 !important; }}
.st-key-pi_strip {{ background: {TINT}; height: 50px !important; min-height: 50px; border-bottom: 1px solid {LINE};
  box-sizing: border-box;
  padding: 0 var(--pi-g); align-items: center; }}
.st-key-pi_others {{ align-items: center; gap: 17px; }}
.st-key-pi_others [data-testid="stLinkButton"] a {{ background: #ffffff; border: 1px solid {NAVY}; border-radius: 4px;
  min-height: 28px; height: 28px; padding: 0 14px; }}
.st-key-pi_others [data-testid="stLinkButton"] a p {{ color: {NAVY}; font-size: 13px; font-weight: 700; }}
.pi-logo {{ background: #fff; border-radius: 4px; padding: 6px 12px; font-size: 15px; font-weight: 700;
  color: {NAVY}; line-height: 19px; white-space: nowrap; }}
.pi-logo b {{ color: {ORANGE}; }}
.pi-system {{ color: #fff; font-size: 16px; font-weight: 700; white-space: nowrap; }}
.pi-strip-text {{ font-size: 13px; color: {MUTED}; white-space: nowrap; }}
.pi-strip-text b {{ color: {INK}; }}

/* page heading */
.pi-title {{ font-size: 34px; font-weight: 700; color: {NAVY}; line-height: 1.15; margin: 0; }}
.pi-head-row {{ display: flex; justify-content: space-between; align-items: center; gap: 24px; margin-top: 8px; flex-wrap: wrap; }}
.pi-sub {{ font-size: 16px; color: {MUTED}; margin-top: 8px; }}
.pi-legend {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px; color: {MUTED}; }}
.pi-legend .pi-pill {{ margin-left: 12px; }}
.pi-legend .pi-pill:first-child {{ margin-left: 0; }}
.pi-legend-below {{ margin-top: 16px; }}
.pi-pill {{ display: inline-block; font-size: 12px; font-weight: 700; padding: 3px 10px; border-radius: 4px;
  border: 1px solid; line-height: 15px; white-space: nowrap; vertical-align: middle; }}

/* cards */
.pi-kpis {{ display: grid; gap: 16px; }}
.pi-kpi {{ background: #fff; border: 1px solid {LINE}; border-top: 3px solid {NAVY}; border-radius: 6px;
  padding: 17px 19px 16px; }}
.pi-kpi.orange {{ border-top-color: {ORANGE}; }}
.pi-kpi .l {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.pi-kpi .v {{ font-size: 32px; font-weight: 700; color: {NAVY}; margin-top: 6px; line-height: 38px; }}
.pi-kpi .n {{ font-size: 12px; color: {MUTED}; margin-top: 7px; line-height: 17px; }}
.pi-box {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; padding: 14px 19px;
  display: flex; align-items: center; gap: 16px; font-size: 15px; color: {INK}; }}
.pi-box b {{ color: {NAVY}; }}
.pi-line {{ display: flex; align-items: center; gap: 14px; font-size: 14px; color: {MUTED}; }}
[class*="st-key-card_"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px;
  padding: 21px 23px 22px; gap: 10px; height: 100%; }}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > [class*="st-key-card_"]) > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[class*="st-key-card_"] a[data-testid="stPageLink-NavLink"] {{ padding: 0; background: transparent !important; }}
[class*="st-key-card_"] a[data-testid="stPageLink-NavLink"] p {{ color: {NAVY}; font-weight: 700; font-size: 14px; }}
[class*="st-key-card_"] a[data-testid="stPageLink-NavLink"] p::after {{ content: " \\2192"; }}
.pi-card-head {{ display: flex; align-items: center; gap: 12px; }}
.pi-card-title {{ font-size: 16px; font-weight: 700; color: {NAVY}; }}
.pi-card-sub {{ font-size: 13px; color: {MUTED}; margin-top: 6px; }}
.pi-note {{ font-size: 13px; color: {MUTED}; line-height: 20px; }}
.pi-callout {{ background: {TINT}; border-radius: 6px; padding: 13px 16px; font-size: 14px; color: {INK}; line-height: 21px; }}
.pi-callout b {{ color: {NAVY}; }}
.pi-section {{ font-size: 22px; font-weight: 700; color: {NAVY}; padding-bottom: 12px; border-bottom: 1px solid {LINE}; }}
.pi-legend-row {{ display: flex; gap: 24px; font-size: 12px; color: {MUTED}; margin-top: 6px; }}
.pi-legend-row i {{ display: inline-block; width: 12px; height: 12px; border-radius: 2px; margin-right: 7px; vertical-align: -1px; }}

/* bar lists */
.pi-bars {{ display: grid; align-items: center; row-gap: 14px; column-gap: 12px; margin-top: 8px; }}
.pi-bars .lab {{ font-size: 13px; color: {INK}; }}
.pi-bars .bar {{ height: 22px; border-radius: 2px; }}
.pi-bars .val {{ font-size: 13px; color: {MUTED}; white-space: nowrap; }}
.pi-bars .val b {{ color: {INK}; }}
.pi-track {{ display: flex; align-items: center; gap: 10px; }}

/* widgets */
.stApp [data-testid="stWidgetLabel"] p {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.stApp [data-baseweb="select"] > div {{ background: #fff; border: 1px solid {LINE}; border-radius: 4px; min-height: 44px; }}
.stApp [data-baseweb="select"] div {{ font-size: 14px; color: {INK}; }}

/* customer table: one container per row; the customer ID is a button */
[class*="st-key-pi_ctable_"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; overflow: hidden;
  gap: 0; }}
[class*="st-key-pi_cthead_"] {{ background: {TINT}; }}
[class*="st-key-pi_ctrow_"] {{ border-top: 1px solid {LINE}; }}
[class*="st-key-pi_cthead_"] [data-testid="stHorizontalBlock"],
[class*="st-key-pi_ctrow_"] [data-testid="stHorizontalBlock"] {{ padding: 0 14px; gap: 0; }}
[class*="st-key-pi_cthead_"] [data-testid="stHorizontalBlock"] {{ min-height: 38px; }}
[class*="st-key-pi_ctrow_"] [data-testid="stHorizontalBlock"] {{ min-height: 43px; }}
.pi-th {{ color: {NAVY}; font-size: 12px; font-weight: 700; }}
.pi-td {{ font-size: 14px; color: {INK}; }}
.pi-th.r, .pi-td.r {{ text-align: right; }}
.pi-td .neg {{ color: {BURNT}; font-weight: 700; }}
.pi-td .pos {{ color: {NAVY}; font-weight: 700; }}
[class*="st-key-"][class*="_strat_"] button p {{ font-weight: 400 !important; text-decoration: underline;
  text-decoration-color: {BLUE_LIGHT}; text-underline-offset: 3px; text-align: left; }}
[class*="st-key-pi_ctrow_"] [data-testid="stButton"] button {{ padding: 0; min-height: 0; height: auto; }}
[class*="st-key-pi_ctrow_"] [data-testid="stButton"] button p {{ color: {NAVY}; font-size: 14px; font-weight: 700; }}
[class*="st-key-pi_ctrow_"] [data-testid="stButton"] button:hover p {{ color: {ORANGE}; text-decoration: underline; }}
[class*="st-key-pi_ctrow_"]:hover {{ background: #f7f9fc; }}
/* the customer pop-up is drawn outside .stApp, so it needs the font and title style of its own */
div[role="dialog"] *:not([data-testid="stIconMaterial"]) {{ font-family: {FONT}; }}
[data-baseweb="popover"] li, [data-baseweb="popover"] li * {{ font-family: {FONT}; font-size: 14px; color: {INK}; }}
/* routed strategy pop-up (app/lib/strategy_detail.py) */
.pi-sd-n {{ display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px;
  border-radius: 50%; background: {NAVY}; color: #fff; font-size: 13px; font-weight: 700; }}
.pi-sd-text {{ font-size: 14px; color: {INK}; line-height: 22px; }}
.pi-sd-text b {{ color: {NAVY}; }}
.pi-sd-steps {{ margin: 0; padding-left: 20px; font-size: 14px; color: {INK}; line-height: 22px; }}
.pi-sd-steps li {{ margin-bottom: 6px; }}
div[role="dialog"] .pi-kpi .v {{ font-size: 26px; line-height: 32px; }}
div[role="dialog"] [data-testid="stMarkdownContainer"]:not([data-testid="stVerticalBlock"] *) p {{
  font-size: 22px; font-weight: 700; color: {NAVY}; }}

/* footer */
.pi-footer {{ border-top: 1px solid {LINE}; margin: 4px calc(-1 * var(--pi-g)) 0;
  padding: 18px var(--pi-g) 30px; display: flex; justify-content: space-between;
  font-size: 12px; color: {MUTED}; }}
</style>
"""


# ---------- number formats (as written in the mock-up) ----------

MINUS = "−"


def _sign(v: float, plus: bool = False) -> str:
    return MINUS if v < 0 else ("+" if plus and v > 0 else "")


def short(v: float, d: int = 1, plus: bool = False) -> str:
    """$55.3M, $312.4K, $0 - millions or thousands with d decimals."""
    a = abs(float(v))
    if a >= 1e6:
        body = f"${a / 1e6:,.{d}f}M"
    elif a >= 1e3:
        body = f"${a / 1e3:,.{d}f}K"
    else:
        body = f"${a:,.0f}"
    return _sign(v, plus) + body


def whole(v: float, plus: bool = False) -> str:
    """$1,937 or -$12,450 (true minus sign)."""
    return _sign(round(float(v)), plus) + f"${abs(float(v)):,.0f}"


def driver(v: float) -> str:
    """The drill-down's driver values: +$1,509, -$427, -$13.3K."""
    return short(v, 1, plus=True) if abs(v) >= 1e4 else whole(v, plus=True)


def band_label(b) -> str:
    """Credit score bands as the mock-up writes them: Below 580, 580–619."""
    s = str(b)
    return f"Below {s[1:]}" if s.startswith("<") else s.replace("-", "–")


def band_sort_key(b) -> int:
    s = str(b)
    return -1 if s.startswith("<") else int("".join(ch for ch in s.split("-")[0] if ch.isdigit()) or 0)


# ---------- building blocks ----------

def pill(kind: str) -> str:
    label, fill, border, ink = PILLS[kind]
    return f'<span class="pi-pill" style="background:{fill};border-color:{border};color:{ink}">{label}</span>'


def legend_html() -> str:
    return "".join(f'{pill(k)}<span>{escape(t)}</span>' for k, t in LEGEND)


def heading(title: str, subtitle: str, legend: str = "inline") -> None:
    """Page title and subtitle, with the three-pill legend at the right of the
    subtitle ("inline", the Executive summary) or on its own line ("below")."""
    lg = f'<div class="pi-legend">{legend_html()}</div>'
    if legend == "inline":
        body = f'<div class="pi-head-row"><div class="pi-sub" style="margin:0">{escape(subtitle)}</div>{lg}</div>'
    elif legend == "below":
        body = (f'<div class="pi-sub">{escape(subtitle)}</div>'
                f'<div class="pi-legend pi-legend-below">{legend_html()}</div>')
    else:
        body = f'<div class="pi-sub">{escape(subtitle)}</div>'
    st.html(f'<div style="padding-top:4px"><div class="pi-title">{escape(title)}</div>{body}</div>')


def kpi_html(items: list[tuple[str, str, str | None, str]]) -> str:
    """KPI cards: (label, value, note or None, "navy" | "orange")."""
    cells = "".join(
        f'<div class="pi-kpi {"orange" if accent == "orange" else ""}"><div class="l">{escape(l)}</div>'
        f'<div class="v">{escape(v)}</div>{f"<div class=n>{escape(n)}</div>" if n else ""}</div>'
        for l, v, n, accent in items)
    return f'<div class="pi-kpis" style="grid-template-columns:repeat({len(items)},1fr)">{cells}</div>'


def kpis(items: list[tuple[str, str, str | None, str]]) -> None:
    st.html(kpi_html(items))


def card_head(title: str, kind: str | None, subtitle: str | None = None) -> str:
    p = pill(kind) if kind else ""
    sub = f'<div class="pi-card-sub">{escape(subtitle)}</div>' if subtitle else ""
    return f'<div class="pi-card-head"><span class="pi-card-title">{escape(title)}</span>{p}</div>{sub}'


def card(key: str):
    """A white bordered card (a keyed container styled by CSS)."""
    return st.container(key=f"card_{key}")


def plotly_layout(fig, height: int, **kw):
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=kw.pop("top", 24), b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=MUTED), showlegend=False, bargap=kw.pop("bargap", 0.28),
        hoverlabel=dict(font_family=FONT), **kw)
    fig.update_xaxes(showgrid=False, showline=True, linecolor=LINE, ticks="", tickfont=dict(size=12, color=MUTED))
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, showline=False, ticks="",
                     tickfont=dict(size=11, color=MUTED))
    return fig


def chart(fig) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


# ---------- page chrome ----------

def _data_line() -> str:
    label = st.session_state.get("data_label") or st.session_state.get("demo_label")
    if "result" not in st.session_state or not label:
        return "<b>Data loaded:</b> none"
    stats = st.session_state.get("_pi_stats")
    if stats is None or stats[0] is not st.session_state["result"]:
        result = st.session_state["result"]
        cycles = int(result["ledger"]["card"]["Cycle Month"].nunique())
        stats = (result, len(result["customer_view"]), cycles)
        st.session_state["_pi_stats"] = stats
    return (f"<b>Data loaded:</b> {escape(label)}, {stats[1]:,} customers scored, "
            f"{stats[2]} monthly cycles")


def chrome(current: str, other_systems: list[tuple[str, str, str]]) -> None:
    """The navy header (logo, system name, page links) and the data strip
    (what is loaded, the other ProfitInsight systems)."""
    st.html(CSS)
    with st.container(key="pi_chrome"):
        with st.container(key="pi_topbar", horizontal=True, horizontal_alignment="distribute"):
            with st.container(key="pi_brand", horizontal=True, width="content"):
                st.html('<span class="pi-logo">Profit <b>Insight</b></span>', width="content")
                st.html('<span class="pi-system">Customer Economics System</span>', width="content")
            with st.container(key="pi_links", horizontal=True, width="content"):
                for i, (label, path) in enumerate(TOP_NAV):
                    key = f"pi_navon_{i}" if path == current else f"pi_nav_{i}"
                    with st.container(key=key, width="content"):
                        st.page_link(path, label=label)
        with st.container(key="pi_strip", horizontal=True, horizontal_alignment="distribute"):
            st.html(f'<span class="pi-strip-text">{_data_line()}</span>', width="content")
            with st.container(key="pi_others", horizontal=True, width="content"):
                st.html('<span class="pi-strip-text">Other Profit Insight systems</span>', width="content")
                for label, url, about in other_systems:
                    st.link_button(label, url, help=about)


def footer() -> None:
    left = ("Synthetic demo data. Figures illustrate the system and are not client results."
            if st.session_state.get("data_is_sample") else
            f"Figures computed from {escape(str(st.session_state.get('data_label', 'the loaded data')))}.")
    st.html(f'<div class="pi-footer"><span>{left}</span><span>Profit Insight, Customer Economics System</span></div>')


def require_result():
    if "result" not in st.session_state:
        st.html('<div class="pi-box">No portfolio is loaded. Open <b>Levers</b> &rarr; <b>Load another '
                'portfolio</b> to upload one.</div>')
        footer()
        st.stop()
    return st.session_state["result"]


def is_na(v) -> bool:
    return v is None or (not isinstance(v, str) and pd.isna(v))
