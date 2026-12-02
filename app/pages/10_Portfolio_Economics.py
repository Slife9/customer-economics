"""Portfolio economics. Layout, colours and wording follow the design mock-up
(Customer_Economics_Dashboard_Mockup.pdf, page 2); every figure is computed
from the loaded results."""
from __future__ import annotations
import re
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import customer_table as CT, theme as T  # noqa: E402
from app.lib.results_bundle import BundleTableUnavailable  # noqa: E402

T.heading("Portfolio economics",
          "Where the bank earns, where it spends, and who it earns from, down to a single customer.",
          legend="below")
result = T.require_result()
cv = result["customer_view"]
NEP = "trailing_12m_net_economic_profit"
measured = result["ledger"]["measured"]
# Effective interchange = card interchange revenue / transaction amount. A
# pre-computed results bundle never carries the raw transaction table (see
# ARCHITECTURE.md's "Results bundle" section) - it carries this one
# already-summed scalar instead, measured at export time from the same table.
led = result["ledger"]["card"]
interchange = led.loc[led["Masked Customer Number"].isin(cv["Masked Customer Number"]), "interchange_revenue"].sum()
try:
    total_tx_amount = float(result["portfolio"]["Table5_Transaction.csv"]["Transaction Amount"].sum())
except BundleTableUnavailable:
    total_tx_amount = measured.get("total_transaction_amount_usd")
effective_interchange = interchange / max(total_tx_amount, 1) if total_tx_amount is not None else None

# 1. Measured rates
st.html(f'<div class="pi-line">{T.pill("measured")}<span>Computed from the bank\'s redemption, expiry and '
        "transaction tables. If any could not be measured, the engine stops rather than assume a rate.</span></div>")
T.kpis([("Blended cost per reward point", f"${measured['cost_per_point_blended']:.4f}", None, "navy"),
        ("Breakage, matured vintages", f"{measured['breakage_rate_matured_vintages']:.1%}", None, "navy"),
        ("Effective interchange rate",
         f"{effective_interchange:.2%}" if effective_interchange is not None else "N/A", None, "navy")])


def count_bars(labels, values, colours, height=270):
    fig = go.Figure(go.Bar(x=labels, y=values, marker=dict(color=colours, cornerradius=2), width=0.64,
                           hovertemplate="%{x}: %{y:,}<extra></extra>"))
    for x, y in zip(labels, values):
        fig.add_annotation(x=x, y=y, text=f"<b>{y:,}</b>", showarrow=False, yanchor="bottom", yshift=4,
                           font=dict(size=12, color=T.INK))
    T.plotly_layout(fig, height)
    ticks = nice_ticks(max(values) if len(values) else 1, 5)
    fig.update_yaxes(range=[0, max(ticks[-1], max(values) * 1.12)], tickvals=ticks,
                     ticktext=[f"{t // 1000:,}K" if t >= 1000 else f"{t:,}" for t in ticks])
    return fig


