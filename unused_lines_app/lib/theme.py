"""The Unused Credit Line System's look, taken from the design mock-up
(Unused_Credit_Line_Dashboard_Mockup.pdf, Dec 2026), which shares the
Customer Economics and Rewards systems' palette: the navy header with the page
links, the "Data loaded" strip with the other systems, cards, the Measured /
Diagnostic / Recommendation pills, the strategy status pills, tables, bar
charts drawn in HTML, number formats and the footer. Every page builds on
these helpers so the pages stay identical in style.

Copied from rewards_app/lib/theme.py on feature/l1-rewards-system (64a08cf),
not merged; the parts this mock-up adds are below the shared ones. On screen
the app says "strategy", never "lever", and never shows the engine's L2 code:
the mock-up's "Lever L2 Credit lines" badge reads Credit line management, the
Customer Economics strategy this system works out (the user's wording, Dec
2026)."""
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
BROWN = "#9a4a14"
PEACH = "#f7b78f"
PEACH_TINT = "#fef3eb"
GREY = "#808084"
LINE = "#d9dfea"
GRID = "#e9edf3"
TINT = "#eef2f8"
PAGE = "#fbfbfc"
NAV_TEXT = "#c9d5ea"
FONT = 'Arial, "Liberation Sans", "Helvetica Neue", Helvetica, sans-serif'

SYSTEM = "Unused Credit Line System"
# The page-title badge: the Customer Economics strategy this system works out.
STRATEGY = "Credit line management"

# Top navigation: (label, url path). The analyst pages (what-if, strategy guide,
# data, technical) are linked under every page.
TOP_NAV = [("Executive summary", "summary"), ("Where the cost sits", "cost"),
           ("The four strategies", "strategies")]

# A strategy's status: its pill (fill, border, text) and its colour on cards,
# bars and the timeline. Always shown with the status in words.
STATUS_PILLS = {"approved": (NAVY, NAVY, "#ffffff"),
                "approved_test_only": ("#ffffff", NAVY, NAVY),
                "awaiting_decision": ("#fdebdf", ORANGE, BROWN),
                "proposed": ("#e9f1fa", BLUE_LIGHT, "#2c5c9c")}
STATUS_ACCENT = {"approved": NAVY, "approved_test_only": GREY, "awaiting_decision": ORANGE, "proposed": BLUE}
STATUS_BAR = {"approved": NAVY, "approved_test_only": BURNT, "awaiting_decision": ORANGE, "proposed": BLUE}

# Status tiles: chip word, tile fill, top border, chip fill.
TILES = {"red": ("Act", "#fce9dd", BURNT, BURNT), "amber": ("Watch", "#fef6ef", ORANGE, BROWN),
         "green": ("OK", "#eef2f8", NAVY, NAVY), "grey": ("Note", "#f4f5f7", GREY, GREY)}

# Size of everything inside the pages relative to the mock-up's sizes, as on the
# Customer Economics and Rewards systems. The header bar and the data strip keep
# the mock-up's sizes. Streamlit's own controls follow theme.baseFontSize in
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


def typo(markup: str) -> str:
    """The mock-up's typography in the text between tags: ’ for apostrophes,
    “ ” for quotes (tags, attributes and style blocks are left alone)."""
    if "<style" in markup:
        return markup

    def text(m):
        s = m[1].replace("&#x27;", "'").replace("&quot;", '"').replace("'", "’").replace(MINUS + "$", MINUS + "⁠$")
        s = re.sub(r'(^|[\s(\[])"', "\\1“", s)
        return ">" + s.replace('"', "”") + "<"
    return re.sub(r">([^<]+)<", text, f">{markup}<")[1:-1]


def html(markup: str, where=st, **kw) -> None:
    """st.html (or column.html) with the page-content sizes scaled and the
    mock-up's typography."""
    where.html(scale_px(typo(markup)), **kw)


