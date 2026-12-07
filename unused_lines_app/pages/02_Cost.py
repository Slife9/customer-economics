"""Where the cost sits: the design mock-up's second page - how unused credit
costs money (the worked example) and which customer groups carry the cost."""
import sys
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, guide as G, results as R  # noqa: E402
from engine.unused_lines import exposure as X, segments as SG  # noqa: E402

S.header("Where the cost sits", "What unused credit costs the bank, and which customers carry that cost.")
cfg = S.cfg()
f = S.frame()
pb = R.problem(f)
cap, liq = cfg["capital"], cfg["liquidity"]
ex = cfg["presentation"]["worked_example"]
rw = cap[f"risk_weight_{ex['risk_weight_basis']}"]
leq = cfg["drawdown_risk"]["leq_by_segment"][ex["segment"]]
w = X.worked_example(ex["limit_usd"], ex["average_balance_usd"], rw, cfg, ex["chance_of_default"],
                     ex["loss_if_default"], leq)
w45 = X.worked_example(ex["limit_usd"], ex["average_balance_usd"], cap["risk_weight_transactor"], cfg)
usd, cents = S.usd, T.cents


def rate(v: float) -> str:
    """10% / 10.5% / 0.75%: as few decimals as the value needs."""
    return f"{v * 100:.2f}".rstrip("0").rstrip(".") + "%"


# ---------------------------------------------------- how unused credit costs money
T.section("How unused credit costs money")
T.headline("Unused credit costs the bank in three ways: capital held aside, liquid assets kept ready, and losses when "
           f"the line is drawn before default. For an illustrative card with {usd(w['ucl'])} unused that adds up to "
           f"<b>{cents(w['total_unused_line_cost'])}</b> a year, <b>{cents(w['drawdown_el'])}</b> of it drawdown risk.")
desc = ex["description"][0].lower() + ex["description"][1:]
T.html(f'<div style="font-size:13px;color:{T.MUTED}"><b style="color:{T.INK}">Worked example, illustrative account:'
       f'</b> {escape(desc)}. Limit {usd(ex["limit_usd"])}, average balance {usd(ex["average_balance_usd"])}, unused '
       f'line {usd(w["ucl"])}. Not a real customer.</div>')
flows = (
    T.flow("1. Capital", "money held aside", [
        ("box", usd(w["ucl"]), "unused line"), ("op", f"× {rate(cap['ccf_unused_card_lines'])}", ""),
        ("box", usd(w["exposure_unused"]), "exposure counted"), ("op", f"× {rate(rw)}", ""),
        ("box", usd(w["rwa_unused"]), "risk-weighted assets"), ("op", f"× {rate(cap['capital_ratio'])}", ""),
        ("box", cents(w["capital_required_unused"]), "capital held"), ("op", f"× {rate(cap['cost_of_equity'])}", ""),
        ("total", cents(w["capital_cost_unused"]), "cost a year")])
    + T.flow("2. Liquidity", "cash kept ready", [
        ("box", usd(w["ucl"]), "unused line"), ("op", f"× {rate(liq['lcr_outflow_unused_card_lines'])}", ""),
        ("box", usd(w["hqla"]), "liquid assets held"), ("op", f"× {rate(liq['negative_carry'])}", ""),
        ("total", cents(w["liquidity_cost"]), "cost a year")])
    + T.flow("3. Drawdown risk", "line used before default", [
        ("box", usd(w["ucl"]), "unused line"),
        ("op", f"× {rate(ex['chance_of_default'])} chance of default a year", ""),
        ("op", f"× {rate(ex['loss_if_default'])} loss if default", ""),
        ("op", f"× {rate(leq)} drawn before default", ""),
        ("total", cents(w["drawdown_el"]), "expected loss a year")]))
