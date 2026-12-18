"""Shared state for the Unused Credit Line Management app: the dataset in use
(precomputed samples only - the app never runs the full build), the
assumptions (config defaults, editable in this session only), the cached
results, and formatting helpers.

Adapted from rewards_app/lib/state.py on feature/l1-rewards-system (495b0ec):
the page-link registry, the session-config pattern and the formatters are
copied; loading reads this module's samples. Not merged; self-contained.

The view (revision C): "executive" (default) shows plain labels, no
formulas, value-type badges, technical column names or wide tables;
"analyst" shows everything. Revision E: the executive view tells the project
report's story on the stress book; the dataset switch is in the analyst view
only. Design mock-up (Dec 2026): the view switch and the dataset sit under
every page (more_detail), next to the links to the analyst pages.
"""
from __future__ import annotations
import copy
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.unused_lines import assumptions as A, data as D, segments as SG  # noqa: E402
from engine.unused_lines import levers as L, treatment as T, exposure as X, strategies as ST  # noqa: E402
from unused_lines_app.lib import guide as G  # noqa: E402

SAMPLE_DIR = ROOT / "samples" / "unused_lines"
# "portfolio" (default, Dec 2026): the same 100,000 customers as Customer
# Economics and Rewards, screened on Customer Economics card scope, so the
# three systems' figures reconcile. The stress book and the 5k demo stay in
# the analyst view.
DATASETS = {"portfolio": SAMPLE_DIR / "portfolio", "stress": SAMPLE_DIR / "stress", "demo": SAMPLE_DIR / "demo"}
DEFAULT_DATASET = "portfolio"
LABEL = ("Assumes the March 2026 Basel III endgame proposal is adopted as proposed; LCR outflow applied "
         "conservatively to all unused card lines. Capital ratio, cost of equity and carry are illustrative.")
PAGES: dict = {}  # url_path -> st.Page, registered by Home.py on every run
VIEWS = {"executive": "Executive view", "analyst": "Analyst view"}
DEFAULT_VIEW = "executive"


# ------------------------------------------------------------------ data
# Memory: every cache below is st.cache_resource - one copy per server
# process, shared by all sessions, never copied on access - and holds either
# the dataset itself or small result tables. A 100k-customer frame is about
# 0.2 GB; keeping one per session (or full per-lever tables per run) is what
# exhausted the hosted instance. Treat every returned object as read-only.
@st.cache_resource(show_spinner=False, max_entries=2)
def _load(name: str):
    d = DATASETS[name]
    acc, meta = D.load_account_frame(d / "accounts.parquet")
    info = json.loads((d / "meta.json").read_text())
    ev = pd.read_parquet(d / "engine_view.parquet")
    return acc, meta, info, ev


def monthly_for(name: str, account: str) -> pd.DataFrame:
    """The 12 cycles of one account, read straight from the file (no copy of
    the whole table in memory)."""
    import pyarrow.parquet as pq
    t = pq.read_table(DATASETS[name] / "monthly.parquet", filters=[("Masked Account Number", "=", account)])
    return t.to_pandas()


def dataset() -> str:
    """The shared 100,000-customer portfolio in the executive view; the
    analyst view can switch to the stress book or the 5k demo."""
    return st.session_state.get("dataset", DEFAULT_DATASET) if analyst() else DEFAULT_DATASET


def data():
    """(account frame, meta, dataset info, engine view) of the dataset in use."""
    return _load(dataset())


def info() -> dict:
    return data()[2]


# ------------------------------------------------------------------ view
def view() -> str:
    return st.session_state.get("view", DEFAULT_VIEW)


def analyst() -> bool:
    return view() == "analyst"


DATASET_NAMES = {"portfolio": "100,000-customer portfolio (shared with Customer Economics)",
                 "stress": "Synthetic stress book", "demo": "5k demo (standard bank)"}


def data_line() -> str:
    """The strip's "Data loaded" line (HTML; built from numbers and fixed text)."""
    i, f = info(), frame()
    open_ = int((f["open_at_reporting_date"] & ~f["charged_off"]).sum())
    return (f"<b>Data loaded:</b> {DATASET_NAMES[dataset()]}: {i['customers']:,} customers, {open_:,} open cards, "
            "assumes the March 2026 Basel III endgame proposal is adopted")


