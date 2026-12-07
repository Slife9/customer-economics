"""Executive summary: the design mock-up's first page
(Unused_Credit_Line_Dashboard_Mockup.pdf), with the problem below it."""
import sys
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, guide as G, results as R  # noqa: E402
from engine.unused_lines import segments as SG  # noqa: E402

S.header("Executive summary", "Which cards hold unused credit that costs more than it earns, and what to do about it.",
         legend="below")
cfg = S.cfg()
f = S.frame()
pb = R.problem(f)
st_ = S.run("base")["strategies"]
ap = st_["approved_combined"]
stv = S.stress("base")
fa = S.fairness()
tb = st_["table"]

# 1. headline sentence (the report's summary)
T.headline(f"{pb['share']:.0%} of open cards ({pb['accounts']:,} of {pb['open']:,}) lose money while holding "
           f"<b>{R.short(pb['ucl'])}</b> of unused credit that costs about <b>{R.short(pb['cost'])}</b> a year. Four "
           f"strategies could deliver up to about <b>{R.short(st_['total_potential'])}</b> a year, "
           f"{R.short(ap['headline_value'])} of it already approved.")

# 2. four cards
T.kpis([
    ("The problem", f"{pb['accounts']:,} cards", f"Lose {R.short(-pb['card_profit'])} a year ({R.short(pb['per_card'])} "
     f"each) and use about {pb['used_at_statement']:.0%} of their limits at statement date", T.BURNT),
    ("Cost of unused credit", R.short(pb["cost"]), f"A year: {R.short(pb['carrying'])} to hold plus "
     f"{R.short(pb['drawdown'])} expected drawdown loss", T.ORANGE),
    ("Approved now", R.signed_short(ap["headline_value"]), "A year: Strategies 1 and 2 and the Invite, together", T.NAVY),
    ("Total potential", R.signed_short(st_["total_potential"]), f"A year: {R.signed_short(st_['proposed'])} proposed "
     f"plus {R.short(st_['awaiting_decision'])} awaiting a decision", T.BLUE),
])


# 3. the four strategies with status and value
def main_status(key: str) -> str:
    s = tb.loc[tb["strategy"] == key, "status"]
    return "awaiting_decision" if (s == "awaiting_decision").any() else s.iloc[0]


rows = "".join(
    f'<div class="pi-srow"><span class="pi-num">{r.number}</span><span class="nm">{escape(r.name)}</span>'
    f'{T.status_pill(main_status(r.key), r.status)}<span class="v{" neg" if r.value < 0 else ""}">'
    f'{R.signed_short(r.value)}</span></div>' for r in R.strategy_rows(st_).itertuples())
T.html(f'<div class="pi-box" style="padding-bottom:18px">'
       f'{T.band("The four strategies", "recommendation", "Base case, each on its own, a year")}'
       f'<div style="margin-top:16px">{rows}</div>'
       f'<div class="pi-note" style="margin-top:16px">'
       f'{escape(R.mix_sentence(st_))} Strategies 1 and 2 overlap, so the stand-alone values do not add up to the '
       f'approved {R.short(ap["headline_value"])}. Capital freed ({S.usd(ap["capital_released"])}, one time) is '
       "never added to the annual value.</div></div>")

# 4. status
T.html('<div class="pi-band" style="margin-bottom:-10px"><span class="t">Status</span></div>')
T.tiles([R.fairness_tile(fa), R.robustness_tile(stv), R.rules_tile()])

# 5. what is needed
hold = cfg["treatment"]["pilot"]["holdout_share"]
T.html(T.list_box("What is needed", [escape(p.format(holdout=hold)) for p in G.WHAT_IS_NEEDED], "peach"))

# ---------------------------------------------------- the problem
T.section("The problem")
T.headline(f"{pb['accounts']:,} cards ({pb['share']:.1%} of open cards) lose money while holding large unused limits: "
           f"<b>{R.short(pb['card_profit'])}</b> a year in card losses and <b>{R.short(pb['ucl'])}</b> of unused "
           "credit.")
T.kpis([
    ("Cards selected", f"{pb['accounts']:,}", f"{pb['share']:.1%} of {pb['open']:,} open cards", T.NAVY),
    ("Card profit", R.short(pb["card_profit"]), f"A year ({R.short(pb['per_card'])} per card)", T.BURNT,
     "neg" if pb["card_profit"] < 0 else ""),
    ("Unused credit", R.short(pb["ucl"]), f"{S.usd(pb['ucl_per_card'])} per card that could be drawn at any time",
     T.ORANGE),
    ("Share of the limit used", f"About {pb['used_at_statement']:.0%}",
     "At statement date, before the customer's payment", T.GREY),
])

