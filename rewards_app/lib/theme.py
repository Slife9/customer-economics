"""The Rewards Profitability System's look, taken from the design mock-up
(Rewards_Dashboard_Mockup.pdf, Dec 2026), which shares the Customer Economics
System's palette: the navy header with the page links, the "Data loaded"
strip with the other systems, cards, the Measured / Diagnostic /
Recommendation pills, bar lists, tables, number formats and the footer.
Every page builds on these helpers so the pages stay identical in style.

On screen the app says "strategy", never "lever", and never shows the engine's
L1 code (the user's wording, Dec 2026)."""
from __future__ import annotations

import re
from html import escape

import pandas as pd
import streamlit as st

# Colours (read from the mock-up's PDF).
NAVY = "#1c3c7e"
INK = "#1b2540"
MUTED = "#5e5e62"
BLUE = "#487ec6"
BLUE_LIGHT = "#a9c3e6"
ORANGE = "#f1803f"
BURNT = "#c9611f"
PEACH = "#f7b78f"
PEACH_TINT = "#fef3eb"
GREY = "#808084"
LINE = "#d9dfea"
GRID = "#e9edf3"
TINT = "#eef2f8"
PAGE = "#fbfbfc"
NAV_TEXT = "#c9d5ea"
FONT = 'Arial, "Liberation Sans", "Helvetica Neue", Helvetica, sans-serif'

# One colour per segment and per scenario, the same on every chart.
SEGMENT_COLOURS = {"optimizers": NAVY, "relationship": BLUE, "quasi_cash": ORANGE, "bonus_chasers": PEACH,
                   "low_spend": BLUE_LIGHT, "unassigned": GREY}
SCENARIO_COLOURS = {"conservative": BLUE_LIGHT, "base": BLUE, "aggressive": NAVY}

SYSTEM = "Rewards Profitability System"
# The page-title badge: the Customer Economics strategy this system works out.
STRATEGY = "Rewards and promotions review"

# Top navigation: (label, url path). The other pages (upload, data, downloads,
# strategy guide) are linked from the pages themselves.
TOP_NAV = [("Overview", "overview"), ("Scenario dashboard", "dashboard"), ("Segments", "segments"),
           ("Customer drill-down", "customers"), ("Strategies and assumptions", "assumptions")]

# Size of everything inside the pages relative to the mock-up's sizes, as on the
# Customer Economics System. The header bar and the data strip keep the
# mock-up's sizes. Streamlit's own controls follow theme.baseFontSize in
# .streamlit/config.toml (16 x SCALE).
SCALE = 1.25


def scale_px(css: str) -> str:
    """Every pixel size of 4px or more in `css`, times SCALE (borders and
    hairlines stay as they are)."""
    def one(m):
        v = float(m[1])
        return m[0] if v < 4 else f"{round(v * SCALE)}px"
    return re.sub(r"(?<![\w.#-])(\d+(?:\.\d+)?)px", one, css)


def fs(size: float) -> int:
    """A chart font size or height, scaled."""
    return round(size * SCALE)


def html(markup: str, where=st, **kw) -> None:
    """st.html (or column.html) with the page-content sizes scaled."""
    where.html(scale_px(markup), **kw)


PILLS = {"measured": ("Measured", "#e6ecf6", "#b9c7e2", NAVY),
         "diagnostic": ("Diagnostic", "#fdebdf", "#f6c3a1", "#9a4a14"),
         "recommendation": ("Recommendation", "#e9f1fa", "#a9c3e6", "#2c5c9c")}
LEGEND = [("measured", "from the bank's uploaded data"),
          ("diagnostic", "policy-based estimate"),
          ("recommendation", "strategy or routing output")]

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
.st-key-pi_strip {{ background: {TINT}; height: 73px !important; min-height: 73px; border-bottom: 1px solid {LINE};
  box-sizing: border-box; padding: 8px var(--pi-g) 0; gap: 7px; justify-content: flex-start; }}
