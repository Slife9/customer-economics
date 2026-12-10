"""The Customer Economics System's look, taken from the design mock-up
(Customer_Economics_Dashboard_Mockup.pdf, Dec 2026): colours, type sizes,
the navy header with the page links, the "Data loaded" strip with the other
systems, cards, the Measured / Diagnostic / Recommendation pills, number
formats and the footer. Every page builds on these helpers so the pages
stay identical in style."""
from __future__ import annotations

import re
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
# A loss figure (the user's choice, not from the mock-up): light red card, red value.
LOSS_RED = "#d64545"
LOSS_RED_LINE = "#ef8a8a"
LOSS_RED_TINT = "#fdf1f1"
# Clickable text (customer IDs, routed strategies): underlined, orange on hover.
LINK = "#2c5c9c"
BAND_GRADIENT = ["#a9c3e6", "#8fb0dc", "#7299cf", "#487ec6", "#33609f", "#1c3c7e", "#132a5a"]
FONT = 'Arial, "Liberation Sans", "Helvetica Neue", Helvetica, sans-serif'

VALUE_BANDS = ["Detractor", "Underperforming", "Core", "Valued", "Premier"]
VALUE_BAND_COLOURS = {"Detractor": BURNT, "Underperforming": PEACH, "Core": GREY,
                      "Valued": BLUE, "Premier": NAVY}
# The pill each value band wears in the customer table.
VALUE_BAND_PILL = {"Detractor": ("#fdebdf", "#9a4a14"), "Underperforming": ("#fdf1e8", "#9a4a14"),
                   "Core": ("#efeff1", MUTED), "Valued": ("#e9f1fa", "#2c5c9c"),
                   "Premier": ("#e6ecf6", NAVY)}

# The strategy each routed lever stands for, in plain words. Every screen shows
# these names, never the engine's L1-L6 codes.
STRATEGY_NAMES = {"L1": "Rewards and promotions review", "L2": "Credit line management",
                  "L3": "Value-based pricing", "L4": "Lower-cost servicing",
                  "L5": "Retention targeting", "L6": "Acquisition channel review",
                  "STRUCTURAL": "No single fix (structural)",
                  "COLLECTIONS": "Collections and recovery",
                  "CARD_CLOSED": "No strategy: card closed"}


def strategy(code) -> str:
    """Plain name of a routed lever; blank when the customer is not routed."""
    return "" if is_na(code) else STRATEGY_NAMES.get(str(code), str(code))


# The engine's own names that follow a code in its text ("L2 Credit lines",
# "L4 Cost-to-Serve Migration"): with the code, they read as the one strategy name.
_CODE_ALIASES = {
    "L1": ["Rewards & Promo Economics", "Rewards and promo economics", "Rewards Profitability", "Rewards"],
    "L2": ["Credit Lines & Unused-Line Cost", "Line management by value", "Credit lines"],
    "L3": ["Value-Based Pricing", "Pricing"],
    "L4": ["Cost-to-Serve Migration", "Cost to serve"],
    "L5": ["Retention Targeting", "Retention"],
    "L6": ["Channel Quality Review", "Channel quality"],
}


def _alias(names: list[str]) -> str:
    return "|".join(re.escape(n).replace(r"\ ", r"[\s-]+").replace(r"\-", r"[\s-]+")
                    for n in sorted(names, key=len, reverse=True))