def nice_ticks(top: float, most: int) -> list[int]:
    """0, step, 2*step ... up to the first tick at or above `top`, with at most
    `most` steps (the mock-up's axes: 0-80K by 20K, 0-50K by 10K, $0-$900 by $300)."""
    steps = [m * 10 ** e for e in range(0, 9) for m in (1, 2, 3, 5)]
    step = next(s for s in steps if top / s <= most)
    return list(range(0, int(-(-top // step) * step) + 1, step))


# 2. Product mix | products held per customer
left, right = st.columns(2, gap="small")
with left, T.card("mix"):
    st.html(T.card_head("Product mix", "measured", "Customers holding each product"))
    counts = [int(cv[c].sum()) for c in ("holds_card", "holds_deposit", "holds_loan")]
    T.chart(count_bars(["Card", "Deposit", "Loan"], counts, [T.NAVY, T.BLUE, T.ORANGE]))
with right, T.card("held"):
    st.html(T.card_head("Products held per customer", "measured",
                        "How many of card, deposit and loan each customer holds"))
    dist = cv["products_held"].value_counts().sort_index()
    labels = ["None" if i == 0 else f"{i} product{'s' if i != 1 else ''}" for i in dist.index]
    palette = [T.BLUE_LIGHT, T.BLUE, T.NAVY, T.NAVY_DARK]
    T.chart(count_bars(labels, [int(v) for v in dist.to_numpy()],
                       [palette[min(int(i), len(palette) - 1)] for i in dist.index]))

# 3. Product ownership vs. profitability
own = cv.groupby("products_held")[NEP].agg(["sum", "mean", "count"])
top = max(float(own["sum"].abs().max()), 1.0)
rows = ""
for i, r in own.iterrows():
    name = "No products" if i == 0 else f"{i} product{'s' if i != 1 else ''}"
    rows += (f'<div style="display:grid;grid-template-columns:136px 1fr 90px;align-items:center;'
             f'border-top:1px solid {T.LINE};padding:9px 0;min-height:37px">'
             f'<div><div style="font-size:14px;font-weight:700;color:{T.INK};line-height:17px">{name}</div>'
             f'<div style="font-size:12px;color:{T.MUTED};line-height:15px">{int(r["count"]):,} customers</div></div>'
             f'<div class="pi-track"><div class="bar" style="height:22px;border-radius:2px;min-width:3px;'
             f'width:{abs(r["sum"]) / top * 88:.1f}%;background:{T.BLUE if r["sum"] >= 0 else T.ORANGE}"></div>'
             f'<span style="font-size:13px;color:{T.INK};white-space:nowrap">{T.short(r["sum"])} total</span></div>'
             f'<div style="text-align:right"><div style="font-size:20px;font-weight:700;color:{T.NAVY};'
             f'line-height:24px">{T.whole(r["mean"])}</div><div style="font-size:11px;color:{T.MUTED};'
             f'line-height:13px">per customer</div></div></div>')
held = own[own.index > 0]["mean"]
words = {1: "one product", 2: "two", 3: "three", 4: "four", 5: "five"}
parts = [f"<b>{T.whole(v)}</b> for {words.get(int(i), f'{int(i)} products')}" for i, v in held.items()]
listing = (", ".join(parts[:-1]) + ", " + parts[-1]) if len(parts) > 1 else "".join(parts)
lead = ("Each added product lifts average value: " if held.is_monotonic_increasing and len(held) > 1
        else "Average value by products held: ")
with T.card("ownership"):
    st.html(T.card_head("Product ownership vs. profitability", "measured",
                        "Total and average net economic profit by number of products held")
            + f'<div style="margin-top:22px;border-bottom:1px solid {T.LINE}">{rows}</div>'
            + f'<div class="pi-callout" style="margin-top:20px">{lead}{listing}. Grouped by products actually held, '
              "not an assumed cross-sell value.</div>")

# 4. Value by segment | average NEP by credit score band
left, right = st.columns([716, 624], gap="small")
with left, T.card("segments"):
    seg = cv.groupby("Segment", observed=True)[NEP].agg(["sum", "mean", "count"]).sort_values("mean", ascending=False)
    top = max(float(seg["mean"].abs().max()), 1.0)
    head = (f'<div style="display:grid;grid-template-columns:144px 1fr 70px;font-size:11px;font-weight:700;'
            f'color:{T.MUTED};margin-top:20px;padding-bottom:6px"><span>Segment</span>'
            f'<span>Average NEP per customer</span><span style="text-align:right">Total NEP</span></div>')
    body = "".join(
        f'<div style="display:grid;grid-template-columns:144px 1fr 70px;align-items:center;margin-top:8px">'
        f'<div><div style="font-size:13px;color:{T.INK};line-height:15px">{s}</div>'
        f'<div style="font-size:11px;color:{T.MUTED};line-height:13px">{int(r["count"]):,} customers</div></div>'
        f'<div class="pi-track" style="gap:8px"><div style="height:18px;border-radius:2px;min-width:3px;'
        f'width:{abs(r["mean"]) / top * 84:.1f}%;background:{T.NAVY if r["mean"] >= 0 else T.ORANGE}"></div>'
        f'<b style="font-size:13px;color:{T.INK}">{T.whole(r["mean"])}</b></div>'
        f'<div style="text-align:right;font-size:13px;color:{T.MUTED}">{T.short(r["sum"])}</div></div>'
        for s, r in seg.iterrows())
    st.html(T.card_head("Value by segment", "measured", "Ranked by average NEP per customer") + head + body)
with right, T.card("scoreband"):
    st.html(T.card_head("Average NEP by credit score band", "measured", "Per customer, trailing 12 months"))
    band = cv.groupby("Credit Score Band", observed=True)[NEP].mean()
    order = sorted(band.index, key=T.band_sort_key)
    vals = [float(band[b]) for b in order]
    grad = T.BAND_GRADIENT if len(order) == len(T.BAND_GRADIENT) else [T.BLUE] * len(order)
    colours = [c if v >= 0 else T.ORANGE for c, v in zip(grad, vals)]
    labels = [T.band_label(b) for b in order]
    fig = go.Figure(go.Bar(x=labels, y=vals, marker=dict(color=colours, cornerradius=2), width=0.64,
                           hovertemplate="%{x}: $%{y:,.0f}<extra></extra>"))
    for x, y in zip(labels, vals):
        fig.add_annotation(x=x, y=max(y, 0), text=f"<b>{T.whole(y)}</b>", showarrow=False, yanchor="bottom",
                           yshift=4, font=dict(size=12, color=T.INK))
    T.plotly_layout(fig, 290, bargap=0.36)
    ticks = nice_ticks(max(max(vals), 1), 3)
    fig.update_yaxes(tickvals=ticks, ticktext=[f"${t:,}" for t in ticks],
                     range=[min(0, min(vals)) * 1.15, max(ticks[-1], max(vals) * 1.14)])
    T.chart(fig)

# 5. Why is this customer profitable or unprofitable?
FRIENDLY = {"reward_expense": "Rewards", "funding_cost": "Funding", "credit_cost": "Credit loss",
            "capital_cost": "Capital", "servicing cost this customer caused": "Servicing this customer caused"}


def plain_reason(lever, reason) -> tuple[str, str]:
    """The routing decision in plain words: (title, sentence). Reads the
    engine's own reason (engine/core/routing.py), so nothing is re-derived."""
    if T.is_na(lever):
        return "No lever needed", "This customer is not below cost, so no lever is recommended."
    reason = "" if T.is_na(reason) else str(reason)
    if lever == "STRUCTURAL":
        m = re.search(r"exceeds (\d+%).*largest: (.+?) at (\d+%)", reason)
        if m:
            return ("No single fixable cost",
                    f"No cost line is more than {m[1]} of this customer's cost (the largest, "
                    f"{FRIENDLY.get(m[2], m[2]).lower()}, is {m[3]}), so no lever fixes it.")
        return "No single fixable cost", reason
    title = f"Route to {lever} {T.LEVER_NAMES.get(lever, (lever,))[0]}"
    m = re.match(r"credit-cost dominant \((\d+%)\), priced in line with peers", reason)
    if m:
        return title, (f"Credit loss is {m[1]} of this customer's cost and pricing is in line with peers, so "
                       "the exposure itself is the issue.")
    m = re.match(r"credit-cost dominant \((\d+%)\) and charged APR is ([\d.]+) pts below the (.+?) peer median",
                 reason)
    if m:
        return title, (f"Credit loss is {m[1]} of this customer's cost and their rate is {m[2]} points below "
                       f"the {T.band_label(m[3])} peer median, so pricing is the gap, not just the exposure.")
    m = re.match(r"(.+?) dominant at (\d+%) of total cost", reason)
    if m:
        return title, f"{FRIENDLY.get(m[1], m[1])} is {m[2]} of this customer's cost."
    return title, reason


with T.card("drill"):
    st.html(f'<div class="pi-section" style="padding-bottom:16px">Why is this customer profitable or '
            f'unprofitable?</div>')
    ids = cv[["Masked Customer Number", NEP]].sort_values(NEP)["Masked Customer Number"].tolist()
    pick_col, tag_col = st.columns([280, 1030], vertical_alignment="bottom", gap="small")
    # Sorted from the biggest loss to the biggest profit; type to search.
    picked = pick_col.selectbox("Customer", ids, key="drill_customer")
    tag_col.html(f'<div style="padding-bottom:10px">{T.pill("measured")}</div>')
    r = cv.loc[cv["Masked Customer Number"] == picked].iloc[0]
    nep = float(r[NEP])
    other = float(r["deposit_net_12m"]) + float(r["loan_net_12m"])
    drivers = [("Card revenue", float(r["card_revenue"])), ("Deposit and loan value", other),
               ("Rewards", -float(r["reward_expense"])), ("Funding", -float(r["funding_cost"])),
               ("Credit loss", -float(r["credit_cost"])), ("Cost to serve", -float(r["cost_to_serve"])),
               ("Capital", -float(r["capital_cost"]))]
    costs = [(n, v) for n, v in drivers[2:] if v < 0]
    largest = min(costs, key=lambda d: d[1]) if costs else None
    top = max(max(abs(v) for _, v in drivers), 1.0)
    title, sentence = plain_reason(r["routed_lever"], r.get("routing_reason"))

    left, right = st.columns([534, 748], gap="medium")
    facts = [("Segment", r["Segment"]), ("Credit score band", T.band_label(r["Credit Score Band"])),
             ("Value band", r["cev_band"]), ("Products held", int(r["products_held"]))]
    left.html(
        f'<div style="background:{T.TINT};border-radius:6px;padding:16px 17px 18px">'
        f'<div style="font-size:13px;font-weight:700;color:{T.MUTED}">Net economic profit, 12 months</div>'
        f'<div style="font-size:36px;font-weight:700;line-height:44px;color:{T.BURNT if nep < 0 else T.NAVY}">'
        f'{T.whole(nep)}</div></div><div style="margin-top:14px">'
        + "".join(f'<div style="display:flex;justify-content:space-between;font-size:14px;padding:8px 0;'
                  f'border-top:1px solid {T.LINE}"><span style="color:{T.MUTED}">{k}</span>'
                  f'<b style="color:{T.INK}">{v}</b></div>' for k, v in facts)
        + f'</div><div style="background:#f5f8fd;border:1px solid {T.BLUE_LIGHT};border-radius:6px;'
          f'padding:14px 16px;margin-top:14px"><div style="display:flex;align-items:center;gap:12px">'
          f'{T.pill("recommendation")}<b style="font-size:15px;color:{T.NAVY}">{title}</b></div>'
          f'<div style="font-size:14px;color:{T.INK};margin-top:10px;line-height:21px">{sentence}</div></div>')
    bars = "".join(
        f'<div style="font-size:13px;color:{T.INK}">{n}</div><div><div style="height:16px;border-radius:2px;'
        f'min-width:{3 if v else 0}px;width:{abs(v) / top * 100:.1f}%;background:'
        f'{T.BLUE if v >= 0 else (T.BURNT if largest and n == largest[0] else T.ORANGE)}"></div></div>'
        f'<div style="font-size:13px;font-weight:700;color:{T.INK};text-align:right">{T.driver(v)}</div>'
        for n, v in drivers)
    deposit_part = (f"<b>{T.whole(other)}</b> from deposits and loans" if other > 0 else
                    "nothing from deposits or loans" if other == 0 else
                    f"lost <b>{T.whole(-other)}</b> on deposits and loans")
    text = f"This customer earned <b>{T.whole(drivers[0][1])}</b> on the card and {deposit_part}."
    if largest:
        text += f" {largest[0]} of <b>{T.whole(-largest[1])}</b> was the single largest cost."
    right.html(f'<div style="font-size:14px;font-weight:700;color:{T.NAVY}">What drives the result</div>'
               f'<div style="display:grid;grid-template-columns:170px 1fr 80px;column-gap:12px;row-gap:12px;'
               f'align-items:center;margin-top:12px">{bars}</div>'
               f'<div style="font-size:14px;color:{T.INK};margin-top:18px;line-height:21px">{text}</div>')

# 6. Customer economics table (the first rows; every row on the Customer table page)
st.html('<div class="pi-section">Customer economics table</div>')
shown = CT.filters(cv, "pe")
CT.showing(len(shown), len(cv))
CT.table(shown.head(10))
T.footer()