.st-key-pi_others {{ align-items: center; gap: 12px; }}
.st-key-pi_others [data-testid="stElementContainer"]:first-child {{ margin-right: 13px; }}
.st-key-pi_others [data-testid="stLinkButton"] a, .st-key-pi_others a[data-testid="stPageLink-NavLink"] {{
  background: #ffffff !important; border: 1px solid {NAVY}; border-radius: 4px; min-height: 28px; height: 28px;
  padding: 0 12px; margin: 0; display: flex; align-items: center; box-sizing: border-box; }}
.st-key-pi_others [data-testid="stLinkButton"] a p, .st-key-pi_others a[data-testid="stPageLink-NavLink"] p {{
  color: {NAVY}; font-size: 13px; font-weight: 700; }}
.pi-logo {{ background: #fff; border-radius: 4px; padding: 6px 12px; font-size: 15px; font-weight: 700;
  color: {NAVY}; line-height: 19px; white-space: nowrap; }}
.pi-logo b {{ color: {ORANGE}; }}
.pi-system {{ color: #fff; font-size: 16px; font-weight: 700; white-space: nowrap; }}
.pi-strip-text {{ font-size: 13px; color: {MUTED}; white-space: nowrap; }}
.pi-strip-text b {{ color: {INK}; }}

/* page heading */
.pi-title {{ font-size: 34px; font-weight: 700; color: {NAVY}; line-height: 1.15; margin: 0; display: inline; }}
.pi-badge {{ display: inline-block; background: {ORANGE}; color: {INK}; font-size: 12px; font-weight: 700;
  padding: 4px 9px; border-radius: 3px; margin-left: 14px; vertical-align: 9px; line-height: 16px; }}
.pi-head-row {{ display: flex; justify-content: space-between; align-items: center; gap: 24px; margin-top: 8px; flex-wrap: wrap; }}
.pi-sub {{ font-size: 16px; color: {MUTED}; margin-top: 8px; }}
.pi-legend {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px; color: {MUTED}; }}
.pi-legend .pi-pill {{ margin-left: 12px; }}
.pi-legend .pi-pill:first-child {{ margin-left: 0; }}
.pi-legend-below {{ margin-top: 16px; }}
.pi-pill {{ display: inline-block; font-size: 12px; font-weight: 700; padding: 3px 10px; border-radius: 4px;
  border: 1px solid; line-height: 15px; white-space: nowrap; vertical-align: middle; }}
.pi-band {{ display: flex; align-items: center; gap: 12px; font-size: 13px; color: {MUTED}; }}
.pi-band .t {{ font-size: 18px; font-weight: 700; color: {NAVY}; }}

/* cards */
.pi-kpis {{ display: grid; gap: 16px; }}
.pi-kpi {{ background: #fff; border: 1px solid {LINE}; border-top: 3px solid {NAVY}; border-radius: 6px;
  padding: 17px 19px 16px; }}
.pi-kpi .l {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.pi-kpi .v {{ font-size: 32px; font-weight: 700; color: {NAVY}; margin-top: 6px; line-height: 38px; }}
.pi-kpi .v.neg {{ color: {BURNT}; }}
.pi-kpi .n {{ font-size: 12px; color: {MUTED}; margin-top: 7px; line-height: 17px; }}
.pi-kpi .n.c {{ margin-top: 3px; }}
[class*="st-key-card_"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px;
  padding: 21px 23px 22px; gap: 10px; height: 100%; }}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > [class*="st-key-card_"]) > [data-testid="stVerticalBlock"] {{ height: 100%; }}
