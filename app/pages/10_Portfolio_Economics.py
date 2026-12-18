"""Portfolio economics. Layout, colours and wording follow the design mock-up
(Customer_Economics_Dashboard_Mockup.pdf, page 2); every figure is computed
from the loaded results."""
from __future__ import annotations
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import customer_table as CT, exclusions as EX, theme as T  # noqa: E402

T.heading("Portfolio economics",
          "Where the bank earns, where it spends, and who it earns from, down to a single customer.",
          legend="below")
result = T.require_result()
cv = result["customer_view"]
NEP = "trailing_12m_net_economic_profit"
ex = EX.summary(result)
covers_n = int(cv.loc[~ex["out"], "relationship_covers_card_loss"].sum())
card_nep = ex["portfolio_nep"] - ex["noncard_nep"]

# 1. The economics of the whole relationship: who still loses money once deposits and loans are counted,
# and where the portfolio's profit comes from. The reward rates that sat here are on the Rewards
# Profitability system's Strategies and assumptions page.
T.kpis([
    ("Below-cost customers", f"{ex['below_cost']:,}", f"Still lose money after deposits and loans: "
     f"{ex['below_cost'] / max(ex['in_scope'], 1):.1%} of the {ex['in_scope']:,} customers in strategy scope",
     "orange"),
    ("Annual loss to route", T.short(-ex["loss"], 2), "What the below-cost customers cost the bank a year; the "
     "loss the strategies are routed to recover", "red"),
    ("Covered by deposits and loans", f"{covers_n:,}", "Lose money on the card but are profitable across the "
     "relationship; never routed for exit", "navy"),
    ("Card profit, trailing 12 months", T.short(card_nep, 2), f"All {ex['total']:,} customers, card only", "navy"),
    ("Deposit and loan profit", T.short(ex["noncard_nep"], 2), f"Added to card profit, it makes the "
     f"{T.short(ex['portfolio_nep'], 2)} portfolio NEP", "navy"),
])
T.html(f'<div class="pi-note" style="margin-top:10px">Below-cost customers, the loss to route and the covered '
        f"customers count only the {ex['in_scope']:,} customers in strategy scope; card and deposit and loan profit "
        f"count all {ex['total']:,} customers.</div>")


def count_bars(labels, values, colours, height=270):
    fig = go.Figure(go.Bar(x=labels, y=values, marker=dict(color=colours, cornerradius=2), width=0.64,
                           hovertemplate="%{x}: %{y:,}<extra></extra>"))
    for x, y in zip(labels, values):
        fig.add_annotation(x=x, y=y, text=f"<b>{y:,}</b>", showarrow=False, yanchor="bottom", yshift=4,
                           font=dict(size=T.fs(12), color=T.INK))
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
    T.html(T.card_head("Product mix", "measured", "Customers holding each product"))
    counts = [int(cv[c].sum()) for c in ("holds_card", "holds_deposit", "holds_loan")]
    T.chart(count_bars(["Card", "Deposit", "Loan"], counts, [T.NAVY, T.BLUE, T.ORANGE]))
with right, T.card("held"):
    T.html(T.card_head("Products held per customer", "measured",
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
    T.html(T.card_head("Product ownership vs. profitability", "measured",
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
    T.html(T.card_head("Value by segment", "measured", "Ranked by average NEP per customer") + head + body)
with right, T.card("scoreband"):
    T.html(T.card_head("Average NEP by credit score band", "measured", "Per customer, trailing 12 months"))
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
                           yshift=4, font=dict(size=T.fs(12), color=T.INK))
    T.plotly_layout(fig, 290, bargap=0.36)
    ticks = nice_ticks(max(max(vals), 1), 3)
    fig.update_yaxes(tickvals=ticks, ticktext=[f"${t:,}" for t in ticks],
                     range=[min(0, min(vals)) * 1.15, max(ticks[-1], max(vals) * 1.14)])
    T.chart(fig)

# 5. Customer economics table: every customer in one scrolling grid, 20 rows in view. A customer ID
# opens why that customer is profitable or unprofitable (app/lib/customer_detail.py); a routed
# strategy opens what it would do for them (app/lib/strategy_detail.py).
VISIBLE_ROWS = 20
T.html('<div class="pi-section">Customer economics table</div>')
shown = CT.filters(cv, "pe")
CT.table(shown, result, "pe", VISIBLE_ROWS)
T.footer()
