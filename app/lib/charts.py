"""Reusable Plotly chart builders. One consistent, brand-neutral palette."""
from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from app.lib import theme as T

COLORS = {
    "revenue": "#2563eb", "cost": "#ef4444", "net_pos": "#16a34a",
    "net_neg": "#dc2626", "neutral": "#64748b", "amber": "#d97706",
}
LEVER_COLORS = {
    "L1": "#2563eb", "L2": "#7c3aed", "L3": "#0891b2", "L4": "#16a34a",
    "L5": "#d97706", "L6": "#db2777", "STRUCTURAL": "#64748b", "COLLECTIONS": "#94a3b8", "CARD_CLOSED": "#94a3b8",
}


# Every ledger column revenue_cost_waterfall reads. Pages that filter the
# ledger first take only these, not all ~40 columns: a full-width filtered
# copy of the 100k ledger is ~730 MB on its own.
WATERFALL_COLUMNS = ["Cycle Month", "interest_revenue", "interchange_revenue", "fee_revenue",
                     "reward_expense", "funding_cost", "credit_cost", "cost_to_serve",
                     "capital_cost"]


def revenue_cost_waterfall(ledger_card: pd.DataFrame, trailing_months: int = 12) -> go.Figure:
    """Trailing N months only, matching the customer view's own window - the
    executive KPI (trailing-12mo NEP) and this chart must reconcile to the
    same number, or the two halves of one page silently disagree."""
    window = sorted(ledger_card["Cycle Month"].unique())[-trailing_months:]
    led = ledger_card[ledger_card["Cycle Month"].isin(window)]
    interest = led["interest_revenue"].sum()
    interchange = led["interchange_revenue"].sum()
    fees = led["fee_revenue"].sum()
    rewards = -led["reward_expense"].sum()
    funding = -led["funding_cost"].sum()
    credit = -led["credit_cost"].sum()
    cts = -led["cost_to_serve"].sum()
    capital = -led["capital_cost"].sum()
    net = interest + interchange + fees + rewards + funding + credit + cts + capital

    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=["relative"] * 8 + ["total"],
        x=["Interest", "Interchange", "Fees", "Rewards", "Funding", "Credit Loss",
          "Cost to Serve", "Capital", "Net Economic Profit"],
        y=[interest, interchange, fees, rewards, funding, credit, cts, capital, net],
        decreasing={"marker": {"color": COLORS["cost"]}},
        increasing={"marker": {"color": COLORS["revenue"]}},
        totals={"marker": {"color": COLORS["net_pos"] if net >= 0 else COLORS["net_neg"]}},
        connector={"line": {"color": "#cbd5e1"}},
        text=[f"${v:,.0f}" for v in [interest, interchange, fees, rewards, funding,
                                     credit, cts, capital, net]],
        textposition="outside",
    ))
    fig.update_layout(
        title=f"Card Economics — Trailing {trailing_months} Months (matches the headline NEP)",
        showlegend=False, height=T.fs(460),
        yaxis_title=f"USD / trailing {trailing_months}mo", margin=dict(t=60, b=20))
    return fig


WATERFALL_STEPS = [("Interest", "interest_revenue", 1), ("Interchange", "interchange_revenue", 1),
                   ("Fees", "fee_revenue", 1), ("Rewards", "reward_expense", -1),
                   ("Funding", "funding_cost", -1), ("Credit loss", "credit_cost", -1),
                   ("Cost to serve", "cost_to_serve", -1), ("Capital", "capital_cost", -1)]