.pi-box {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; padding: 21px 23px 22px; }}
.pi-card-head {{ display: flex; align-items: center; gap: 12px; }}
.pi-card-title {{ font-size: 16px; font-weight: 700; color: {NAVY}; }}
.pi-card-sub {{ font-size: 13px; color: {MUTED}; margin-top: 6px; }}
.pi-note {{ font-size: 13px; color: {MUTED}; line-height: 20px; }}
.pi-callout {{ background: {TINT}; border-radius: 6px; padding: 18px 21px; font-size: 14px; color: {INK}; line-height: 21px; }}
.pi-callout b {{ color: {NAVY}; }}
.pi-callout.peach {{ background: {PEACH_TINT}; font-size: 15px; line-height: 23px; }}
.pi-sd {{ font-size: 14px; color: {INK}; line-height: 22px; }}
.pi-sd b {{ color: {NAVY}; }}
.pi-section {{ font-size: 22px; font-weight: 700; color: {NAVY}; }}
.pi-section-sub {{ font-size: 14px; color: {MUTED}; margin-top: 8px; }}
.pi-section-wrap {{ padding-bottom: 12px; border-bottom: 1px solid {LINE}; }}
.pi-legend-row {{ display: flex; gap: 24px; font-size: 12px; color: {MUTED}; margin-top: 6px; }}
.pi-legend-row i {{ display: inline-block; width: 12px; height: 12px; border-radius: 2px; margin-right: 7px; vertical-align: -1px; }}
.pi-takeaways {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; padding: 20px 25px 18px; }}
.pi-takeaways ul {{ margin: 12px 0 0; padding: 0; list-style: none; border-top: 1px solid {LINE}; }}
.pi-takeaways li {{ font-size: 15px; color: {INK}; padding: 11px 0 11px 18px; border-bottom: 1px solid {LINE};
  position: relative; line-height: 21px; }}
.pi-takeaways li::before {{ content: ""; position: absolute; left: 2px; top: 19px; width: 5px; height: 5px;
  border-radius: 50%; background: {INK}; }}
.pi-takeaways li:last-child {{ border-bottom: 0; }}

/* bar lists */
.pi-bars {{ display: grid; align-items: center; row-gap: 12px; column-gap: 10px; margin-top: 22px; }}
.pi-bars .lab {{ font-size: 13px; color: {INK}; }}
.pi-bars .bar {{ height: 22px; border-radius: 2px; }}
.pi-bars .pair {{ display: flex; flex-direction: column; gap: 4px; }}
.pi-bars .pair .bar {{ height: 14px; }}
.pi-bars .val {{ font-size: 13px; color: {MUTED}; white-space: nowrap; }}
.pi-bars .val b {{ color: {INK}; }}
.pi-bars .val.two {{ font-size: 12px; font-weight: 700; color: {INK}; line-height: 18px; }}