def more_detail() -> None:
    """Under every page: links to the analyst pages, the Analyst view switch and,
    in that view, the dataset."""
    from unused_lines_app.lib import theme as T
    T.html('<div class="pi-note" style="border-top:1px solid #d9dfea;padding-top:18px"><b>More detail.</b> The '
           "analyst pages hold the assumptions, every strategy's parts, the data and the reconciliation. The "
           "Analyst view adds formulas and full tables to every page.</div>")
    with st.container(key="links_more", horizontal=True):
        for url, label in [("whatif", "What-if"), ("guide", "Strategy guide"), ("data", "Data and calibration"),
                           ("technical", "Technical")]:
            page_link(url, label, "")
        st.toggle("Analyst view", key="analyst_toggle", value=analyst(), on_change=_set_view)
        if analyst():
            st.radio("Dataset", list(DATASET_NAMES), key="dataset", format_func=DATASET_NAMES.get, horizontal=True,
                     label_visibility="collapsed")


def _set_view() -> None:
    st.session_state["view"] = "analyst" if st.session_state["analyst_toggle"] else "executive"


def term(key: str) -> str:
    """The label for a figure in the current view (guide.TERMS)."""
    tech, plain, _ = G.TERMS[key]
    return tech if analyst() else plain


def define(key: str) -> str:
    """One-line definition, shown on hover."""
    return G.TERMS[key][2]


# ------------------------------------------------------------- assumptions
def cfg() -> dict:
    if "cfg" not in st.session_state:
        st.session_state["cfg"], st.session_state["cfg_sha"] = A.load()
        st.session_state["cfg_default"] = copy.deepcopy(st.session_state["cfg"])
    return st.session_state["cfg"]


def cfg_edited() -> bool:
    cfg()
    return st.session_state["cfg"] != st.session_state["cfg_default"]


def set_cfg(new: dict) -> None:
    A.validate(new)
    st.session_state["cfg"] = new


def reset_cfg() -> None:
    st.session_state["cfg"] = copy.deepcopy(st.session_state["cfg_default"])


def scenario() -> str:
    return st.session_state.get("scenario", "base")


def _cfg_json() -> str:
    return json.dumps(cfg(), sort_keys=True)


# ----------------------------------------------------------------- results
def _build(name: str, c: dict) -> pd.DataFrame:
    acc, meta, _, ev = _load(name)
    acc = acc.copy()
    prot = ev.set_index("Masked Customer Number")
    acc["protected"] = acc["customer"].map(prot["protected"]).fillna(False).astype(bool)
    acc["suppression_reason"] = acc["customer"].map(prot["suppression_reason"]).fillna("")
    return SG.build(acc, meta, c)


@st.cache_resource(show_spinner="Segmenting the accounts…", max_entries=3)
def _frame(name: str, cfg_json: str) -> pd.DataFrame:
    return _build(name, json.loads(cfg_json))


def frame() -> pd.DataFrame:
    """The segmented, costed account frame (shared; recomputed only when the
    dataset or the assumptions change). Read-only."""
    return _frame(dataset(), _cfg_json())


@st.cache_resource(show_spinner="Valuing the levers…", max_entries=10)
def _run(name: str, cfg_json: str, scn: str, multiplier: float) -> dict:
    c = json.loads(cfg_json)
    f = _frame(name, cfg_json)
    res = L.run(f, c, scn, multiplier)
    out = {"summary": L.summary(res, c, f), "levers": L.lever_table(res, c, f),
           "segments": L.segment_table(res, c, f), "strategies": ST.summary(ST.run(res, c), c)}
    # Only what the treatment designer needs is kept from the per-account run.
    out["res"] = {"scope": res["scope"],
                  "selection": res["selection"][["decrease", "campaign", "closure", "cut", "new_line"]],
                  "per_lever": {k: res["per_lever"][k][["eligible"]] for k in L.EXTRA_LEVERS}}
    return out


def run(scn: str | None = None, multiplier: float = 1.0) -> dict:
    return _run(dataset(), _cfg_json(), scn or scenario(), float(multiplier))


@st.cache_resource(show_spinner="Valuing every customer…", max_entries=3)
def _accounts(name: str, cfg_json: str, scn: str) -> pd.DataFrame:
    from unused_lines_app.lib import customer_values as CV
    return CV.compute(_frame(name, cfg_json), json.loads(cfg_json), scn)


def accounts(scn: str | None = None) -> pd.DataFrame:
    """Per selected card: each strategy step's value, the overlap line and
    the year-1 total (customer_values.compute). Shared and read-only."""
    return _accounts(dataset(), _cfg_json(), scn or scenario())