per_year = (f'<div class="pi-peryear"><div class="l">Per year</div><div class="v">{cents(w["total_unused_line_cost"])}'
            f'</div><div class="r"><span>Capital</span><span>{cents(w["capital_cost_unused"])}</span></div>'
            f'<div class="r"><span>Liquidity</span><span>{cents(w["liquidity_cost"])}</span></div>'
            f'<div class="r b"><span>Carrying cost</span><span>{cents(w["carrying_cost"])}</span></div>'
            f'<div class="r dd"><span>Drawdown risk</span><span>{cents(w["drawdown_el"])}</span></div></div>')
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,1015fr) minmax(0,324fr);gap:21px;align-items:start">'
       f'<div style="display:flex;flex-direction:column;gap:12px">{flows}</div>{per_year}</div>')
T.kpis([
    (f"Across all {pb['accounts']:,} cards", R.short(pb["cost"]), "A year in total", T.NAVY),
    ("Carrying cost", R.short(pb["carrying"]), f"Capital about {R.short(pb['capital'])}, liquidity about "
     f"{R.short(pb['liquidity'])}", T.BLUE),
    ("Expected drawdown loss", R.short(pb["drawdown"]),
     f"The {'larger' if pb['drawdown'] >= pb['carrying'] else 'smaller'} part of the cost", T.ORANGE),
    ("Per $1,000 of unused credit", f"${pb['carrying'] / max(pb['ucl'], 1) * 1000:,.2f} + "
     f"${pb['drawdown'] / max(pb['ucl'], 1) * 1000:,.2f}", "To hold, plus expected loss, a year", T.GREY),
])

# ---------------------------------------------------- customers and where the cost sits
order = cfg["segments"]["order"]
gt = R.group_table(f, cfg)
top = gt["total"].idxmax()
T.section("Customers and where the cost sits")
T.headline(f"The biggest group is not where the cost and risk sit: {escape(S.seg_label(top).lower())} are "
           f"<b>{gt.loc[top, 'share']:.0%} of the cards</b> but carry the largest cost, "
           f"<b>{R.short(gt.loc[top, 'total'])} a year</b> and "
           f"{gt.loc[top, 'drawdown'] / max(pb['drawdown'], 1):.0%} of all expected drawdown loss.")
T.html(f'<div class="pi-note" style="margin-bottom:-12px">The {pb["accounts"]:,} cards fall into six groups. A card '
       "goes into the first group whose rule it meets, in the order below.</div>")
T.html(T.table_html(
    [("#", "c"), ("Group", "l"), ("Cards", "r"), ("Share", "r"), ("Rule a card must meet", "l")],
    [[str(i), (S.seg_label(k), "lab"), f"{int(gt.loc[k, 'cards']):,}", f"{gt.loc[k, 'share']:.0%}",
      (G.group_rule(k, cfg), "cut")] for i, k in enumerate(order, 1)],
    first="plain", widths=["64px", "335px", "126px", "110px", "auto"]))

by = gt.sort_values("total", ascending=False)
top_total = float(by["total"].max()) or 1.0
bars = "".join(
    f'<div class="lab">{escape(S.seg_label(k))}</div><div class="bars">'
    f'<div style="width:{r.carrying / top_total * 100:.2f}%;background:{T.BLUE}"></div>'
    f'<div style="width:{r.drawdown / top_total * 100:.2f}%;background:{T.ORANGE}"></div></div>'
    f'<div class="val">{R.short(r.total)}</div>' for k, r in by.iterrows())
chart = (T.card_head("Total cost of unused lines by group", "diagnostic", "A year")
         + T.legend_row([("Cost to hold (capital and liquidity)", T.BLUE), ("Expected drawdown loss", T.ORANGE)])
         + f'<div class="pi-stack">{bars}</div>')
