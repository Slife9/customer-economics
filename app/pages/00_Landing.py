"""Executive summary - the landing page (the default page of the hidden
navigation built by app/Home.py, the entrypoint: streamlit run app/Home.py).
Layout, colours and wording follow the design mock-up
(Customer_Economics_Dashboard_Mockup.pdf, page 1); every figure is computed
from the loaded results."""

from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.lib import charts as C, exclusions as EX, theme as T  # noqa: E402

T.heading("Executive summary", "What each customer is worth after every cost, and which strategy fixes it.")
result = T.require_result()
cv = result["customer_view"]
# Two bases, each named on the page (app/lib/exclusions.py):
# - the whole portfolio, all customers including the protected ones: total
#   customers, portfolio NEP, the book in dollars, the card economics chart;
# - strategy scope, every customer less those not in any strategy (protected,
#   charged off, 90+ days past due, card closed): loss-making customers, loss to
#   route, value bands, card-only vs. full relationship, loss by strategy.
ex = EX.summary(result)
strategy_routes = ex["routes"]
scope = cv.loc[~ex["out"]]
# result["ledger"]["card"] is built before suppression, so it holds every
# customer's cards: the whole portfolio, as the waterfall needs.
led = result["ledger"]["card"][C.WATERFALL_COLUMNS]
everyone = EX.all_customers(result, ["Masked Customer Number", "card_closed", "current_limit",
                                     "latest_purchase_balance"])
open_cards = everyone.loc[~everyone["card_closed"].fillna(False).astype(bool)]

suppressed_n = ex["protected"]
below_cost = ex["below_cost"]
total_nep = ex["portfolio_nep"]
total_loss = ex["loss"]
covers_n = int(scope["relationship_covers_card_loss"].sum())
card_loss_n = int((scope["card_only_net_economic_profit"] < 0).sum())
structural_n = int(strategy_routes.loc["STRUCTURAL", "customers"]) if "STRUCTURAL" in strategy_routes.index else 0

# 1. KPI cards
T.kpis([
    ("Total customers", f"{ex['total']:,}", "In the portfolio, all products", "navy"),
    ("Not in any strategy", f"{ex['excluded']:,}", f"{ex['excluded'] / max(ex['total'], 1):.1%} of customers; "
     "groups in the table below", "navy"),
    ("Portfolio NEP, trailing 12 months", T.short(total_nep), f"All {ex['total']:,} customers: card, deposit "
     "and loan relationships combined", "navy"),
    ("Loss-making customers", f"{below_cost:,}", f"Below cost, {below_cost / max(ex['in_scope'], 1):.1%} of the "
     f"{ex['in_scope']:,} customers in strategy scope", "orange"),
    ("Annual loss to route", T.short(-total_loss, 2), "What the loss-making customers cost the bank a year, "
     "excluding every customer not in a strategy", "red"),
])

# 1b. Who is not in any strategy, each customer counted once
reasons = {"Hardship": "Protected: in hardship", "Accommodation plan": "Protected: on an accommodation plan",
           "SCRA": "Protected: Servicemembers Civil Relief Act"}
groups = ([(k, reasons[k], v) for k, v in ex["protected_by_reason"].items()]
          + [("Charged off", "The loss is final; only recoveries remain", ex["charged_off"]),
             ("90+ days past due", "With the collections team", ex["in_collections"]),
             ("Card closed, has deposit or loan", "No open card; the deposit or loan continues",
              ex["card_closed_other"]),
             ("Card closed, no other product", "No open card", ex["card_closed"] - ex["card_closed_other"])])
cells = "".join(f'<div class="h{" r" if i > 1 else ""}">{h}</div>'
                for i, h in enumerate(["Group", "Why no strategy applies", "Customers", "Share"]))
cells += "".join(f'<div>{g}</div><div class="m">{why}</div><div class="r">{n:,}</div>'
                 f'<div class="r m">{n / max(ex["total"], 1):.1%}</div>' for g, why, n in groups)
cells += (f'<div class="t">Total</div><div class="t"></div><div class="t r">{ex["excluded"]:,}</div>'
          f'<div class="t r">{ex["excluded"] / max(ex["total"], 1):.1%}</div>')