used = pb["used_at_statement"]
usage = (f'{T.card_head("How much of their limits these cards use", "measured", "Statement date, 12-month average")}'
         f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:14px">'
         f'<span style="font-size:40px;font-weight:700;color:{T.NAVY}">{1 - used:.0%}</span>'
         f'<span style="font-size:14px;color:{T.MUTED}">of the limit unused</span></div>'
         f'<div style="display:flex;height:34px;margin-top:14px"><div style="width:{used * 100:.1f}%;'
         f'background:{T.NAVY}"></div><div style="flex:1;background:{T.BLUE_LIGHT}"></div></div>'
         + T.legend_row([(f"Used (statement balance) {used:.0%}", T.NAVY), (f"Unused {1 - used:.0%}", T.BLUE_LIGHT)])
         + '<p style="font-size:14px;line-height:22px;color:#1b2540;margin:16px 0 0">A credit card is a promise: the '
           "customer can borrow up to the limit at any time, without asking. The unused part is not free. The bank "
           "holds capital and liquid assets against it, and customers in financial trouble often draw it just before "
           f"defaulting. <b>About {pb['no_statement_balance']:.0%} of these cards carried no statement balance all "
           "year.</b></p>")
tests = "".join(f'<div><span class="pi-num solid">{i}</span>{escape(text)}</div>'
                for i, (_, text) in enumerate(G.selection_tests(cfg), 1))
chosen = f'{T.card_head("How the cards were selected", "measured", "A card must pass all six tests")}' \
         f'<div class="pi-steps">{tests}</div>'
T.html(f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:21px"><div class="pi-box">{usage}</div>'
       f'<div class="pi-box">{chosen}</div></div>')

# details
with st.expander("The figures in a table"):
    st.dataframe(pd.DataFrame([
        ("Cards selected", f"{pb['accounts']:,} of {pb['open']:,} open cards ({pb['share']:.1%})"),
        ("Card profit on these cards", f"{S.usd(pb['card_profit'])} a year ({S.usd(pb['per_card'])} per card)"),
        ("Unused credit", f"{R.short(pb['ucl'])} ({S.usd(pb['ucl_per_card'])} per card)"),
        ("Share of the limit used at statement date", f"about {pb['used_at_statement']:.0%} "
         f"({R.short(pb['statement_balance'])} of {R.short(pb['limits'])} in limits)"),
        ("Cards with no statement balance all year", f"about {pb['no_statement_balance']:.0%}"),
    ], columns=["Measure", "Value"]), width="stretch", hide_index=True)
    basis = cfg["balance_basis"]
    S.cap("Usage is the 12-month average at statement date (before the customer's payment). Unused credit is the "
          "12-month average of limit minus the balance outstanding during the month (the average of the statement and "
          "after-payment balances)." if basis["cost"] == "midpoint" else
          "Unused credit uses the balance after the customer's monthly payment.")
with st.expander("How many open cards pass each test"):
    st.dataframe(pd.DataFrame(R.funnel(f, cfg), columns=["Test (cumulative)", "Open cards still in"]).assign(
        **{"Open cards still in": lambda d: d["Open cards still in"].map(lambda v: f"{v:,}")}),
        width="stretch", hide_index=True)
with st.expander("Key terms"):
    st.dataframe(pd.DataFrame(G.KEY_TERMS, columns=["Term", "Meaning"]), width="stretch", hide_index=True)
    S.cap("All figures come from a synthetic stress book of 100,000 customers and assume the March 2026 Basel III "
          "endgame proposal is adopted; they are illustrative, not a forecast for any real bank.")
if S.analyst():
    with st.expander("Analyst: the approved value in detail, screen settings and sensitivity"):
        S.md(f"- Approved combined (Base): {S.signed(ap['headline_value'])} = change in card profit "
             f"{S.signed(ap['card_profit_change'])} + reduction in expected drawdown loss "
             f"{S.signed(ap['drawdown_reduction'])}; relationship-adjusted {S.signed(ap['relationship_adjusted_change'])}.\n"
             f"- Proposed {S.signed(st_['proposed'])}; awaiting decision {S.signed(st_['awaiting_decision'])}; "
             f"warning letters {st_['warning_letters']:,.0f}.")
        st.dataframe(R.strategy_rows(st_)[["number", "name", "status", "value", "components"]], width="stretch",
                     hide_index=True)
        sens = SG.drawdown_sensitivity(f)
        S.md(f"- Utilisation basis: `balance_basis.screen = {cfg['balance_basis']['screen']}`; cost basis "
             f"`balance_basis.cost = {cfg['balance_basis']['cost']}`; lever values "
             f"`balance_basis.lever_values = {cfg['balance_basis']['lever_values']}`.\n"
             f"- Counting expected drawdown loss in the screen would add **{sens['extra_accounts']:,}** cards "
             f"({S.usd(-sens['extra_loss_after_drawdown'])} more loss after expected losses); default off.")
        st.dataframe(pd.DataFrame([(SG.SCREEN_LABELS[k].format(**cfg["screen"]), int((~f[f"met:{k}"]).sum()))
                                   for k in SG.SCREEN_LABELS], columns=["Criterion", "Accounts failing it"]),
                     width="stretch", hide_index=True)