_WORDING = (
    # "routed_lever = L1" (engine rule text) -> "routed strategy = Rewards and promotions review"
    [(re.compile(r"\brouted_lever\b"), "routed strategy")]
    # "L2 Credit Lines & Unused-Line Cost", "L6 Channel quality" -> the strategy name alone
    + [(re.compile(rf"\b{c}\s+(?:{_alias(a)})\b(?:\s+(?:lever|strategy)\b)?", re.I), STRATEGY_NAMES[c])
       for c, a in _CODE_ALIASES.items()]
    # "Channel Quality Review lever (L6)", "Pricing (L3)" -> the strategy name alone
    + [(re.compile(rf"\b(?:{_alias(a)})(?:\s+(?:lever|strategy))?\s*\({c}\)", re.I), STRATEGY_NAMES[c])
       for c, a in _CODE_ALIASES.items()]
    # "L3 lever", "lever L3" -> the strategy name
    + [(re.compile(rf"\b(?:[Ll]ever\s+{c}|{c}\s+[Ll]ever)\b"), STRATEGY_NAMES[c]) for c in _CODE_ALIASES]
    # any other code on its own
    + [(re.compile(r"\bL([1-6])\b"), lambda m: STRATEGY_NAMES[f"L{m[1]}"])]
    + [(re.compile(rf"\b{w}\b"), s) for w, s in (
        ("Levers", "Strategies"), ("levers", "strategies"), ("LEVERS", "STRATEGIES"),
        ("Lever", "Strategy"), ("lever", "strategy"), ("LEVER", "STRATEGY"))]
)

_ANY_LEVER = re.compile(r"[Ll]ever|LEVER|\bL[1-6]\b")


def wording(text):
    """Engine text as the app shows it: 'lever' reads 'strategy', and an L1-L6
    code reads as its strategy name. The engine's own strings are not changed;
    anything that is not a string is returned as it is."""
    if not isinstance(text, str) or not _ANY_LEVER.search(text):
        return text
    for pattern, repl in _WORDING:
        text = pattern.sub(repl, text)
    return text


def wording_frame(df: pd.DataFrame) -> pd.DataFrame:
    """A display copy of `df` with wording() applied to its column names and
    text cells (the frame passed in is not changed)."""
    out = df.rename(columns=lambda c: wording(c) if isinstance(c, str) else c)
    for c in out.columns:
        if out[c].dtype == object:
            out[c] = out[c].map(wording)
        elif isinstance(out[c].dtype, pd.CategoricalDtype) and out[c].cat.categories.dtype == object:
            out[c] = out[c].astype(object).map(wording)
    return out

# Top navigation: (label, page path relative to app/).
TOP_NAV = [("Executive summary", "pages/00_Landing.py"),
           ("Portfolio economics", "pages/10_Portfolio_Economics.py"),
           ("Strategies", "pages/25_Levers.py")]

# Size of everything inside the pages (text, cards, bar lists, charts, table
# rows, pop-ups) relative to the mock-up's sizes. The header bar and the
# "Data loaded" strip keep the mock-up's sizes. Streamlit's own controls are
# scaled to match by theme.baseFontSize in .streamlit/config.toml (16 x SCALE).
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


def html(markup: str, **kw) -> None:
    """st.html with the page-content sizes scaled."""
    st.html(scale_px(markup), **kw)


class scaled:
    """scaled(column).html(markup): column.html with the sizes scaled."""
    def __init__(self, where):
        self.where = where

    def html(self, markup: str, **kw) -> None:
        self.where.html(scale_px(markup), **kw)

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
.st-key-pi_strip {{ background: {TINT}; height: 50px !important; min-height: 50px; border-bottom: 1px solid {LINE};
  box-sizing: border-box;
  padding: 0 var(--pi-g); align-items: center; }}
.st-key-pi_others {{ align-items: center; gap: 17px; }}
.st-key-pi_others [data-testid="stLinkButton"] a {{ background: #ffffff; border: 1px solid {NAVY}; border-radius: 4px;
  min-height: 28px; height: 28px; padding: 0 14px; }}
.st-key-pi_others [data-testid="stLinkButton"] a p {{ color: {NAVY}; font-size: 13px; font-weight: 700; }}
.st-key-pi_others a[data-testid="stPageLink-NavLink"] {{ background: {NAVY} !important; border: 1px solid {NAVY};
  border-radius: 4px; min-height: 28px; height: 28px; padding: 0 14px; margin: 0; display: flex; align-items: center;
  box-sizing: border-box; }}