T.html('<div class="pi-box" style="display:block">'
        + T.card_head("Customers not in any strategy", "measured",
                      "Each customer counted once, in the first group that applies")
        + f'<div class="pi-xtable">{cells}</div></div>')

# 2. The book in dollars
T.html(f'<div class="pi-box">{T.pill("measured")}<span>The {len(open_cards):,} customers with an open card hold '
        f'credit lines of <b>{T.short(open_cards["current_limit"].sum())}</b> and carry '
        f'<b>{T.short(open_cards["latest_purchase_balance"].sum())}</b> in balances as of the latest cycle.'
        '</span></div>')

# 3. Card economics waterfall | customers by value band
left, right = st.columns([780, 558], gap="small")
with left, T.card("waterfall"):
    T.html(T.card_head("Card economics, trailing 12 months", "measured",
                        f"Where card revenue goes before it becomes profit, all {ex['total']:,} customers")
            + f'<div class="pi-legend-row" style="margin-top:16px"><span><i style="background:{T.BLUE}"></i>Revenue'
              f'</span><span><i style="background:{T.ORANGE}"></i>Cost</span><span><i style="background:{T.NAVY}">'
              f'</i>Net economic profit</span></div>')
    T.chart(C.card_economics_waterfall(led))
    T.html(f'<div class="pi-note">Card economics only. The {T.short(total_nep)} portfolio NEP above also counts '
            "each customer's deposit and loan value, so the two totals differ by design.</div>")
with right, T.card("bands"):
    counts = scope["cev_band"].astype(str).value_counts().reindex(T.VALUE_BANDS).fillna(0).astype(int)
    top = max(int(counts.max()), 1)
    rows = "".join(
        f'<div class="lab">{b}</div><div class="bar" style="width:{n / top * 100:.1f}%;'
        f'background:{T.VALUE_BAND_COLOURS[b]}"></div><div class="val"><b>{n:,}</b> '
        f'{n / max(len(scope), 1):.1%}</div>' for b, n in counts.items())
    T.html(T.card_head("Customers by value band", "measured", f"The {len(scope):,} customers in strategy scope")
            + f'<div class="pi-bars" style="grid-template-columns:122px minmax(0,1fr) auto;margin-top:22px;row-gap:12px">'
              f'{rows}</div><div class="pi-note" style="margin-top:22px">Customer Economic Value bands rank every '
              "customer from the largest drain on profit to the most valuable. Detractors are the loss-making "
              "customers.</div>")

# 4. Card-only loss vs. full relationship | below-cost loss by strategy
left, right = st.columns([767, 767], gap="small")
with left, T.card("relationship"):
    still = card_loss_n - covers_n
    still_w = still / max(card_loss_n, 1) * 100
    # Loss-making customers whose card makes money: the loss is in a deposit or loan.
    other_loss_n = below_cost - still

    def seg(width, colour, text):
        return (f'<div style="width:{width:.2f}%;background:{colour};color:#fff;font-size:13px;font-weight:700;'
                f'display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden">'
                f'{text}</div>' if width > 0 else "")

    def row(label, count, segments):
        return (f'<div style="display:flex;justify-content:space-between;font-size:13px;color:{T.INK};'
                f'margin-top:18px"><span>{label}</span><b>{count:,} customers</b></div>'
                f'<div style="display:flex;height:29px;margin-top:7px;border-radius:2px;overflow:hidden">'
                f'{segments}</div>')

    T.html(T.card_head("Card-only loss vs. full relationship", "measured",
                        "Customers in strategy scope who lose money on the card, before and after deposits "
                        "and loans")
            + row("Card-only view", card_loss_n, seg(100, T.BURNT, f"{card_loss_n:,} below cost"))
            + row("Full relationship view", card_loss_n,
                  seg(still_w, T.BURNT, f"{still:,} still below cost")
                  + seg(100 - still_w, T.NAVY, f"{covers_n:,} covered by deposits and loans"))
            + f'<div class="pi-callout" style="margin-top:20px;font-size:15px;line-height:24px"><b>{covers_n:,} '
              "customers</b> lose money on the card alone but are profitable once deposits and loans are "
              "counted. None of them should be recommended for exit.</div>"
            + (f'<div class="pi-note" style="margin-top:12px">The {still:,} still below cost, plus {other_loss_n:,} '
               "whose card makes money but whose deposits or loans lose it, are the "
               f"{below_cost:,} loss-making customers.</div>" if other_loss_n else ""))