rel, tr, dor = gt.loc["relationship"], gt.loc["transactors"], gt.loc["dormant"]
means = T.list_box("What this means", [
    f"<b>{escape(S.seg_label('deteriorating'))}:</b> a small group and the biggest priority. Their chance of drawing "
    "the line before default is high.",
    f"<b>{escape(S.seg_label('dormant'))}:</b> {dor['ucl'] / max(pb['ucl'], 1):.0%} of the unused credit at modest "
    "risk, so much of their cost is simply holding the lines.",
    f"<b>{escape(S.seg_label('relationship'))}:</b> the biggest card loss ({R.short(rel['card_profit'])}), but not "
    "caused by unused credit. Their other products more than make up for it, so they get a light touch.",
    f"<b>{escape(S.seg_label('transactors'))}:</b> plenty of unused credit at little risk. Cutting it saves little and "
    "risks upsetting good customers."])
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,729fr) minmax(0,610fr);gap:21px">'
       f'<div class="pi-box">{chart}</div>{means}</div>')

# details
with st.expander("The values behind the calculation, and why we use them"):
    st.dataframe(pd.DataFrame(G.assumptions_table(cfg), columns=["Value", "Used for", "Type", "Why we use it"]),
                 width="stretch", hide_index=True)
    S.cap("Only the account inputs (limits, balances, payment history, default probability, loss rate) are measured. "
          "The capital ratio, cost of equity and carry should be confirmed by the bank's finance team. "
          f"If the example customer paid in full every month, the risk weight would be "
          f"{cap['risk_weight_transactor']:.0%} and the capital cost {cents(w45['capital_cost_unused'])}.")
with st.expander("Share of the unused line drawn before default, by customer group"):
    d = cfg["drawdown_risk"]["leq_by_segment"]
    rows = [(S.seg_label(k), f"{d[k]:.0%}") for k in ["deteriorating", "sock_drawer", "dormant", "transactors",
                                                     "relationship"]]
    rows.append((S.seg_label("unassigned"), f"{S.data()[1]['leq_unassigned_measured']:.0%} (portfolio average)"))
    st.dataframe(pd.DataFrame(rows, columns=["Group", "Share drawn before default"]), width="stretch", hide_index=True)
    S.cap("Workbook estimate: the most influential input. It will be replaced with each account's measured behaviour "
          "once real data is available.")
with st.expander("Working assumptions versus current law"):
    st.dataframe(pd.DataFrame(G.current_law(cfg), columns=["Topic", "Current US rules", "Working assumption"]),
                 width="stretch", hide_index=True)
    S.cap("If the proposal is not adopted, most of the capital and liquidity cost disappears. The drawdown risk, which "
          "is most of the cost and most of the value, applies under any rules.")
with st.expander("How it feeds into card profit"):
    S.md("The system starts from the card's profit after all costs, replaces the old capital charge with the new "
         "capital cost, and subtracts the liquidity cost. Expected drawdown loss is shown beside profit, not deducted, "
         "because realised drawdown losses already appear in the card's recorded credit losses; deducting the expected "
         "figure too would count them twice.")
with st.expander("How cards qualify in practice"):
    for k in order:
        S.md(f"- **{S.seg_label(k)}:** {R.qualify(f, k, cfg)}")
    S.cap("Investments are not in the data, so the relationship deposit rule uses deposits only.")
with st.expander("Full figures by group"):
    tab = pd.DataFrame({
        "Cards": gt["cards"].map(lambda v: f"{v:,.0f}"),
        "Unused credit": gt["ucl"].map(lambda v: f"${v / 1e6:,.1f}M"),
        "Cost to hold": gt["carrying"].map(lambda v: f"${v / 1e6:,.2f}M"),
        "Expected drawdown loss": gt["drawdown"].map(lambda v: f"${v / 1e6:,.2f}M"),
        "Total cost of unused lines": gt["total"].map(lambda v: f"${v / 1e6:,.2f}M"),
        "Card profit": gt["card_profit"].map(lambda v: R.short(v)),
    })
    tab.index = [S.seg_label(k) for k in order]
    tot = gt[["cards", "ucl", "carrying", "drawdown", "total", "card_profit"]].sum()
    tab.loc["Total"] = [f"{tot['cards']:,.0f}", f"${tot['ucl'] / 1e6:,.1f}M", f"${tot['carrying'] / 1e6:,.2f}M",
                        f"${tot['drawdown'] / 1e6:,.2f}M", f"${tot['total'] / 1e6:,.2f}M", R.short(tot["card_profit"])]
    st.dataframe(tab, width="stretch")