PILLS = {"measured": ("Measured", "#e6ecf6", "#b9c7e2", NAVY),
         "diagnostic": ("Diagnostic", "#fdebdf", "#f6c3a1", BROWN),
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
.st-key-pi_links {{ gap: 32px; align-items: stretch; }}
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
.st-key-pi_others {{ align-items: center; gap: 17px; }}
.st-key-pi_others [data-testid="stElementContainer"]:first-child {{ margin-right: 8px; }}
.st-key-pi_others [data-testid="stLinkButton"] a {{
  background: #ffffff !important; border: 1px solid {NAVY}; border-radius: 4px; min-height: 28px; height: 28px;
  padding: 0 12px; margin: 0; display: flex; align-items: center; box-sizing: border-box; }}
.st-key-pi_others [data-testid="stLinkButton"] a p {{ color: {NAVY}; font-size: 13px; font-weight: 700; }}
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
.pi-band .t {{ font-size: 18px; font-weight: 700; color: {NAVY}; white-space: nowrap; }}
.pi-band .pi-pill {{ flex: none; }}
.pi-headline {{ font-size: 20px; line-height: 29px; color: {INK}; max-width: 1020px; }}
.pi-headline .dash {{ display: inline-block; width: 28px; height: 3px; background: {ORANGE}; vertical-align: 6px;
  margin-right: 12px; }}
.pi-headline b {{ color: {NAVY}; }}

/* cards */
.pi-kpis {{ display: grid; gap: 16px; }}
.pi-kpi {{ background: #fff; border: 1px solid {LINE}; border-top: 3px solid {NAVY}; border-radius: 6px;
  padding: 17px 19px 16px; }}
.pi-kpi .l {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.pi-kpi .v {{ font-size: 32px; font-weight: 700; color: {NAVY}; margin-top: 6px; line-height: 38px; }}
.pi-kpi .v.neg {{ color: {BURNT}; }}
.pi-kpi .n {{ font-size: 12px; color: {MUTED}; margin-top: 7px; line-height: 17px; }}
[class*="st-key-card_"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px;
  padding: 21px 23px 22px; gap: 10px; height: 100%; }}
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > [class*="st-key-card_"]) > [data-testid="stVerticalBlock"] {{ height: 100%; }}
.pi-box {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; padding: 21px 23px 22px; }}
.pi-card-head {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
.pi-card-title {{ font-size: 16px; font-weight: 700; color: {NAVY}; }}
.pi-card-title.big {{ font-size: 18px; }}
.pi-card-sub {{ font-size: 13px; color: {MUTED}; margin-top: 6px; }}
.pi-note {{ font-size: 13px; color: {MUTED}; line-height: 20px; }}
.pi-section {{ font-size: 22px; font-weight: 700; color: {NAVY}; }}
.pi-section-sub {{ font-size: 14px; color: {MUTED}; margin-top: 8px; }}
.pi-section-wrap {{ padding-bottom: 12px; border-bottom: 1px solid {LINE}; }}
.pi-legend-row {{ display: flex; gap: 24px; font-size: 12px; color: {MUTED}; margin-top: 6px; flex-wrap: wrap; }}
.pi-legend-row i {{ display: inline-block; width: 12px; height: 12px; border-radius: 2px; margin-right: 7px;
  vertical-align: -1px; box-sizing: border-box; }}

/* the Conservative / Base / Aggressive switch (scenario_control), as on the Rewards system */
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
.pi-callout {{ background: {TINT}; border-radius: 6px; padding: 18px 21px; font-size: 14px; color: {INK}; line-height: 21px; }}
.pi-callout b {{ color: {NAVY}; }}
.pi-table tr.total td {{ background: {TINT}; font-weight: 700; color: {NAVY}; }}

/* boxes with a list: tint with a navy top line, peach with an orange one */
.pi-list {{ border-radius: 6px; padding: 18px 23px 16px; height: 100%; box-sizing: border-box; }}
.pi-list.tint {{ background: {TINT}; border-top: 2px solid {NAVY}; }}
.pi-list.peach {{ background: {PEACH_TINT}; border-top: 2px solid {ORANGE}; }}
.pi-list .h {{ font-size: 15px; font-weight: 700; color: {NAVY}; }}
.pi-list ul {{ margin: 10px 0 0; padding: 0 0 0 18px; }}
.pi-list li {{ font-size: 14px; color: {INK}; line-height: 21px; margin: 0 0 8px; }}
.pi-list li::marker {{ font-size: 11px; }}
.pi-list li b {{ color: {INK}; }}
.pi-list p {{ font-size: 14px; color: {INK}; line-height: 22px; margin: 0; }}
.pi-list p b {{ color: {NAVY}; }}

/* status tiles */
.pi-tiles {{ display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 16px; }}
.pi-tile {{ border: 1px solid {LINE}; border-top: 3px solid; border-radius: 6px; padding: 17px 19px 18px; }}
.pi-tile .nm {{ font-size: 12px; font-weight: 700; color: {MUTED}; }}
.pi-tile .st {{ display: flex; align-items: center; gap: 8px; margin-top: 7px; font-size: 16px; font-weight: 700;
  color: {INK}; }}
.pi-tile .chip {{ font-size: 12px; font-weight: 700; color: #fff; padding: 2px 8px; border-radius: 2px; line-height: 16px; }}
.pi-tile .bs {{ font-size: 14px; color: {INK}; line-height: 21px; margin-top: 9px; }}

/* strategy rows (executive summary) */
.pi-srow {{ display: grid; grid-template-columns: 28px minmax(0,1fr) auto 112px; column-gap: 24px; align-items: center;
  height: 57px; border-top: 1px solid {LINE}; padding-left: 4px; }}
.pi-num {{ width: 28px; height: 28px; border-radius: 50%; background: {TINT}; color: {NAVY}; font-size: 14px;
  font-weight: 700; display: flex; align-items: center; justify-content: center; }}
.pi-num.solid {{ width: 24px; height: 24px; background: {NAVY}; color: #fff; font-size: 12px; }}
.pi-srow .nm {{ font-size: 15px; font-weight: 700; color: {INK}; }}
.pi-srow .v {{ font-size: 17px; font-weight: 700; color: {NAVY}; text-align: right; }}
.pi-srow .v.neg, .pi-neg {{ color: {BURNT} !important; }}

/* numbered and square-bullet lists in cards */
.pi-steps {{ margin-top: 22px; border-top: 1px solid {LINE}; }}
.pi-steps > div {{ display: flex; align-items: center; gap: 12px; min-height: 43px; box-sizing: border-box;
  padding: 6px 0; border-bottom: 1px solid {LINE}; font-size: 14px; color: {INK}; line-height: 20px; }}
.pi-steps .pi-num {{ flex: none; }}
.pi-steps > div:last-child {{ border-bottom: 0; }}
.pi-guards {{ display: grid; grid-template-columns: 1fr 1fr; column-gap: 32px; margin-top: 14px; }}
.pi-guards > div {{ border-top: 1px solid {LINE}; padding: 13px 0 12px 20px; font-size: 14px; color: {INK};
  line-height: 21px; position: relative; }}
.pi-guards > div::before {{ content: ""; position: absolute; left: 0; top: 20px; width: 8px; height: 8px;
  border-radius: 50%; background: {NAVY}; }}
.pi-guards b {{ color: {NAVY}; }}

/* worked example */
.pi-flow {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; padding: 14px 16px 14px; }}
.pi-flow .ft {{ font-size: 15px; font-weight: 700; color: {NAVY}; }}
.pi-flow .ft span {{ font-size: 13px; font-weight: 400; color: {MUTED}; }}
.pi-flow .row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 7px; margin-top: 12px; }}
.pi-flow .box {{ border: 1px solid {LINE}; border-radius: 3px; padding: 7px 10px 6px; background: #fff; }}
.pi-flow .box.total {{ background: #eef4fb; border-color: {BLUE_LIGHT}; }}
.pi-flow .box b {{ display: block; font-size: 17px; color: {NAVY}; line-height: 21px; }}
.pi-flow .box span {{ font-size: 12px; color: {MUTED}; }}
.pi-flow .op {{ background: {TINT}; border-radius: 2px; padding: 4px 6px; font-size: 13px; font-weight: 700; color: {INK};
  white-space: nowrap; }}
.pi-peryear {{ background: {NAVY}; border-radius: 6px; padding: 20px 22px 18px; color: #fff; }}
.pi-peryear .l {{ font-size: 13px; font-weight: 700; color: {NAV_TEXT}; }}
.pi-peryear .v {{ font-size: 40px; font-weight: 700; line-height: 48px; margin-top: 6px; padding-bottom: 12px;
  border-bottom: 1px solid #3a5a99; }}
.pi-peryear .r {{ display: flex; justify-content: space-between; font-size: 14px; margin-top: 7px; }}
.pi-peryear .r.b {{ font-weight: 700; }}
.pi-peryear .r.dd {{ font-weight: 700; color: {PEACH}; }}

/* stacked bars (cost by group) and signed bars (strategy values) */
.pi-stack {{ display: grid; grid-template-columns: 204px minmax(0,1fr) 72px; row-gap: 12px; column-gap: 10px;
  align-items: center; margin-top: 20px; }}
.pi-stack .lab {{ font-size: 13px; color: {INK}; }}
.pi-stack .bars {{ display: flex; height: 24px; }}
.pi-stack .val {{ font-size: 13px; font-weight: 700; color: {INK}; padding-left: 4px; }}
.pi-signed {{ display: grid; grid-template-columns: 350px minmax(0,1fr); row-gap: 22px; margin-top: 20px; align-items: center; }}
.pi-signed .lab {{ font-size: 13px; font-weight: 700; color: {INK}; }}
.pi-signed .lab .pi-pill {{ margin-top: 6px; }}
.pi-signed .plot {{ position: relative; height: 36px; }}
.pi-signed .axis {{ position: absolute; top: 0; bottom: 0; width: 1px; background: {GREY}; }}
.pi-signed .bar {{ position: absolute; top: 6px; height: 24px; }}
.pi-signed .txt {{ position: absolute; top: 10px; font-size: 13px; font-weight: 700; color: {INK}; white-space: nowrap; }}

/* fairness chart */
.pi-fair {{ display: grid; grid-template-columns: 162px minmax(0,1fr) 120px; row-gap: 9px; column-gap: 0;
  align-items: center; margin-top: 20px; }}
.pi-fair .lab {{ font-size: 13px; color: {INK}; }}
.pi-fair .plot {{ position: relative; height: 18px; }}
.pi-fair .bar {{ position: absolute; left: 0; top: 0; height: 18px; }}
.pi-fair .line {{ position: absolute; top: -5px; bottom: -4px; width: 0; border-left: 2px dashed {ORANGE}; }}
.pi-fair .val {{ font-size: 13px; font-weight: 700; padding-left: 62px; white-space: nowrap; }}
.pi-fair .ax {{ position: relative; height: 18px; font-size: 11px; color: {MUTED}; }}
.pi-fair .ax span {{ position: absolute; transform: translateX(-50%); white-space: nowrap; }}

/* strategy cards */
.pi-strat {{ background: #fff; border: 1px solid {LINE}; border-top: 3px solid; border-radius: 6px;
  padding: 20px 23px 22px; height: 100%; box-sizing: border-box; }}
.pi-strat .top {{ display: flex; justify-content: space-between; gap: 16px; }}
.pi-strat .t {{ font-size: 18px; font-weight: 700; color: {NAVY}; }}
.pi-strat .t + .pi-pill {{ margin-top: 10px; }}
.pi-strat .v {{ font-size: 24px; font-weight: 700; color: {NAVY}; text-align: right; white-space: nowrap; line-height: 28px; }}
.pi-strat .vn {{ font-size: 12px; color: {MUTED}; text-align: right; white-space: nowrap; }}
.pi-strat p {{ font-size: 14px; color: {INK}; line-height: 21px; margin: 12px 0 0; }}
.pi-strat p b {{ color: {NAVY}; }}
.pi-strat ul {{ margin: 6px 0 0; padding: 0 0 0 18px; }}
.pi-strat li {{ font-size: 14px; color: {INK}; line-height: 21px; margin: 0 0 6px; }}
.pi-strat li::marker {{ font-size: 11px; }}
.pi-strat .why {{ border-top: 1px solid {LINE}; padding-top: 12px; margin-top: 16px; }}
.pi-journey {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 12px; }}
.pi-journey > div {{ background: {TINT}; border-left: 3px solid; padding: 7px 12px; }}
.pi-journey b {{ display: block; font-size: 13px; color: {INK}; }}
.pi-journey .jv {{ font-size: 15px; font-weight: 700; color: {NAVY}; }}
.pi-journey .jn {{ font-size: 12px; color: {MUTED}; }}

/* implementation timeline */
.pi-tl {{ display: grid; grid-template-columns: 233px repeat(var(--m), minmax(0,1fr)); margin-top: 18px; }}
.pi-tl .mh {{ font-size: 11px; color: {MUTED}; text-align: center; padding-bottom: 8px; }}
.pi-tl .lane {{ font-size: 13px; color: {INK}; display: flex; align-items: center; height: 47px;
  border-top: 1px solid {GRID}; }}
.pi-tl .cell {{ border-top: 1px solid {GRID}; height: 47px; }}
.pi-tl .seg {{ align-self: center; height: 34px; margin: 0 1.5px; display: flex; align-items: center;
  justify-content: center; font-size: 12px; font-weight: 700; box-sizing: border-box; white-space: nowrap; overflow: hidden; }}
.pi-tl .seg.dash {{ border: 1px dashed {NAVY}; background: #fff; color: {NAVY}; }}

/* tables */
.pi-table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 14px; color: {INK}; }}
.pi-tw {{ border: 1px solid {LINE}; border-radius: 6px; overflow: hidden; background: #fff; }}
.pi-table th {{ background: {TINT}; color: {NAVY}; font-size: 12px; font-weight: 700; text-align: left;
  padding: 0 15px; height: 37px; border-bottom: 1px solid {LINE}; white-space: nowrap; }}
.pi-table td {{ padding: 0 15px; height: 38px; border-bottom: 1px solid {LINE}; white-space: nowrap; }}
.pi-table tr:last-child td {{ border-bottom: 0; }}
.pi-table.wrap td {{ white-space: normal; height: auto; padding: 9px 15px; vertical-align: top; line-height: 20px; }}
.pi-table td.lab {{ font-weight: 700; color: {NAVY}; }}
.pi-table td.plain {{ font-weight: 400; color: {INK}; }}
.pi-table .r {{ text-align: right; }}
.pi-table .c {{ text-align: center; }}
.pi-table .neg {{ color: {BURNT}; }}
.pi-table td.cut {{ max-width: 0; width: 100%; overflow: hidden; text-overflow: ellipsis; }}
.pi-story {{ table-layout: fixed; font-size: 13px; }}
.pi-story th {{ white-space: normal; background: #f5f8fd; }}
.pi-story td {{ overflow-wrap: anywhere; }}
.pi-story td .g {{ display: block; font-weight: 700; color: {NAVY}; cursor: help; }}
.pi-story tr.total td {{ background: {TINT}; font-weight: 700; color: {NAVY}; }}
.pi-gbadge {{ display: inline-block; margin-top: 6px; padding: 2px 8px; border-radius: 10px; font-size: 11px;
  font-weight: 700; line-height: 16px; }}

/* widgets */
.stApp [data-testid="stWidgetLabel"] p {{ font-size: 13px; font-weight: 700; color: {MUTED}; }}
.stApp [data-baseweb="select"] > div {{ background: #fff; border: 1px solid {LINE}; border-radius: 4px; }}
.stApp [data-baseweb="select"] div {{ font-size: 15px; color: {INK}; }}
[class*="st-key-pick_"] [data-testid="stButtonGroup"] > div {{ gap: 7px !important; }}
[class*="st-key-pick_"] button {{ border: 1px solid {NAVY} !important; border-radius: 3px !important; min-height: 39px;
  height: 39px; padding: 0 16px !important; background: #fff !important; }}
[class*="st-key-pick_"] button p {{ color: {NAVY} !important; font-size: 14px !important; font-weight: 700 !important; }}
[class*="st-key-pick_"] button[kind$="Active"], [class*="st-key-pick_"] button[data-testid$="Active"] {{
  background: {NAVY} !important; }}
[class*="st-key-pick_"] button[kind$="Active"] p, [class*="st-key-pick_"] button[data-testid$="Active"] p {{
  color: #fff !important; }}
[class*="st-key-links_"] {{ gap: 22px; align-items: center; }}
[class*="st-key-links_"] a[data-testid="stPageLink-NavLink"] {{ padding: 0; background: transparent !important; }}
[class*="st-key-links_"] a[data-testid="stPageLink-NavLink"] p {{ color: {NAVY}; font-weight: 700; font-size: 14px; }}
[class*="st-key-links_"] a[data-testid="stPageLink-NavLink"] p::after {{ content: " \\2192"; }}
.pi-vt {{ display: inline-block; padding: 1px 8px; border-radius: 9px; font-size: 12px; font-weight: 700; color: #fff;
  margin-right: 4px; }}

/* footer */
.pi-footer {{ border-top: 1px solid {LINE}; margin: 4px calc(-1 * var(--pi-g)) 0;
  padding: 18px var(--pi-g) 30px; display: flex; justify-content: space-between; gap: 24px;
  font-size: 12px; color: {MUTED}; }}
.pi-footer span:last-child {{ white-space: nowrap; }}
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


def short(v: float, m: int = 2, k: int = 0, plus: bool = False) -> str:
    """$573M / $2.32M / -$17K / $816: millions with m decimals (none from $100M),
    thousands with k."""
    a = abs(float(v))
    if round(a, -4) >= 1e8:
        body = f"${a / 1e6:,.0f}M"
    elif round(a, -4) >= 1e6:
        body = f"${a / 1e6:,.{m}f}M"
    elif round(a, -k) >= 1e3:
        body = f"${a / 1e3:,.{k}f}K"
    else:
        body = f"${a:,.0f}"
    return _sign(v, plus) + body


def whole(v: float, plus: bool = False) -> str:
    """$2,965,252 or -$161 (true minus sign)."""
    r = round(float(v))
    return _sign(r, plus) + f"${abs(r):,.0f}"


def cents(v: float) -> str:
    """$186.48."""
    return _sign(v) + f"${abs(float(v)):,.2f}"


def pct(v: float, d: int = 0) -> str:
    return "" if is_na(v) else f"{v * 100:.{d}f}%".replace("-", MINUS)


def is_na(v) -> bool:
    return v is None or (not isinstance(v, str) and pd.isna(v))


# ---------- building blocks ----------

def pill(kind: str) -> str:
    label, fill, border, ink = PILLS[kind]
    return f'<span class="pi-pill" style="background:{fill};border-color:{border};color:{ink}">{label}</span>'


def status_pill(status: str, text: str) -> str:
    """A strategy status in words, in its status colours."""
    fill, border, ink = STATUS_PILLS[status]
    return (f'<span class="pi-pill" style="background:{fill};border-color:{border};color:{ink}">'
            f'{escape(text)}</span>')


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


def headline(markup: str) -> None:
    """The page's headline sentence after the orange dash. `markup` is built by
    the caller from numbers (bold figures in <b>), never from data text."""
    html(f'<div class="pi-headline"><span class="dash"></span>{markup}</div>')


def band(title: str, kind: str | None, note: str = "") -> str:
    """A small band heading: "The four strategies [Recommendation] Base case"."""
    return (f'<div class="pi-band"><span class="t">{escape(title)}</span>{pill(kind) if kind else ""}'
            f'<span>{escape(note)}</span></div>')


def section(title: str, subtitle: str = "", rule: bool = True) -> None:
    sub = f'<div class="pi-section-sub">{escape(subtitle)}</div>' if subtitle else ""
    html(f'<div class="{"pi-section-wrap" if rule else ""}"><div class="pi-section">{escape(title)}</div>{sub}</div>')


def kpi_html(items: list[tuple]) -> str:
    """KPI cards: (label, value, note or None, top-border colour[, "neg"])."""
    cells = []
    for item in items:
        label, value, note, accent = item[:4]
        neg = len(item) > 4 and item[4] == "neg"
        cells.append(f'<div class="pi-kpi" style="border-top-color:{accent}"><div class="l">{escape(label)}</div>'
                     f'<div class="v{" neg" if neg else ""}">{escape(value)}</div>'
                     f'{f"<div class=n>{note}</div>" if note else ""}</div>')
    return f'<div class="pi-kpis" style="grid-template-columns:repeat({len(items)},minmax(0,1fr))">{"".join(cells)}</div>'


def kpis(items: list[tuple], where=st) -> None:
    """`note` is HTML built by the caller from numbers, never from data text."""
    html(kpi_html(items), where=where)


def card_head(title: str, kind: str | None, subtitle: str | None = None, big: bool = False) -> str:
    p = pill(kind) if kind else ""
    sub = f'<div class="pi-card-sub">{escape(subtitle)}</div>' if subtitle else ""
    return (f'<div class="pi-card-head"><span class="pi-card-title{" big" if big else ""}">{escape(title)}</span>{p}'
            f'</div>{sub}')


def card(key: str, where=st):
    """A white bordered card (a keyed container styled by CSS)."""
    return where.container(key=f"card_{key}")


def scenario_control(key: str, scenarios: list[str], current: str, where=st) -> str:
    """The joined Conservative / Base / Aggressive buttons with the "Scenario"
    label (as on the Rewards system); returns the chosen scenario."""
    with where.container(key=f"scnrow_{key}", horizontal=True, width="content"):
        html('<span class="pi-scn-lab">Scenario</span>', width="content")
        with st.container(key=f"scn_{key}", width="content"):
            pick = st.segmented_control("Scenario", scenarios, default=current, format_func=str.capitalize,
                                        key=f"scnw_{key}", label_visibility="collapsed")
    pick = pick or current
    st.session_state["scenario"] = pick
    return pick


def legend_row(items: list[tuple[str, str]]) -> str:
    """(text, colour); a colour "outline" draws a white square with a dashed navy border."""
    def sq(c):
        return (f'<i style="background:#fff;border:1px dashed {NAVY}"></i>' if c == "outline"
                else f'<i style="background:{c}"></i>')
    return '<div class="pi-legend-row">' + "".join(f'<span>{sq(c)}{escape(t)}</span>' for t, c in items) + "</div>"


def list_box(title: str, points: list[str], tone: str = "tint") -> str:
    """A tinted box with a title and bullet points (HTML built by the caller)."""
    return (f'<div class="pi-list {tone}"><div class="h">{escape(title)}</div><ul>'
            + "".join(f"<li>{p}</li>" for p in points) + "</ul></div>")


def tiles(items: list[tuple]) -> None:
    """Status tiles: (name, colour red|amber|green|grey, state, basis). The chip
    says Act / Watch / OK / Note in words, never colour alone."""
    cells = []
    for name, colour, state, basis in items:
        word, fill, top, chip = TILES[colour]
        cells.append(f'<div class="pi-tile" style="background:{fill};border-top-color:{top}"><div class="nm">'
                     f'{escape(name)}</div><div class="st"><span class="chip" style="background:{chip}">{word}</span>'
                     f'{escape(state)}</div><div class="bs">{escape(basis)}</div></div>')
    html(f'<div class="pi-tiles">{"".join(cells)}</div>')


def table_html(columns: list[tuple[str, str]], rows: list[list], first: str = "lab",
               widths: list[str] | None = None, wrap: bool = False) -> str:
    """A mock-up table. columns = (header, "l" | "r" | "c"); a row's cells are
    text or (text, css class)."""
    cols = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    head = "".join(f'<th class="{a if a != "l" else ""}">{escape(h)}</th>' for h, a in columns)
    body = []
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            text, cls = cell if isinstance(cell, tuple) else (cell, "")
            align = columns[i][1] if columns[i][1] != "l" else ""
            lab = first if i == 0 else ""
            title = f' title="{escape(text)}"' if "cut" in cls else ""
            cells.append(f'<td class="{lab} {align} {cls}"{title}>{escape(text)}</td>')
        body.append(f"<tr>{''.join(cells)}</tr>")
    return (f'<div class="pi-tw"><table class="pi-table{" wrap" if wrap else ""}"><colgroup>{cols}</colgroup>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def flow(title: str, sub: str, items: list[tuple[str, str, str]]) -> str:
    """One cost flow of the worked example: ("box" | "total", value, label) or
    ("op", text, "")."""
    parts = [f'<span class="op">{escape(a)}</span>' if kind == "op" else
             f'<div class="box{" total" if kind == "total" else ""}"><b>{escape(a)}</b><span>{escape(b)}</span></div>'
             for kind, a, b in items]
    return (f'<div class="pi-flow"><div class="ft">{escape(title)} <span>{escape(sub)}</span></div>'
            f'<div class="row">{"".join(parts)}</div></div>')


def chrome(current: str, pages: dict, data_line: str, other_systems: list[tuple[str, str, str]]) -> None:
    """The navy header (logo, system name, page links) and the data strip
    (what is loaded, the other ProfitInsight systems)."""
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


def footer() -> None:
    html('<div class="pi-footer"><span>Post-change figures are expected values under illustrative assumptions; '
         'customer responses have not been measured. The next step is always a pilot with a holdout.</span>'
         f'<span>Profit Insight, {SYSTEM}</span></div>')


def links(key: str, items: list[tuple[str, str]], pages: dict) -> None:
    """A row of page links (label, url path), e.g. to the pages not in the header."""
    with st.container(key=f"links_{key}", horizontal=True):
        for label, url in items:
            if url in pages:
                st.page_link(pages[url], label=label)
            else:
                html(f'<b style="color:{NAVY}">{escape(label)}</b>', width="content")


# ---------- value types (analyst pages) ----------

VALUE_TYPE_COLOURS = {"measured": "#15803d", "regulatory": "#7c3aed", "business": "#b45309",
                      "workbook": "#0891b2", "derived": "#334155"}
VALUE_TYPE_LABELS = {"measured": "Measured", "regulatory": "Assumed (regulatory)",
                     "business": "Assumed (business)", "workbook": "Workbook estimate", "derived": "Derived"}


def vt(kind: str) -> str:
    """A small coloured badge for a value type (measured / assumed / ...)."""
    return (f'<span class="pi-vt" style="background:{VALUE_TYPE_COLOURS[kind]}">'
            f"{escape(VALUE_TYPE_LABELS[kind])}</span>")
