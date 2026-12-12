"""Customers not in any strategy (app/lib/exclusions.py GROUPS).

- groups_table: the Executive summary's "Customers not in any strategy"
  table, drawn as a small st.components.v2 component so each group name is a
  link. A click opens app/pages/03_Not_In_Strategy.py with ?group=<key> in
  the same session (st.switch_page), so a loaded portfolio is kept.
- filters and table: that page's list, laid out like the customer economics
  table (app/lib/customer_table.py) with the reason in place of the routed
  strategy. A customer ID opens the same pop-up (app/lib/customer_detail.py).
"""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from app.lib import customer_detail as CD, customer_grid as GRID, exclusions as EX, nav, theme as T

ALL = "All"
K = "Masked Customer Number"
NEP = "trailing_12m_net_economic_profit"
COLUMNS = [K, "Segment", "Credit Score Band", "cev_band", "net_band", NEP]
NAMES = {key: name for key, name, _ in EX.GROUPS}
WHY = {key: why for key, _, why in EX.GROUPS}
PROTECTED = {"hardship", "accommodation-plan", "scra"}
QUERY = "group"
PAGE_KEY = "nis"  # the widget keys' prefix on app/pages/03_Not_In_Strategy.py


def reason(key: str) -> str:
    """The reason column's text: the group's name, marked when protected."""
    return f"Protected: {NAMES[key]}" if key in PROTECTED else NAMES[key]


# ------------------------------------------------------------ Executive summary table
ROW_PX = 30
CSS = T.scale_px(f"""
.xt {{ display: grid; grid-template-columns: minmax(0,1.4fr) minmax(0,1.7fr) 110px 90px; font-family: {T.FONT};
  font-size: 13px; color: {T.INK}; }}
.xt > div {{ height: {ROW_PX}px; padding: 0 10px; border-bottom: 1px solid {T.LINE}; box-sizing: border-box;
  display: flex; align-items: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.xt .h {{ font-weight: 700; color: {T.NAVY}; background: {T.TINT}; }}
.xt .r {{ justify-content: flex-end; }}
.xt .m {{ color: {T.MUTED}; }}
.xt .t {{ font-weight: 700; border-bottom: none; }}
.xt a {{ color: {T.LINK}; text-decoration: underline; text-decoration-color: {T.BLUE_LIGHT};
  text-underline-offset: 3px; cursor: pointer; }}
.xt a:hover {{ color: {T.ORANGE}; text-decoration-color: {T.ORANGE}; }}
""")

JS = """
export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  let root = parentElement.querySelector('.xt');
  if (!root) {
    root = document.createElement('div');
    root.className = 'xt';
    parentElement.appendChild(root);
  }
  root.onclick = (e) => {
    const a = e.target.closest('a[data-g]');
    if (!a) return;
    e.preventDefault();
    setTriggerValue('open', a.dataset.g);
  };
  root.innerHTML = data.html;
}
"""

_GROUPS = st.components.v2.component("pi_excluded_groups", css=CSS, js=JS)


def groups_table(counts: dict[str, int], total: int, excluded: int) -> None:
    """The groups with their customer counts and shares of `total`; a click on
    a group opens the list of its customers."""
    share = lambda n: f"{n / max(total, 1):.1%}"  # noqa: E731
    cells = "".join(f'<div class="h{" r" if i > 1 else ""}">{h}</div>'
                    for i, h in enumerate(["Group", "Why no strategy applies", "Customers", "Share"]))
    cells += "".join(
        f'<div><a href="#" data-g="{key}" title="List the {counts[key]:,} customers in this group">'
        f'{escape(name)}</a></div><div class="m" title="{escape(why)}">{escape(why)}</div>'
        f'<div class="r">{counts[key]:,}</div><div class="r m">{share(counts[key])}</div>'
        for key, name, why in EX.GROUPS)
    cells += (f'<div class="t"><a href="#" data-g="" title="List all {excluded:,} customers">Total</a></div>'
              f'<div class="t"></div><div class="t r">{excluded:,}</div><div class="t r">{share(excluded)}</div>')
    height = T.fs(ROW_PX) * (len(EX.GROUPS) + 2) + 2
    result = _GROUPS(key="excluded_groups", data={"html": cells}, height=height, on_open_change=lambda: None)
    clicked = result.get("open") if result is not None else None
    if clicked is not None:
        st.session_state.pop(f"{PAGE_KEY}_from", None)  # so the page applies this group even if shown before
        st.switch_page(nav.NOT_IN_STRATEGY, query_params={QUERY: clicked} if clicked else None)


# ------------------------------------------------------------ the page's list
def filters(result: dict, key: str) -> pd.DataFrame:
    """The five filters in one row (Reason in place of Routed strategy, set
    from ?group= when the page is opened from the Executive summary); returns
    the matching customers, largest loss first, with a `reason` column."""
    rows = EX.excluded_customers(result, COLUMNS)
    picked = st.query_params.get(QUERY, "")
    if st.session_state.get(f"{key}_from") != picked:  # opened (again) from a group link
        st.session_state[f"{key}_from"] = picked
        st.session_state[f"{key}_reason"] = picked if picked in NAMES else ALL
    c = st.columns(5, gap="small")
    seg = c[0].selectbox("Segment", [ALL] + sorted(rows["Segment"].dropna().astype(str).unique()), key=f"{key}_seg")
    bands = sorted(rows["Credit Score Band"].dropna().unique(), key=T.band_sort_key)
    band = c[1].selectbox("Credit score band", [ALL] + bands, format_func=lambda b: b if b == ALL else T.band_label(b),
                          key=f"{key}_band")
    present = set(rows["cev_band"].astype(str))
    value = c[2].selectbox("Value band", [ALL] + [b for b in T.VALUE_BANDS if b in present], key=f"{key}_value")
    net = c[3].selectbox("Profit or loss", [ALL, "Profit", "Neutral", "Loss"], key=f"{key}_net")
    group = c[4].selectbox("Reason not in a strategy", [ALL] + list(NAMES), key=f"{key}_reason",
                           format_func=lambda g: g if g == ALL else reason(g))

    mask = pd.Series(True, index=rows.index)
    if seg != ALL:
        mask &= rows["Segment"].astype(str) == seg
    if band != ALL:
        mask &= rows["Credit Score Band"] == band
    if value != ALL:
        mask &= rows["cev_band"].astype(str) == value
    if net != ALL:
        mask &= rows["net_band"] == net
    if group != ALL:
        mask &= rows["group"] == group
    return rows.loc[mask].sort_values(NEP)


def table(rows: pd.DataFrame, result: dict, key: str, visible_rows: int = 20) -> None:
    total = EX.summary(result)["excluded"]
    which = f"{len(rows):,} matching customers ({total:,} in all)" if len(rows) < total else f"all {total:,} customers"
    T.html(f'<div class="pi-note">Showing {which}, largest loss first. Scroll the table to see more. Click a '
           "customer ID to see why they are profitable or unprofitable. Hover on a reason for what it means.</div>")
    if rows.empty:
        T.html('<div class="pi-note">No customers match these filters.</div>')
        return
    clicked = GRID.render(rows, f"{key}_grid", visible_rows,
                          ("Reason not in a strategy", rows["group"].map(reason), {reason(k): WHY[k] for k in NAMES}))
    if clicked and clicked.startswith("c:"):
        CD.open_dialog(result, clicked[2:])
