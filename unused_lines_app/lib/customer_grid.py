"""The customer table on The four strategies as a small st.components.v2
component, in the Customer Economics and Rewards systems' customer table
style (one scrolling table, burnt-orange losses, links for the customer ID
and the strategy). Only the rows in view are put in the page, so ~41,000
selected cards scroll smoothly.

Clicking a link sends one trigger value back to Python, "c:<account>"
(customer) or "s:<account>" (strategy), which
unused_lines_app/lib/customer_table.py turns into the matching pop-up."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from unused_lines_app.lib import theme as T

LINK = "#2c5c9c"
# Column widths: Customer ID, Group, Unused credit, Strategy, Card profit, Recovered.
WIDTHS = "11fr 17fr 12fr 30fr 13fr 17fr"
# Row heights before scaling; the CSS scales them with the rest, Python and JS use the scaled values.
ROW_PX, HEAD_PX = 34, 40
ROW_HEIGHT, HEAD_HEIGHT = T.fs(ROW_PX), T.fs(HEAD_PX)

CSS = T.scale_px(f"""
.pg {{ font-family: {T.FONT}; color: {T.INK}; background: #fff; border: 1px solid {T.LINE}; border-radius: 6px;
  overflow: hidden; }}
.pg-head, .pg-row {{ display: grid; grid-template-columns: {WIDTHS}; align-items: center; padding: 0 14px;
  column-gap: 10px; box-sizing: border-box; }}
.pg-head {{ height: {HEAD_PX}px; background: {T.TINT}; border-bottom: 1px solid {T.LINE}; color: {T.NAVY};
  font-size: 12px; font-weight: 700; line-height: 14px; }}
.pg-scroll {{ overflow-y: auto; position: relative; }}
.pg-body {{ position: relative; }}
.pg-row {{ position: absolute; left: 0; right: 0; height: {ROW_PX}px; border-bottom: 1px solid {T.LINE};
  font-size: 14px; }}
.pg-row:hover {{ background: #f7f9fc; }}
.pg .r {{ text-align: right; }}
.pg-head > div:nth-child(4), .pg-row > div:nth-child(4) {{ padding-left: 16px; }}
.pg .cut {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.pg a {{ color: {LINK}; font-weight: 700; text-decoration: underline; text-decoration-color: {T.BLUE_LIGHT};
  text-underline-offset: 3px; cursor: pointer; }}
.pg a.s {{ font-weight: 400; }}
.pg a:hover {{ color: {T.ORANGE}; text-decoration-color: {T.ORANGE}; }}
.pg .neg {{ color: {T.BURNT}; font-weight: 700; }}
.pg .pos {{ color: {T.NAVY}; font-weight: 700; }}
.pg .zero {{ color: {T.MUTED}; }}
""")

JS = """
export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  let root = parentElement.querySelector('.pg');
  if (!root) {
    root = document.createElement('div');
    root.className = 'pg';
    root.innerHTML = '<div class="pg-head"></div><div class="pg-scroll"><div class="pg-body"></div></div>';
    parentElement.appendChild(root);
  }
  // One listener, replaced on every render so it always uses this render's setter.
  root.onclick = (e) => {
    const a = e.target.closest('a[data-a]');
    if (!a) return;
    e.preventDefault();
    setTriggerValue('open', a.dataset.a + ':' + a.dataset.id);
  };
  const d = data;
  const head = root.querySelector('.pg-head');
  const scroll = root.querySelector('.pg-scroll');
  const body = root.querySelector('.pg-body');
  head.innerHTML = d.headers.map((h, i) => `<div class="${i === 2 || i >= 4 ? 'r' : ''}">${h}</div>`).join('');
  const rowH = d.row_h, n = d.id.length;
  scroll.style.height = (Math.min(d.visible, n) * rowH) + 'px';
  body.style.height = (n * rowH) + 'px';
  if (root.dataset.sig !== d.sig) { scroll.scrollTop = 0; root.dataset.sig = d.sig; }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const money = (v) => (v < 0 ? '\\u2212' : '') + '$' + Math.abs(v).toLocaleString('en-US', {maximumFractionDigits: 0});
  const cls = (v) => v < 0 ? 'neg' : v > 0 ? 'pos' : 'zero';
  function draw() {
    const first = Math.max(0, Math.floor(scroll.scrollTop / rowH) - 10);
    const last = Math.min(n, Math.ceil((scroll.scrollTop + scroll.clientHeight) / rowH) + 10);
    let html = '';
    for (let i = first; i < last; i++) {
      const id = esc(d.id[i]);
      const plan = d.plans[d.plan[i]];
      html += `<div class="pg-row" style="top:${i * rowH}px">`
        + `<div class="cut"><a href="#" data-a="c" data-id="${id}" title="This customer's card, why it was selected and what it costs">${esc(d.customer[i])}</a></div>`
        + `<div class="cut" title="${esc(d.groups[d.group[i]])}">${esc(d.groups[d.group[i]])}</div>`
        + `<div class="r">${money(d.unused[i])}</div>`
        + `<div class="cut"><a class="s" href="#" data-a="s" data-id="${id}" title="${esc(plan)}: the problem, what changes for this customer, how it is put in place and what it is worth">${esc(plan)}</a></div>`
        + `<div class="r"><span class="${cls(d.profit[i])}">${money(d.profit[i])}</span></div>`
        + `<div class="r"><span class="${cls(d.recovered[i])}">${money(d.recovered[i])}</span></div>`
        + `</div>`;
    }
    body.innerHTML = html;
  }
  let pending = false;
  scroll.onscroll = () => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; draw(); });
  };
  draw();
}
"""

_GRID = st.components.v2.component("pi_unused_customer_grid", css=CSS, js=JS)


def _codes(values: pd.Series) -> tuple[list[int], list[str]]:
    codes, names = pd.factorize(values, sort=False)
    return codes.tolist(), [str(x) for x in names]


def render(rows: pd.DataFrame, headers: list[str], key: str, visible_rows: int) -> str | None:
    """Draw the table. `rows` (indexed by account) has customer, group_name,
    unused, plan, profit and recovered. Returns the clicked link
    ("c:<account>" or "s:<account>") on the run that click triggered, else None."""
    group, groups = _codes(rows["group_name"])
    plan, plans = _codes(rows["plan"])
    ids = rows.index.astype(str).tolist()
    whole = lambda c: rows[c].astype(float).round(0).astype(int).tolist()  # noqa: E731
    data = {
        "sig": f"{len(ids)}:{ids[0]}:{ids[-1]}", "headers": headers, "row_h": ROW_HEIGHT, "visible": visible_rows,
        "id": ids, "customer": rows["customer"].astype(str).tolist(), "group": group, "groups": groups,
        "plan": plan, "plans": plans, "unused": whole("unused"), "profit": whole("profit"),
        "recovered": whole("recovered"),
    }
    height = HEAD_HEIGHT + min(visible_rows, len(ids)) * ROW_HEIGHT + 2
    result = _GRID(key=key, data=data, height=height, on_open_change=lambda: None)
    return result.get("open") if result is not None else None