if S.analyst():
    with st.expander("Analyst: formulas, current-rules comparison"):
        S.md(f"- Capital cost = UCL × CCF {cap['ccf_unused_card_lines']:.0%} × RW × capital ratio "
             f"{cap['capital_ratio']:.1%} × cost of equity {cap['cost_of_equity']:.0%}\n"
             f"- Liquidity cost = UCL × LCR outflow {liq['lcr_outflow_unused_card_lines']:.0%} × negative carry "
             f"{liq['negative_carry']:.2%}\n- Drawdown loss = annual PD × LGD × LEQ × UCL (LEQ source "
             f"`{cfg['drawdown_risk']['leq_source']}`)")
        sc = f[f["screened"]]
        cur = X.current_rules(sc, cfg)
        st.dataframe(pd.DataFrame({
            "Working assumptions": [sc["rwa"].sum(), sc["rwa_unused"].sum(), sc["capital_cost"].sum(),
                                    sc["liquidity_cost"].sum(), float("nan")],
            "Current US rules": [cur["rwa_current_rules"].sum(), 0.0, cur["capital_cost_current_rules"].sum(),
                                 cur["liquidity_cost_current_rules"].sum(), cur["slr_capital_required"].sum()]},
            index=["RWA", "RWA from unused lines", "Capital cost a year", "Liquidity cost a year",
                   "SLR capital (10% CCF, 3%)"]).map(S.usd), width="stretch")
        S.md("**Value types:** " + " ".join(T.vt(k) for k in ["measured", "regulatory", "business", "workbook"])
             + " - the worked example's inputs: the chance of default and loss rate are measured, the conversion "
               "factor, risk weight and liquidity outflow regulatory, the capital ratio, cost of equity and carry "
               "business assumptions, the share drawn a workbook estimate.", unsafe_allow_html=True)
    with st.expander("Analyst: segment summary, rule mapping and the LEQ comparison"):
        summ = SG.summary(f, cfg)
        st.dataframe(summ.style.format("{:,.2f}"), width="stretch")
        sc = f[f["screened"]]
        base = sc["pd_used"] * sc["lgd"].fillna(cfg["workbook"]["portfolio"]["lgd"]) * sc["ucl"]
        cmp = pd.DataFrame({
            "Mean LEQ (account Behavioral CCF)": sc.groupby("rule_segment")["leq_measured"].mean(),
            "Workbook LEQ": sc.groupby("rule_segment")["leq_workbook"].mean(),
            "Drawdown loss - account LEQ": (base * sc["leq_measured"].fillna(sc["leq_workbook"])).groupby(sc["rule_segment"]).sum(),
            "Drawdown loss - workbook LEQ": (base * sc["leq_workbook"]).groupby(sc["rule_segment"]).sum(),
        }).reindex(order)
        cmp.index = [S.seg_label(k) for k in order]
        st.dataframe(cmp.style.format("{:,.3f}", subset=cmp.columns[:2]).format("${:,.0f}", subset=cmp.columns[2:]),
                     width="stretch")
        S.cap(f"LEQ source in use: `{cfg['drawdown_risk']['leq_source']}`. The account Behavioral CCF is a generator "
              "parameter on this synthetic data (0.42, or 0.798 after a risk-deterioration limit event): "
              "ISSUES_FOUND.md #16. The segmentation transactor rule (10 of 12) is separate from the regulatory "
              "transactor test (12 of 12) that sets the 45% risk weight.")