def card_economics_waterfall(ledger_card: pd.DataFrame, trailing_months: int = 12) -> go.Figure:
    """The Executive summary's card waterfall in the design mock-up's style:
    floating bars (revenue blue, costs orange, net economic profit navy),
    the value above each bar, $M axis. Same trailing window and sums as
    revenue_cost_waterfall, so it reconciles to the same totals."""

    window = sorted(ledger_card["Cycle Month"].unique())[-trailing_months:]
    led = ledger_card[ledger_card["Cycle Month"].isin(window)]
    steps = [(label, sign * float(led[col].sum())) for label, col, sign in WATERFALL_STEPS]
    net = sum(v for _, v in steps)
    x, base, height, colour, text, top = [], [], [], [], [], []
    level = 0.0
    for label, v in steps:
        lo, hi = sorted((level, level + v))
        x.append(label); base.append(lo / 1e6); height.append((hi - lo) / 1e6)
        colour.append(T.BLUE if v >= 0 else T.ORANGE); text.append(T.short(v)); top.append(hi / 1e6)
        level += v
    lo, hi = sorted((0.0, net))
    x.append("Net economic profit"); base.append(lo / 1e6); height.append((hi - lo) / 1e6)
    colour.append(T.NAVY if net >= 0 else T.BURNT); text.append(T.short(net)); top.append(hi / 1e6)

    fig = go.Figure(go.Bar(x=x, y=height, base=base, marker=dict(color=colour, cornerradius=2),
                           width=0.72, hovertemplate="%{x}: %{customdata}<extra></extra>", customdata=text))
    for xi, yi, t, last in zip(x, top, text, [False] * 8 + [True]):
        fig.add_annotation(x=xi, y=yi, text=f"<b>{t}</b>", showarrow=False, yanchor="bottom", yshift=4,
                           font=dict(size=T.fs(12), color=T.NAVY if last else T.INK))
    ticks = [f"<b><span style='color:{T.NAVY}'>Net economic profit</span></b>" if l == x[-1] else l for l in x]
    T.plotly_layout(fig, 345, top=22)
    # A fixed slant: the scaled labels do not fit level, and Plotly's own choice is vertical.
    fig.update_xaxes(tickvals=x, ticktext=ticks, showline=False, tickangle=-30)
    fig.update_yaxes(tickprefix="$", ticksuffix="M", rangemode="tozero", zeroline=True,
                     zerolinecolor=T.LINE, range=[min(0, min(base)) * 1.1, max(top) * 1.12])
    return fig


def routing_bar(routing_summary: pd.DataFrame) -> go.Figure:
    df = routing_summary.reset_index()
    colors = [LEVER_COLORS.get(r, COLORS["neutral"]) for r in df["routed_lever"]]
    fig = go.Figure(go.Bar(
        x=[T.strategy(r) for r in df["routed_lever"]], y=df["total_loss"], marker_color=colors,
        text=[f"${v:,.0f}<br>{n} customers" for v, n in zip(df["total_loss"], df["customers"])],
        textposition="outside"))
    fig.update_layout(title="Below-Cost Loss, Routed by Dominant Cause",
                      xaxis_title="Routed to", yaxis_title="Annualized loss (USD)",
                      height=T.fs(420), margin=dict(t=60, b=20))
    return fig


def cev_band_distribution(customer_view: pd.DataFrame) -> go.Figure:
    order = ["Detractor", "Underperforming", "Core", "Valued", "Premier"]
    counts = customer_view["cev_band"].value_counts().reindex(order).fillna(0)
    colors = ["#dc2626", "#f59e0b", "#64748b", "#2563eb", "#16a34a"]
    fig = go.Figure(go.Bar(x=order, y=counts.to_numpy(), marker_color=colors,
                          text=counts.to_numpy().astype(int), textposition="outside"))
    fig.update_layout(title="Customers by CEV Band", xaxis_title="Band",
                      yaxis_title="Customers", height=T.fs(380), margin=dict(t=60, b=20))
    return fig


def relationship_view_chart(customer_view: pd.DataFrame) -> go.Figure:
    cv = customer_view
    covers = int(cv["relationship_covers_card_loss"].sum())
    card_loss_total = int((cv["card_only_net_economic_profit"] < 0).sum())
    still_loss = card_loss_total - covers
    fig = go.Figure(go.Bar(
        y=["Card-only view", "Full relationship view"],
        x=[card_loss_total, still_loss],
        orientation="h", marker_color=COLORS["net_neg"],
        text=[card_loss_total, still_loss], textposition="outside", name="Still below cost"))
    fig.add_trace(go.Bar(
        y=["Full relationship view"], x=[covers], orientation="h",
        marker_color=COLORS["net_pos"], text=[covers], textposition="outside",
        name="Covered by deposits/loans"))
    fig.update_layout(barmode="stack", title="Card-Only Loss vs. Full Relationship View",
                      xaxis_title="Customers", height=T.fs(280), margin=dict(t=60, b=20),
                      legend=dict(orientation="h", y=-0.25))
    return fig