/* tables */
.pi-table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 14px; color: {INK}; }}
.pi-tw {{ border: 1px solid {LINE}; border-radius: 6px; overflow: hidden; background: #fff; }}
.pi-table th {{ background: {TINT}; color: {NAVY}; font-size: 12px; font-weight: 700; text-align: left;
  padding: 0 16px; height: 37px; border-bottom: 1px solid {LINE}; white-space: nowrap; }}
.pi-table th.on {{ background: {NAVY}; color: #fff; }}
.pi-table td {{ padding: 0 16px; height: 38px; border-bottom: 1px solid {LINE}; white-space: nowrap; }}
.pi-table tr:last-child td {{ border-bottom: 0; }}
.pi-table.tight th, .pi-table.tight td {{ padding: 0 11px; }}
.pi-table.wrap td {{ white-space: normal; height: auto; padding: 10px 16px; vertical-align: top; line-height: 20px; }}
.pi-table td.lab {{ font-weight: 700; color: {NAVY}; }}
.pi-table td.plain {{ font-weight: 400; color: {INK}; }}
.pi-table .r {{ text-align: right; }}
.pi-table .neg {{ color: {BURNT}; }}
.pi-table td.cut {{ max-width: 0; width: 100%; overflow: hidden; text-overflow: ellipsis; }}
.pi-table tr.total td {{ background: {TINT}; font-weight: 700; color: {NAVY}; }}
.pi-table tr.total td.neg {{ color: {BURNT}; }}
.pi-story {{ table-layout: fixed; font-size: 13px; }}
.pi-story th {{ white-space: normal; background: #f5f8fd; }}
.pi-story td {{ overflow-wrap: anywhere; }}
.pi-story td .g {{ display: block; font-weight: 700; color: {NAVY}; cursor: help; }}
.pi-chip {{ display: inline-block; font-size: 11.5px; line-height: 16px; padding: 2px 8px; border-radius: 10px;
  margin: 0 4px 5px 0; border: 1px solid {LINE}; color: {INK}; background: #fff; white-space: nowrap; }}
.pi-chip.main {{ background: {NAVY}; border-color: {NAVY}; color: #fff; font-weight: 700; }}
.pi-chip i {{ font-style: normal; color: {MUTED}; }}
.pi-chip.main i {{ color: {NAV_TEXT}; }}
.pi-th-sub {{ display: block; font-weight: 400; color: {MUTED}; white-space: normal; }}
.pi-badge {{ display: inline-block; margin-top: 6px; padding: 2px 8px; border-radius: 10px; font-size: 11px;
  font-weight: 700; line-height: 16px; }}

/* funnel */
.pi-funnel {{ display: grid; grid-template-columns: 310px minmax(0,1fr); row-gap: 10px; column-gap: 28px;
  align-items: center; margin-top: 18px; }}
.pi-funnel .lab {{ font-size: 14px; color: {INK}; text-align: right; }}
.pi-funnel .bar {{ height: 52px; margin: 0 auto; border-radius: 2px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; }}
.pi-funnel .bar b {{ font-size: 17px; }}
.pi-funnel .bar span {{ font-size: 12px; }}

/* widgets */
.stApp [data-testid="stWidgetLabel"] p {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.stApp [data-baseweb="select"] > div {{ background: #fff; border: 1px solid {LINE}; border-radius: 4px; }}
.stApp [data-baseweb="select"] div {{ font-size: 14px; color: {INK}; }}
.pi-scn-lab {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
[class*="st-key-scnrow_"] {{ align-items: center; gap: 10px; }}
[class*="st-key-scn_"] [data-testid="stButtonGroup"] > div {{ gap: 0 !important; }}
[class*="st-key-scn_"] button {{ border: 1px solid {NAVY} !important; border-radius: 0 !important; min-height: 40px;
  height: 40px; padding: 0 16px !important; background: #fff !important; margin: 0 0 0 -1px !important; }}
[class*="st-key-scn_"] button p {{ color: {NAVY} !important; font-size: 14px !important; font-weight: 700 !important; }}
[class*="st-key-scn_"] button[kind$="Active"], [class*="st-key-scn_"] button[data-testid$="Active"] {{
  background: {NAVY} !important; }}
[class*="st-key-scn_"] button[kind$="Active"] p, [class*="st-key-scn_"] button[data-testid$="Active"] p {{
  color: #fff !important; }}
[class*="st-key-links_"] {{ gap: 22px; }}
[class*="st-key-links_"] a[data-testid="stPageLink-NavLink"] {{ padding: 0; background: transparent !important; }}
[class*="st-key-links_"] a[data-testid="stPageLink-NavLink"] p {{ color: {NAVY}; font-weight: 700; font-size: 14px; }}
[class*="st-key-links_"] a[data-testid="stPageLink-NavLink"] p::after {{ content: " \\2192"; }}

/* footer */
.pi-footer {{ border-top: 1px solid {LINE}; margin: 4px calc(-1 * var(--pi-g)) 0;
  padding: 18px var(--pi-g) 30px; display: flex; justify-content: space-between; gap: 24px;
  font-size: 12px; color: {MUTED}; }}
</style>
"""
# Everything from the page heading down is page content: scaled. The header
# bar and data strip above it keep the mock-up's sizes.
_chrome, _content = CSS.split("/* page heading */", 1)
CSS = _chrome + "/* page heading */" + scale_px(_content)


# ---------- number formats (as written in the mock-up) ----------

MINUS = "−"


def _sign(v: float, plus: bool = False) -> str:
    return MINUS if v < 0 else ("+" if plus and v > 0 else "")


def short(v: float, m: int = 2, k: int = 1, plus: bool = False) -> str:
    """$3.20M / -$487.3K / $0: millions with m decimals, thousands with k."""
    a = abs(float(v))
    if round(a, -4) >= 1e6:
        body = f"${a / 1e6:,.{m}f}M"
    elif a >= 1e3:
        body = f"${a / 1e3:,.{k}f}K"
    else:
        body = f"${a:,.0f}"
    return _sign(v, plus) + body


def whole(v: float, plus: bool = False) -> str:
    """$2,965,252 or -$161 (true minus sign)."""
    r = round(float(v))
    return _sign(r, plus) + f"${abs(r):,.0f}"


def pct(v: float, d: int = 1) -> str:
    return "" if is_na(v) else f"{v * 100:.{d}f}%".replace("-", MINUS)


def is_na(v) -> bool:
    return v is None or (not isinstance(v, str) and pd.isna(v))


def month_label(ym: str) -> str:
    """'2025-12' -> 'Dec 2025'."""
    return pd.Period(ym, "M").strftime("%b %Y")


# ---------- building blocks ----------

def pill(kind: str) -> str:
    label, fill, border, ink = PILLS[kind]
    return f'<span class="pi-pill" style="background:{fill};border-color:{border};color:{ink}">{label}</span>'


def legend_html() -> str:
    return "".join(f'{pill(k)}<span>{escape(t)}</span>' for k, t in LEGEND)


def heading(title: str, subtitle: str, legend: str = "inline") -> None:
    """Page title with the strategy badge, and the subtitle with the three-pill
    legend at its right ("inline") or on its own line ("below")."""
    lg = f'<div class="pi-legend">{legend_html()}</div>'
    if legend == "inline":
        body = f'<div class="pi-head-row"><div class="pi-sub" style="margin:0">{escape(subtitle)}</div>{lg}</div>'
    elif legend == "below":
        body = (f'<div class="pi-sub">{escape(subtitle)}</div>'
                f'<div class="pi-legend pi-legend-below">{legend_html()}</div>')
    else:
        body = f'<div class="pi-sub">{escape(subtitle)}</div>'
    html(f'<div style="padding-top:4px"><div><span class="pi-title">{escape(title)}</span>'
         f'<span class="pi-badge">{escape(STRATEGY)}</span></div>{body}</div>')


def band(title: str, kind: str | None, note: str = "") -> str:
    """A small band heading: "Today [Measured] From the portfolio's own data"."""
    return (f'<div class="pi-band"><span class="t">{escape(title)}</span>{pill(kind) if kind else ""}'
            f'<span>{escape(note)}</span></div>')


def section(title: str, subtitle: str = "", rule: bool = True) -> None:
    sub = f'<div class="pi-section-sub">{escape(subtitle)}</div>' if subtitle else ""
    html(f'<div class="{"pi-section-wrap" if rule else ""}"><div class="pi-section">{escape(title)}</div>{sub}</div>')


def kpi_html(items: list[tuple]) -> str:
    """KPI cards: (label, value, note or None, top-border colour[, value colour[, extra]]).
    `extra` is an optional dict: "caption" (a line under the value), "title" (hover
    text on the value) and "size" (value font size in mock-up px, for a long value)."""
    cells = []
    for item in items:
        label, value, note, accent = item[:4]
        neg = len(item) > 4 and item[4] == "neg"
        extra = item[5] if len(item) > 5 else {}
        size = f' style="font-size:{extra["size"]}px;white-space:nowrap"' if "size" in extra else ""
        title = f' title="{escape(extra["title"])}"' if "title" in extra else ""
        caption = f'<div class="n c">{escape(extra["caption"])}</div>' if "caption" in extra else ""
        cells.append(f'<div class="pi-kpi" style="border-top-color:{accent}"><div class="l">{escape(label)}</div>'
                     f'<div class="v{" neg" if neg else ""}"{size}{title}>{escape(value)}</div>{caption}'
                     f'{f"<div class=n>{note}</div>" if note else ""}</div>')
    return f'<div class="pi-kpis" style="grid-template-columns:repeat({len(items)},minmax(0,1fr))">{"".join(cells)}</div>'


def kpis(items: list[tuple]) -> None:
    """`note` is HTML built by the caller from numbers, never from data text."""
    html(kpi_html(items))


def card_head(title: str, kind: str | None, subtitle: str | None = None) -> str:
    p = pill(kind) if kind else ""
    sub = f'<div class="pi-card-sub">{escape(subtitle)}</div>' if subtitle else ""
    return f'<div class="pi-card-head"><span class="pi-card-title">{escape(title)}</span>{p}</div>{sub}'


def card(key: str, where=st):
    """A white bordered card (a keyed container styled by CSS)."""
    return where.container(key=f"card_{key}")


def legend_row(items: list[tuple[str, str]]) -> str:
    return '<div class="pi-legend-row">' + "".join(
        f'<span><i style="background:{c}"></i>{escape(t)}</span>' for t, c in items) + "</div>"


def bars_html(rows: list[tuple[str, float, str, str]], label_px: int = 184, value_px: int = 96) -> str:
    """A bar list: (label, value, value text HTML, colour). Bars are drawn to
    the largest absolute value."""
    top = max((abs(v) for _, v, _, _ in rows), default=0) or 1
    cells = "".join(
        f'<div class="lab">{escape(lab)}</div><div><div class="bar" style="width:{max(abs(v) / top * 100, 0.6 if v else 0):.1f}%;'
        f'background:{c}"></div></div><div class="val">{txt}</div>' for lab, v, txt, c in rows)
    return (f'<div class="pi-bars" style="grid-template-columns:{label_px}px minmax(0,1fr) {value_px}px">'
            f'{cells}</div>')


def pair_bars_html(rows: list[tuple[str, float, float]], colours: tuple[str, str], fmt) -> str:
    """Two bars per row (e.g. today and after): (label, first, second)."""
    top = max((max(a, b) for _, a, b in rows), default=0) or 1
    cells = "".join(
        f'<div class="lab">{escape(lab)}</div><div class="pair">'
        f'<div class="bar" style="width:{a / top * 100:.1f}%;background:{colours[0]}"></div>'
        f'<div class="bar" style="width:{b / top * 100:.1f}%;background:{colours[1]}"></div></div>'
        f'<div class="val two">{fmt(a)}<br>{fmt(b)}</div>' for lab, a, b in rows)
    return (f'<div class="pi-bars" style="grid-template-columns:184px minmax(0,1fr) 64px;row-gap:14px">'
            f'{cells}</div>')


class Raw(str):
    """Table text that is already HTML, built by the caller from escaped
    pieces; table_html inserts it as is. Everything else is escaped."""


def _text(v) -> str:
    return v if isinstance(v, Raw) else escape(v)


def chip(text: str, note: str = "", main: bool = False) -> str:
    """A small rounded label, e.g. a group and its value; `main` fills it navy."""
    n = f" <i>{escape(note)}</i>" if note else ""
    return f'<span class="pi-chip{" main" if main else ""}">{escape(text)}{n}</span>'


def table_html(columns: list[tuple[str, str]], rows: list[list], on: int | None = None,
               total: bool = False, first: str = "lab", widths: list[str] | None = None, tight: bool = False,
               wrap: bool = False) -> str:
    """A mock-up table. columns = (header, "l" | "r"); a row's cells are text
    or (text, css class). `on` highlights a column header (the selected
    scenario); `total` styles the last row as a total."""
    cols = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    head = "".join(f'<th class="{"r" if a == "r" else ""}{" on" if i == on else ""}">{_text(h)}</th>'
                   for i, (h, a) in enumerate(columns))
    body = []
    for n, row in enumerate(rows):
        cells = []
        for i, cell in enumerate(row):
            text, cls = cell if isinstance(cell, tuple) else (cell, "")
            align = "r" if columns[i][1] == "r" else ""
            lab = first if i == 0 else ""
            title = f' title="{escape(text)}"' if "cut" in cls else ""
            cells.append(f'<td class="{lab} {align} {cls}"{title}>{_text(text)}</td>')
        tr = ' class="total"' if total and n == len(rows) - 1 else ""
        body.append(f"<tr{tr}>{''.join(cells)}</tr>")
    return (f'<div class="pi-tw"><table class="pi-table{" tight" if tight else ""}{" wrap" if wrap else ""}"><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def money_cell(v: float, plus: bool = False, blank_zero: bool = False):
    """A table cell: whole dollars, burnt when negative."""
    if is_na(v):
        return ""
    if blank_zero and v == 0:
        return ""
    return (whole(v, plus), "neg" if round(v) < 0 else "")


def plotly_layout(fig, height: int, **kw):
    """The mock-up's chart style; `height` and font sizes are the mock-up's,
    scaled by SCALE here."""
    fig.update_layout(
        height=fs(height), margin=dict(l=0, r=0, t=fs(kw.pop("top", 16)), b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=fs(12), color=MUTED), showlegend=False, bargap=kw.pop("bargap", 0.32),
        hoverlabel=dict(font_family=FONT, font_size=fs(13)), **kw)
    fig.update_xaxes(showgrid=False, showline=False, ticks="", tickfont=dict(size=fs(12), color=MUTED))
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=True, zerolinecolor=LINE, zerolinewidth=1,
                     showline=False, ticks="", tickfont=dict(size=fs(11), color=MUTED))
    return fig


def money_axis(lo: float, hi: float, step: float) -> dict:
    """y-axis ticks every `step` dollars, written $1M / -$2M (or $50K)."""
    import math
    first, last = math.floor(lo / step), math.ceil(hi / step)
    vals = [i * step for i in range(first, last + 1)]
    unit, div = ("M", 1e6) if step >= 1e6 else ("K", 1e3)
    text = [f"{MINUS if v < 0 else ''}${abs(v) / div:g}{unit}" for v in vals]
    return dict(tickvals=vals, ticktext=text, range=[vals[0] - step * 0.05, vals[-1] + step * 0.05])


def chart(fig, where=st) -> None:
    where.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def scenario_control(key: str, scenarios: list[str], current: str, where=st) -> str:
    """The joined Conservative / Base / Aggressive buttons with the "Scenario"
    label; returns the chosen scenario (kept across pages)."""
    with where.container(key=f"scnrow_{key}", horizontal=True, width="content"):
        html('<span class="pi-scn-lab">Scenario</span>', width="content")
        with st.container(key=f"scn_{key}", width="content"):
            pick = st.segmented_control("Scenario", scenarios, default=current, format_func=str.capitalize,
                                        key=f"scnw_{key}", label_visibility="collapsed")
    pick = pick or current
    st.session_state["scenario"] = pick
    return pick


# ---------- page chrome ----------

def chrome(current: str, pages: dict, data_line: str, other_systems: list[tuple[str, str, str]]) -> None:
    """The navy header (logo, system name, page links) and the data strip
    (what is loaded, the other ProfitInsight systems, upload)."""
    st.html(CSS)
    with st.container(key="pi_chrome"):
        with st.container(key="pi_topbar", horizontal=True, horizontal_alignment="distribute"):
            with st.container(key="pi_brand", horizontal=True, width="content"):
                st.html('<span class="pi-logo">Profit <b>Insight</b></span>', width="content")
                st.html(f'<span class="pi-system">{SYSTEM}</span>', width="content")
            with st.container(key="pi_links", horizontal=True, width="content"):
                for i, (label, url) in enumerate(TOP_NAV):
                    key = f"pi_navon_{i}" if url == current else f"pi_nav_{i}"
                    with st.container(key=key, width="content"):
                        st.page_link(pages[url], label=label)
        with st.container(key="pi_strip"):
            st.html(f'<span class="pi-strip-text">{data_line}</span>', width="content")
            with st.container(key="pi_others", horizontal=True, width="content"):
                st.html('<span class="pi-strip-text">Other Profit Insight systems</span>', width="content")
                for label, url, about in other_systems:
                    st.link_button(label, url, help=about)
                st.page_link(pages["upload"], label="Analyse a new portfolio")


def footer() -> None:
    html('<div class="pi-footer"><span>Post-change figures are expected values from the Reward Profitability '
         'Scenario Model v2, not measured customer responses.</span>'
         f'<span>Profit Insight, {SYSTEM}</span></div>')


def links(key: str, items: list[tuple[str, str]], pages: dict) -> None:
    """A row of page links (label, url path), e.g. to the pages not in the header."""
    with st.container(key=f"links_{key}", horizontal=True):
        for label, url in items:
            if url in pages:
                st.page_link(pages[url], label=label)
            else:
                html(f'<b style="color:{NAVY}">{escape(label)}</b>', width="content")