.st-key-pi_others a[data-testid="stPageLink-NavLink"] p {{ color: #ffffff; font-size: 13px; font-weight: 700; }}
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
.pi-kpi.red {{ border-top-color: {LOSS_RED_LINE}; background: {LOSS_RED_TINT}; }}
.pi-kpi.red .v {{ color: {LOSS_RED}; }}
.pi-kpi .l {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.pi-kpi .v {{ font-size: 32px; font-weight: 700; color: {NAVY}; margin-top: 6px; line-height: 38px; }}
.pi-kpi .n {{ font-size: 12px; color: {MUTED}; margin-top: 7px; line-height: 17px; }}
.pi-xtable {{ display: grid; grid-template-columns: minmax(0,1.1fr) minmax(0,2fr) 110px 90px;
  font-size: 13px; color: {INK}; margin-top: 12px; }}
.pi-xtable > div {{ padding: 7px 10px; border-bottom: 1px solid {LINE}; }}
.pi-xtable .h {{ font-weight: 700; color: {NAVY}; background: {TINT}; }}
.pi-xtable .r {{ text-align: right; }}
.pi-xtable .m {{ color: {MUTED}; }}
.pi-xtable .t {{ font-weight: 700; border-bottom: none; }}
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
# Everything from the page heading down is page content: scaled. The header
# bar and data strip above it keep the mock-up's sizes.
_chrome, _content = CSS.split("/* page heading */", 1)
CSS = _chrome + "/* page heading */" + scale_px(_content)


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
    """KPI cards: (label, value, note or None, "navy" | "orange" | "red"); "red" marks a loss."""
    cells = "".join(
        f'<div class="pi-kpi {accent if accent in ("orange", "red") else ""}"><div class="l">{escape(l)}</div>'
        # A word joiner keeps a minus sign on the same line as its number in a narrow card.
        f'<div class="v">{escape(v).replace(chr(0x2212), chr(0x2212) + chr(0x2060))}</div>'
        f'{f"<div class=n>{escape(n)}</div>" if n else ""}</div>'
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
    """The mock-up's chart style; `height` and font sizes are the mock-up's,
    scaled by SCALE here."""
    fig.update_layout(
        height=fs(height), margin=dict(l=0, r=0, t=fs(kw.pop("top", 24)), b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=fs(12), color=MUTED), showlegend=False, bargap=kw.pop("bargap", 0.28),
        hoverlabel=dict(font_family=FONT, font_size=fs(13)), **kw)
    fig.update_xaxes(showgrid=False, showline=True, linecolor=LINE, ticks="",
                     tickfont=dict(size=fs(12), color=MUTED))
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, showline=False, ticks="",
                     tickfont=dict(size=fs(11), color=MUTED))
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
        stats = (result, len(result["customer_view"]) + len(result["suppressed"].suppressed), cycles)
        st.session_state["_pi_stats"] = stats
    count = "" if f"{stats[1]:,}" in label else f"{stats[1]:,} customers, "  # the sample's label has it
    return f"<b>Data loaded:</b> {escape(label)}, {count}{stats[2]} monthly cycles"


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
                st.page_link("pages/01_Systems.py", label="All systems", help="The front door to the three systems")
                for label, url, about in other_systems:
                    st.link_button(label, url, help=about)


def footer() -> None:
    left = ("Synthetic demo data. Figures illustrate the system and are not client results."
            if st.session_state.get("data_is_sample") else
            f"Figures computed from {escape(str(st.session_state.get('data_label', 'the loaded data')))}.")
    st.html(f'<div class="pi-footer"><span>{left}</span><span>Profit Insight, Customer Economics System</span></div>')


def require_result():
    if "result" not in st.session_state:
        st.html('<div class="pi-box">No portfolio is loaded. Open <b>Strategies</b> &rarr; <b>Load another '
                'portfolio</b> to upload one.</div>')
        footer()
        st.stop()
    return st.session_state["result"]


def is_na(v) -> bool:
    return v is None or (not isinstance(v, str) and pd.isna(v))