def gate_chart(gate_report: pd.DataFrame) -> go.Figure:
    df = gate_report[gate_report["lever"] != "DEFECTS"].copy()
    status_color = {"PASS": "#16a34a", "FAIL": "#dc2626", "INCONCLUSIVE": "#94a3b8"}
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Driver ratio (control/demo)", x=[T.wording(l) for l in df["lever"]],
                         y=df["driver_ratio"], marker_color="#94a3b8"))
    fig.add_trace(go.Bar(name="Value ratio (control/demo)", x=[T.wording(l) for l in df["lever"]],
                         y=df["value_ratio"],
                         marker_color=[status_color.get(s, "#94a3b8") for s in df["status"]]))
    fig.add_hline(y=1.0, line_dash="dot", line_color="#334155")
    fig.update_layout(barmode="group", title="Negative Control Gate — Value Must Fall At Least as Fast as Its Driver",
                      yaxis_title="Ratio to demo book (lower = more suppressed in the control)",
                      height=T.fs(420), margin=dict(t=60, b=20))
    return fig


def fairness_chart(fairness_df: pd.DataFrame, title: str) -> go.Figure:
    if not len(fairness_df):
        return go.Figure()
    df = fairness_df.sort_values("ratio_to_population")
    colors = ["#dc2626" if not p else "#16a34a" for p in df["passes"]]
    fig = go.Figure(go.Bar(x=df["group"], y=df["ratio_to_population"], marker_color=colors,
                          text=df["n"], textposition="outside"))
    fig.add_hline(y=0.80, line_dash="dash", line_color="#334155",
                 annotation_text="four-fifths threshold")
    fig.update_layout(title=title, yaxis_title="Selection rate ÷ population rate",
                      height=T.fs(440), margin=dict(t=60, b=120))
    fig.update_xaxes(tickangle=-60)
    return fig


CAC_STATUS_COLORS = {
    "Recovered": COLORS["net_pos"], "Not yet recovered": COLORS["amber"],
    "Unknown - predates observation window": COLORS["neutral"],
    "Unknown - no acquisition cost data": "#cbd5e1",
}
CAC_STATUS_ORDER = ["Recovered", "Not yet recovered",
                   "Unknown - predates observation window",
                   "Unknown - no acquisition cost data"]


def cac_payback_status_chart(customer_view: pd.DataFrame) -> go.Figure:
    counts = customer_view["cac_payback_status"].value_counts().reindex(
        CAC_STATUS_ORDER).fillna(0)
    colors = [CAC_STATUS_COLORS[s] for s in counts.index]
    fig = go.Figure(go.Bar(
        x=counts.index, y=counts.to_numpy(), marker_color=colors,
        text=counts.to_numpy().astype(int), textposition="outside"))
    fig.update_layout(title="Customers by CAC Payback Status",
                      yaxis_title="Customers", height=T.fs(420), margin=dict(t=60, b=100))
    fig.update_xaxes(tickangle=-20)
    return fig


def cac_payback_months_histogram(customer_view: pd.DataFrame) -> go.Figure:
    recovered = customer_view.loc[customer_view["cac_payback_status"] == "Recovered",
                                  "cac_payback_months"].dropna()
    fig = go.Figure(go.Histogram(x=recovered, marker_color=COLORS["revenue"],
                                 xbins=dict(size=1)))
    fig.update_layout(title="Months to Recover Acquisition Cost (recovered customers only)",
                      xaxis_title="Months since acquisition", yaxis_title="Customers",
                      height=T.fs(380), margin=dict(t=60, b=20))
    return fig