with right, T.card("levers"):
    rs = strategy_routes
    top = max(float(rs["total_loss"].max()), 1.0) if len(rs) else 1.0

    rows = "".join(
        f'<div class="lab">{T.strategy(code)}</div>'
        f'<div class="bar" style="width:{r.total_loss / top * 100:.1f}%;min-width:3px;'
        f'background:{T.GREY if code == "STRUCTURAL" else T.NAVY}"></div>'
        f'<div class="val"><b>{T.short(r.total_loss)}</b> {int(r.customers):,} customers</div>'
        for code, r in rs.iterrows())
    note = ""
    if structural_n:
        note = (f'<div class="pi-note" style="margin-top:20px">Each below-cost customer is routed to the strategy '
                f"that fixes their largest cost. {structural_n:,} customers ({structural_n / max(below_cost, 1):.1%} "
                "of loss-makers) have no single fixable cost, so no plan should promise to recover the whole loss "
                "pool.</div>")
    T.html(T.card_head("Below-cost loss by strategy", "recommendation",
                        "Annual loss, routed by each customer's dominant cost")
            + f'<div class="pi-bars" style="grid-template-columns:200px minmax(0,1fr) auto;margin-top:22px;row-gap:12px">'
              f'{rows}</div>{note}')

# 5. Where to look next
findings = []
actionable = strategy_routes[strategy_routes.index != "STRUCTURAL"]
if len(actionable):
    code = actionable["total_loss"].idxmax()
    name = T.strategy(code)
    findings.append(("recommendation",
                     f"{name} carries the largest loss pool: <b>{T.short(actionable.loc[code, 'total_loss'], 2)} a "
                     f"year</b> across {int(actionable.loc[code, 'customers']):,} customers. Open the {name} page "
                     "for the business case and customer list."))
if structural_n:
    findings.append(("diagnostic", f"<b>{structural_n:,} customers</b> sit on a structural floor that no strategy "
                                   "removes. Report it rather than promise full recovery."))
if covers_n:
    findings.append(("measured", f"<b>{covers_n:,} customers</b> look unprofitable on the card alone but are "
                                 "profitable across the relationship. Never route them for exit."))
if suppressed_n:
    findings.append(("measured", f"<b>{suppressed_n:,} customers</b> were set aside before any strategy ran "
                                 "(hardship, accommodation, SCRA). Protected, not ignored."))
rows = "".join(
    f'<div style="display:grid;grid-template-columns:146px 1fr;align-items:center;padding:15px 0;'
    f'border-bottom:1px solid {T.LINE}"><div>{T.pill(kind)}</div><div style="font-size:15px;color:{T.INK}">'
    f'{text}</div></div>' for kind, text in findings)
T.html(f'<div class="pi-section" style="border-bottom:1px solid {T.LINE};padding-bottom:14px">Where to look '
        f'next</div><div style="border-top:1px solid {T.LINE};margin-top:6px">{rows}</div>')

# Footnote: what "not in any strategy" means for the figures above.
if ex["excluded"]:
    T.html(f'<div class="pi-note" style="margin-top:22px">Two bases are used on this page. The whole portfolio, all '
            f"{ex['total']:,} customers: total customers, portfolio NEP, the credit lines and card economics. "
            f"Strategy scope, the {ex['in_scope']:,} customers left once the {ex['excluded']:,} not in any strategy "
            "are set aside: loss-making customers, the loss to route, value bands, card-only vs. full relationship "
            "and loss by strategy. The customers not in any strategy stay in the portfolio NEP "
            f"({T.short(ex['out_nep'] + ex['protected_nep'], 2)} a year), because that money was really made or "
            f"lost; {T.short(ex['card_closed_other_nep'], 2)} of it is the deposit and loan value of the "
            f"{ex['card_closed_other']:,} card-closed customers who still bank with you. Charged-off and 90+ days "
            "past due customers belong to the collections team and are not listed in the customer table.</div>")
T.footer()