@st.cache_resource(show_spinner="Valuing the alternative setting…", max_entries=6)
def _alt(name: str, cfg_json: str, overrides_json: str) -> dict:
    """Base-scenario headline under an alternative setting (e.g. the fixed
    cost basis). Only the small summary is kept, not the frame."""
    c = A.with_overrides(json.loads(cfg_json), json.loads(overrides_json))
    f = _build(name, c)
    res = L.run(f, c, "base")
    st_ = ST.summary(ST.run(res, c), c)
    return {"summary": L.summary(res, c, f), "screened": int(f["screened"].sum()),
            "card_profit": float(f.loc[f["screened"], "card_profit"].sum()),
            "strategies": {k: v for k, v in st_.items() if k != "table"}}


def alt(overrides: dict) -> dict:
    return _alt(dataset(), _cfg_json(), json.dumps(overrides, sort_keys=True))


@st.cache_resource(show_spinner=False, max_entries=2)
def _calibration(name: str) -> pd.DataFrame | None:
    p = ROOT / "specs" / "unused_line_management" / (
        "CALIBRATION_unused_line_stress.csv" if name == "stress" else "CALIBRATION_demo.csv")
    return pd.read_csv(p) if p.exists() else None


def calibration() -> pd.DataFrame | None:
    return _calibration(dataset())


@st.cache_resource(show_spinner="Running the stress test…", max_entries=3)
def _stress(name: str, cfg_json: str, scn: str) -> pd.DataFrame:
    return L.stress(_frame(name, cfg_json), json.loads(cfg_json), scn)


def stress(scn: str = "base") -> pd.DataFrame:
    return _stress(dataset(), _cfg_json(), scn)


def worklists() -> dict:
    ev = data()[3]
    return {code: ev.loc[ev[f"in_{code}"], ["Masked Customer Number"]] for code in ["L1", "L3", "L5"]
            if f"in_{code}" in ev}


@st.cache_resource(show_spinner="Designing the treatments…", max_entries=3)
def _treatment(name: str, cfg_json: str) -> pd.DataFrame:
    c = json.loads(cfg_json)
    f = _frame(name, cfg_json)
    res = _run(name, cfg_json, c["treatment"]["scenario_for_recommendations"], 1.0)["res"]
    ev = _load(name)[3]
    wl = {code: ev.loc[ev[f"in_{code}"], ["Masked Customer Number"]] for code in ["L1", "L3", "L5"]
          if f"in_{code}" in ev}
    return T.design(f, c, res, wl)


def treatment() -> pd.DataFrame:
    return _treatment(dataset(), _cfg_json())


@st.cache_resource(show_spinner="Running the fairness test…", max_entries=3)
def _fairness(name: str, cfg_json: str) -> dict:
    return T.fairness(_frame(name, cfg_json), _treatment(name, cfg_json), json.loads(cfg_json))


def fairness() -> dict:
    return _fairness(dataset(), _cfg_json())


# ------------------------------------------------------------------ page bits
def page_link(url_path: str, label: str, icon: str | None = None, where=st, **kw) -> None:
    """Link to another page; plain text when a page runs on its own (tests)."""
    page = PAGES.get(url_path)
    if page is not None:
        where.page_link(page, label=label, icon=icon or None, **kw)
    else:
        where.markdown(f"**{label}**")


def header(title: str, subtitle: str, legend: str = "inline") -> None:
    """Page title with the strategy badge and the pill legend (theme.heading),
    and a warning when assumptions are edited in this session."""
    from unused_lines_app.lib import theme as T
    T.heading(title, subtitle, legend)
    if cfg_edited():
        st.warning("Assumptions edited in this session (exploration only) - figures differ from the agreed "
                   "defaults. Reset on **What-if**.")


def md(text: str, where=st, **kw) -> None:
    """st.markdown with dollar signs escaped: Streamlit reads text between two
    "$" as a math formula. Raw HTML (unsafe_allow_html) is not affected."""
    where.markdown(text if kw.get("unsafe_allow_html") else text.replace("$", "\\$"), **kw)


def cap(text: str, where=st) -> None:
    """st.caption with dollar signs escaped (see md)."""
    where.caption(text.replace("$", "\\$"))


def seg_label(key: str) -> str:
    """Segment name: plain in the executive view, technical in the analyst view."""
    if not analyst():
        return G.PLAIN_SEGMENTS.get(key, key)
    return cfg()["segments"]["labels"].get(key, key)


usd = lambda v: "" if pd.isna(v) else (f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}")  # noqa: E731
pct = lambda v: "" if pd.isna(v) else f"{v:.1%}"  # noqa: E731


def signed(v: float) -> str:
    return ("+" if v >= 0 else "") + usd(v)