def cac_by_channel_table(customer_view: pd.DataFrame) -> pd.DataFrame:
    """Per-channel CAC and payback - the measured channel-quality signal
    that complements L6's net-value-after-CAC ranking (concept: L6 asks
    which channel produces more value net of cost; this asks what share of
    a channel's own cohort has actually earned that cost back)."""
    df = customer_view[customer_view["acquisition_cost_usd"].notna()].copy()
    if not len(df):
        return pd.DataFrame()
    measurable = df[df["cac_payback_status"].isin(["Recovered", "Not yet recovered"])]
    by_channel = df.groupby("acquisition_channel", observed=True).agg(
        customers=("Masked Customer Number", "nunique"),
        avg_acquisition_cost=("acquisition_cost_usd", "mean"),
    )
    if len(measurable):
        rec_share = (measurable.groupby("acquisition_channel", observed=True)
                    ["cac_payback_status"].apply(lambda s: (s == "Recovered").mean()))
        avg_months = (measurable[measurable["cac_payback_status"] == "Recovered"]
                     .groupby("acquisition_channel", observed=True)["cac_payback_months"].mean())
        measurable_n = measurable.groupby("acquisition_channel", observed=True).size()
        by_channel["measurable_customers"] = measurable_n
        by_channel["recovered_share_of_measurable"] = rec_share
        by_channel["avg_months_to_recover"] = avg_months
    return by_channel.reset_index().sort_values("avg_acquisition_cost")


def liquidity_by_segment_chart(customer_view: pd.DataFrame) -> go.Figure:
    df = customer_view[customer_view["annual_liquidity_cost"].notna()]
    by_seg = df.groupby("Segment", observed=True)["annual_liquidity_cost"].sum().sort_values(
        ascending=False)
    fig = go.Figure(go.Bar(
        x=by_seg.index, y=by_seg.to_numpy(), marker_color=COLORS["amber"],
        text=[f"${v:,.0f}" for v in by_seg.to_numpy()], textposition="outside"))
    fig.update_layout(title="Annual liquidity cost by segment (diagnostic, not in NEP)",
                      yaxis_title="USD / year", height=T.fs(400), margin=dict(t=60, b=20))
    return fig


def leverage_by_segment_chart(customer_view: pd.DataFrame) -> go.Figure:
    df = customer_view[customer_view["leverage_capital_cost"].notna()]
    by_seg = df.groupby("Segment", observed=True)["leverage_capital_cost"].sum().sort_values(
        ascending=False)
    regime = df["leverage_regime"].iloc[0] if len(df) else "TIER1"
    fig = go.Figure(go.Bar(
        x=by_seg.index, y=by_seg.to_numpy(), marker_color=COLORS["cost"],
        text=[f"${v:,.0f}" for v in by_seg.to_numpy()], textposition="outside"))
    fig.update_layout(
        title=f"Annual leverage capital cost by segment ({regime} regime, diagnostic, not in NEP)",
        yaxis_title="USD / year", height=T.fs(400), margin=dict(t=60, b=20))
    return fig


ML_ACTION_COLORS = {
    "MAINTAIN": COLORS["neutral"], "INCREASE": COLORS["net_pos"],
    "DECREASE_UNUSED_EXPOSURE": COLORS["amber"], "FREEZE_NO_INCREASE": COLORS["net_neg"],
    "MANUAL_REVIEW": "#7c3aed", "NOT_ELIGIBLE": "#94a3b8",
    "INSUFFICIENT_HISTORY": "#cbd5e1",
}
ML_ACTION_ORDER = ["MAINTAIN", "INCREASE", "DECREASE_UNUSED_EXPOSURE", "FREEZE_NO_INCREASE",
                  "MANUAL_REVIEW", "NOT_ELIGIBLE", "INSUFFICIENT_HISTORY"]


