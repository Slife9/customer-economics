"""The customer economics table as a small st.components.v2 component: every
matching customer in one scrolling table, drawn in the design mock-up's
style (value-band pills, burnt-orange losses), with the customer ID and the
routed strategy as links. Only the rows in view are put in the page, so the
whole 97k-customer book scrolls smoothly; a pandas Styler on st.dataframe
would take ~4 s per rerun to colour it.

Clicking a link sends one trigger value back to Python, "c:<id>" (customer)
or "s:<id>" (strategy), which app/lib/customer_table.py turns into the
matching pop-up."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.lib import theme as T

K = "Masked Customer Number"
NEP = "trailing_12m_net_economic_profit"
HEADERS = ["Customer ID", "Segment", "Credit score band", "Value band", "Routed strategy", "Net profit, 12 months"]
# Column widths: Customer ID, Segment, Credit score band, Value band, Routed strategy, Net profit.
WIDTHS = "15.7fr 15fr 15fr 13.7fr 21.6fr 19fr"
# The mock-up's row heights; the CSS scales them with the rest, Python and JS use the scaled values.
ROW_PX, HEAD_PX = 34, 36
ROW_HEIGHT, HEAD_HEIGHT = T.fs(ROW_PX), T.fs(HEAD_PX)

CSS = T.scale_px(f"""
.pg {{ font-family: {T.FONT}; color: {T.INK}; background: #fff; border: 1px solid {T.LINE}; border-radius: 6px;
  overflow: hidden; }}
.pg-head, .pg-row {{ display: grid; grid-template-columns: {WIDTHS}; align-items: center; padding: 0 14px;
  column-gap: 10px; box-sizing: border-box; }}
.pg-head {{ height: {HEAD_PX}px; background: {T.TINT}; border-bottom: 1px solid {T.LINE}; color: {T.NAVY};
  font-size: 12px; font-weight: 700; }}
.pg-scroll {{ overflow-y: auto; position: relative; }}
.pg-body {{ position: relative; }}
.pg-row {{ position: absolute; left: 0; right: 0; height: {ROW_PX}px; border-bottom: 1px solid {T.LINE};
  font-size: 14px; }}
.pg-row:hover {{ background: #f7f9fc; }}
.pg .r {{ text-align: right; }}
.pg .cut {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.pg a {{ color: {T.LINK}; font-weight: 700; text-decoration: underline; text-decoration-color: {T.BLUE_LIGHT};
  text-underline-offset: 3px; cursor: pointer; }}
.pg a.s {{ font-weight: 400; }}
.pg a:hover {{ color: {T.ORANGE}; text-decoration-color: {T.ORANGE}; }}
.pg .pill {{ display: inline-block; font-size: 12px; font-weight: 700; padding: 3px 8px; border-radius: 4px;
  line-height: 15px; }}
.pg .neg {{ color: {T.BURNT}; font-weight: 700; }}
.pg .pos {{ color: {T.NAVY}; font-weight: 700; }}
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
  head.innerHTML = d.headers.map((h, i) => `<div class="${i === 5 ? 'r' : ''}">${h}</div>`).join('');
  const rowH = d.row_h, n = d.id.length;
  scroll.style.height = (Math.min(d.visible, n) * rowH) + 'px';
  body.style.height = (n * rowH) + 'px';
  if (root.dataset.sig !== d.sig) { scroll.scrollTop = 0; root.dataset.sig = d.sig; }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const money = (v) => (v < 0 ? '\\u2212' : '') + '$' + Math.abs(v).toLocaleString('en-US', {maximumFractionDigits: 0});
  function draw() {
    const first = Math.max(0, Math.floor(scroll.scrollTop / rowH) - 10);
    const last = Math.min(n, Math.ceil((scroll.scrollTop + scroll.clientHeight) / rowH) + 10);
    let html = '';
    for (let i = first; i < last; i++) {
      const id = esc(d.id[i]);
      const band = d.bands[d.band[i]];
      const pill = d.pill[band] || ['#eef2f8', '#1b2540'];
      const strat = d.strategies[d.strat[i]];
      const p = d.profit[i];
      html += `<div class="pg-row" style="top:${i * rowH}px">`
        + `<div class="cut"><a href="#" data-a="c" data-id="${id}" title="Why is this customer profitable or unprofitable?">${id}</a></div>`
        + `<div class="cut">${esc(d.segments[d.seg[i]])}</div>`
        + `<div class="cut">${esc(d.scores[d.score[i]])}</div>`
        + `<div><span class="pill" style="background:${pill[0]};color:${pill[1]}">${esc(band)}</span></div>`
        + `<div class="cut">${!strat ? '' : d.link5 ? `<a class="s" href="#" data-a="s" data-id="${id}" title="Why this strategy, how to carry it out and what it could be worth">${esc(strat)}</a>` : `<span title="${esc(d.tips[d.strat[i]] || strat)}">${esc(strat)}</span>`}</div>`
        + `<div class="r"><span class="${p < 0 ? 'neg' : 'pos'}">${money(p)}</span></div>`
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

_GRID = st.components.v2.component("pi_customer_grid", css=CSS, js=JS)


def _codes(values: pd.Series) -> tuple[list[int], list[str]]:
    codes, names = pd.factorize(values, sort=False)
    return codes.tolist(), [str(x) for x in names]


def render(rows: pd.DataFrame, key: str, visible_rows: int,
           reason: tuple[str, pd.Series, dict[str, str]] | None = None) -> str | None:
    """Draw the table; returns the clicked link ("c:<id>" or "s:<id>") on the
    run that click triggered, else None. `reason` = (header, text per row,
    tooltip per text) puts plain text in place of the routed strategy links
    (customers not in any strategy, app/lib/excluded_table.py)."""
    seg, segments = _codes(rows["Segment"].astype(str))
    score, scores = _codes(rows["Credit Score Band"].astype(str).map(T.band_label))
    band, bands = _codes(rows["cev_band"].astype(str))
    if reason:
        strat, strategies = _codes(reason[1].astype(str))
    else:
        # astype(object): on a categorical, map() keeps the categories and "" (not routed) is not one.
        strat, strategies = _codes(rows["routed_lever"].astype(object).map(T.strategy))
    ids = rows[K].astype(str).tolist()
    data = {
        "sig": f"{len(ids)}:{ids[0]}:{ids[-1]}",
        "headers": HEADERS if not reason else HEADERS[:4] + [reason[0]] + HEADERS[5:], "row_h": ROW_HEIGHT,
        "visible": visible_rows, "id": ids, "seg": seg, "segments": segments, "score": score, "scores": scores,
        "band": band, "bands": bands, "strat": strat, "strategies": strategies, "link5": not reason,
        "tips": [reason[2].get(s, s) for s in strategies] if reason else [],
        "profit": rows[NEP].astype(float).round(0).astype(int).tolist(),
        "pill": {b: list(T.VALUE_BAND_PILL.get(b, (T.TINT, T.INK))) for b in bands},
    }
    height = HEAD_HEIGHT + min(visible_rows, len(ids)) * ROW_HEIGHT + 2
    result = _GRID(key=key, data=data, height=height, on_open_change=lambda: None)
    return result.get("open") if result is not None else None