def ml_action_distribution_chart(customer_view: pd.DataFrame) -> go.Figure:
    """MAINTAIN is deliberately excluded from the plot - it is the default,
    usually the large majority of the book, and dwarfs every actionable or
    review bar enough to make them unreadable next to it. ML_ACTION_ORDER
    itself still includes MAINTAIN (the page's own Action filter still
    offers it) - only the chart drops it."""
    order = [a for a in ML_ACTION_ORDER if a != "MAINTAIN"]
    counts = customer_view["ml_action"].value_counts().reindex(order).fillna(0)
    colors = [ML_ACTION_COLORS[a] for a in counts.index]
    fig = go.Figure(go.Bar(
        x=counts.index, y=counts.to_numpy(), marker_color=colors,
        text=counts.to_numpy().astype(int), textposition="outside"))
    fig.update_layout(title="Customers by ML Credit-Limit Action (excluding MAINTAIN)",
                      yaxis_title="Customers", height=T.fs(420), margin=dict(t=60, b=100))
    fig.update_xaxes(tickangle=-20)
    return fig


CHANGE_BAND_ORDER = ["Small (<10%)", "Moderate (10-20%)", "Large (20%+)"]


def ml_change_magnitude_band(pct_change: float) -> str:
    p = abs(pct_change)
    if p < 0.10:
        return "Small (<10%)"
    if p < 0.20:
        return "Moderate (10-20%)"
    return "Large (20%+)"


def ml_change_magnitude_chart(customer_view: pd.DataFrame) -> go.Figure:
    """How big a change each INCREASE/DECREASE recommendation actually is,
    banded by the DELIVERED percentage change (ml_recommended_limit vs.
    current_limit) - never the policy's nominal, uncapped band, since the
    amount actually offered can be capped below it by the product-max,
    absolute-ceiling, or demand-floor rules in engine/ml/decisions.py."""
    actionable = customer_view[
        customer_view["ml_action"].isin(["INCREASE", "DECREASE_UNUSED_EXPOSURE"])].copy()
    if not len(actionable):
        return go.Figure()
    pct = ((actionable["ml_recommended_limit"] - actionable["current_limit"])
          / actionable["current_limit"].replace(0, pd.NA))
    actionable["_band"] = pct.map(ml_change_magnitude_band)

    fig = go.Figure()
    for action, label, color in [("INCREASE", "Increase", COLORS["net_pos"]),
                                 ("DECREASE_UNUSED_EXPOSURE", "Decrease", COLORS["amber"])]:
        grp = actionable[actionable["ml_action"] == action]
        counts = grp["_band"].value_counts().reindex(CHANGE_BAND_ORDER).fillna(0)
        fig.add_trace(go.Bar(
            name=label, x=CHANGE_BAND_ORDER, y=counts.to_numpy(), marker_color=color,
            text=counts.to_numpy().astype(int), textposition="outside"))
    fig.update_layout(title="Degree of recommended change, by action",
                      barmode="group", yaxis_title="Customers",
                      xaxis_title="Magnitude of recommended $ change vs. current limit",
                      height=T.fs(420), margin=dict(t=60, b=60),
                      legend=dict(orientation="h", y=-0.2))
    return fig


def leakage_bar(leakage_df: pd.DataFrame) -> go.Figure:
    df = leakage_df.copy()
    df["value"] = df["priced_value_usd"].fillna(0.0)
    df["kind"] = df["priced_value_usd"].apply(lambda v: "Priced" if pd.notna(v) else "Unpriced context")
    df.loc[df["kind"] == "Unpriced context", "value"] = df["unpriced_context_usd"].fillna(0.0)
    colors = [LEVER_COLORS.get(l, COLORS["neutral"]) for l in df["lever"]]
    patterns = ["" if k == "Priced" else "/" for k in df["kind"]]
    fig = go.Figure(go.Bar(x=[T.strategy(l) for l in df["lever"]], y=df["value"], marker_color=colors,
                          marker_pattern_shape=patterns,
                          text=[f"${v:,.0f}<br>{k}" for v, k in zip(df["value"], df["kind"])],
                          textposition="outside"))
    fig.update_layout(title="Value by Strategy (solid = priced, hatched = unpriced context only)",
                      yaxis_title="USD / year", height=T.fs(420), margin=dict(t=60, b=20))
    return fig

