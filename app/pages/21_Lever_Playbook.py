"""A reference page, independent of whatever portfolio is loaded: what each
lever is, why it's built the way it is, and the real-world banking and
regulatory context behind it. The Strategy Overview and lever pages show this quarter's
live numbers; this page explains the machinery underneath them.
"""
from __future__ import annotations
import streamlit as st

st.set_page_config(page_title="Strategy playbook", page_icon="📖", layout="wide")
st.title("📖 Strategy playbook")
st.caption("How each strategy thinks, why it's built that way, and how it maps "
          "to real US banking practice. This page doesn't depend on any "
          "uploaded data — it's the reference, not the report.")

st.divider()
st.header("Core concepts, before the six strategies")

with st.expander("What does 'net economic profit' actually mean?", expanded=True):
    st.markdown("""
Revenue the customer generates (interest, interchange, fees, and — if they
hold other products — deposit and loan value) **minus every real cost**:
what we pay out in rewards, the cost of funding the money we lend, expected
credit losses, the cost of servicing the account, and the capital we're
required to hold against it. Not revenue. Not "contribution margin" with
some costs left out. Everything, netted to one number, per customer, per
month.

Most banks can tell you a customer's revenue. Very few can tell you this
number, because the pieces usually live in different systems (risk, finance,
operations, capital) that were never joined at the customer level. That join
is most of what this system does.
""")

with st.expander("Why does suppression happen before anything else?"):
    st.markdown("""
Customers in **hardship, on an accommodation plan, or covered by SCRA**
(the Servicemembers Civil Relief Act) are removed from the population
**before** any strategy, any score, or any routing decision touches the data —
not flagged and reviewed afterward. This is enforced in the code itself: a
strategy physically cannot receive a customer list that hasn't been through
suppression first.

The reasoning: a customer in genuine financial difficulty often *does*
generate high servicing cost and *does* look unprofitable — but that's an
obligation the bank has taken on, not a leakage problem to be optimized
away. Treating vulnerability as a cost-cutting opportunity is exactly the
kind of finding this system is built to never produce.
""")

with st.expander("What happens to customers who are already in default?"):
    st.markdown("""
Customers **90 or more days past due** (in collections) or **charged off**
(180 or more days past due, or a charge-off recorded in the last 12 months)
are set aside before routing, the same way protected customers are. No
strategy applies to them: cutting a line, repricing it or changing the
servicing channel cannot recover money that is already in default. The
account belongs to the collections team.

Unlike protected customers, their losses are **not** removed. They stay in
the portfolio's net economic profit, because the money was really lost. They
are not a strategy and are not listed in the customer table; a footnote on
the Executive summary gives their count. They are left out of the
"annual loss to route", which counts only losses a strategy can act on. The two day-count thresholds are settings in
`engine/config/collections_policy.json` (defaults 90 and 180).
""")

with st.expander("What happens to customers whose card is closed?"):
    st.markdown("""
The strategies are card strategies: rewards, credit lines, pricing, servicing,
retention and channel quality all act on an open card. A customer with **no
card open at the latest cycle** is set aside before routing, the same way as
customers in collections, even when they still hold a deposit or a loan.

Their figures are **not** removed. The card's results from before it closed,
and every deposit and loan, stay in the portfolio's net economic profit. They
are left out of the loss-making customers and the "annual loss to route". The
Executive summary counts them under "Not in any strategy", split by whether
they still hold a deposit or loan.
""")

with st.expander("How is each strategy valued, and what does 'assumption-based' mean?"):
    st.markdown("""
Every strategy (except retention targeting) is valued as a **low / base / high** range, built
from named components. Each component carries two labels:

- **Value type** — what kind of money it is: a cost saving, revenue,
  expected loss avoided, capital or liquidity relief, or a one-off cost.
- **Basis** — where the number comes from:
  - **Measured** — calculated entirely from data that already exists (what
    customers already did). Line decreases are valued this way: expected
    loss avoided uses the same risk model the bank already trusts, just
    applied to a smaller line.
  - **Assumption** — depends on how customers would *respond* to something
    never tried on them (would they accept a fee? use a higher line? stay
    after a call?). These response rates are stated openly in one
    configuration file, never hidden in code, and the low/high range shows
    how much the answer moves with them. Any strategy with an assumption-based
    component is marked **pilot required**.

**Retention targeting is never priced.** Its value at risk is a fact; what
outreach would keep is shown only as a conditional estimate with a
break-even test, and it is never added to a portfolio total.

The only way to turn an assumption into a measured number is to run the
test: a **champion/challenger pilot**, where a small group gets the new
treatment and a control group doesn't, and you measure the real difference.
The full method per strategy is in `docs/LEVER_METHODOLOGY.md`.
""")

with st.expander("What do 'Fast', 'Slow', and 'Pilot required' mean?"):
    st.markdown("""
This is about how soon a strategy could realistically go into production — not
how good the finding is.

- **Fast** — no customer contact is needed, or if there is, no mandatory
  notice period stands in the way. You could start next week.
- **Slow** — the finding is real, but federal law requires a notice period
  and/or a fair-lending review before you can act (e.g., a 45-day notice
  before changing a fee or a rate). That's calendar time you can't shortcut,
  regardless of confidence in the analysis.
- **Pilot required** — a different kind of caution: we genuinely don't know
  what will happen, because it depends on a customer's reaction to a
  treatment that's never been tried. The only responsible path is a small
  controlled test before scaling anything.

**Why sequence by speed:** the fast strategies prove
real, verified savings within a quarter with almost no friction, which is
exactly the track record that makes it easier to get sign-off later for the
slower, higher-permission strategies. Starting with the slowest strategy first is
faster on paper and stalls in legal review in practice.
""")

st.divider()
st.header("The six strategies")

LEVERS = [
    {
        "code": "L4", "icon": "⚙️", "name": "Lower-cost servicing",
        "speed": "Fast", "gate": "None",
        "problem": "Some customers generate avoidable servicing cost - calls "
                  "that a self-service option could have handled, paper "
                  "statements when digital would do, collections contacts "
                  "that scale with headcount.",
        "population": "Customers routed here because servicing cost is their "
                      "single dominant cost, plus anyone with meaningfully "
                      "high avoidable-call volume or persistent paper "
                      "statement delivery, whether or not they're currently "
                      "a loss.",
        "sizing": "Priced, low / base / high, assumption-based (pilot required). "
                  "Annual avoidable calls (billing, rewards, rate) and paper "
                  "statements over the trailing 12 cycles, times the assumed share "
                  "customers actually move, times the NET saving: a deflected call "
                  "still costs digital sessions, a migrated statement still costs an "
                  "e-statement (unit costs from the cost pools). Year 1 pays a one-"
                  "off outreach cost. A staffing (capacity) step is shown for "
                  "information only and never counted - the demo bands are scaled for"
                  " a small book.",
        "gate_detail": "None - no customer permission needed, nothing about "
                       "their account terms changes.",
        "analog": "Every large bank runs 'digital deflection' programs for "
                 "exactly this reason - it's usually the single largest, "
                 "fastest-to-prove cost strategy in retail banking.",
    },
    {
        "code": "L2", "icon": "📈", "name": "Credit line management",
        "speed": "Fast (decreases) / Moderate (increases)",
        "gate": "Reg B adverse action notice on any decrease",
        "problem": "A credit line can be wrong in either direction: far more "
                  "than a customer will ever use (unnecessary risk exposure "
                  "we don't need to carry), or too tight for a customer who "
                  "would spend more given room.",
        "population": "This is the strategy with the most domain nuance built "
                      "in, because a single month's utilization snapshot "
                      "lies: a disciplined customer who spends heavily and "
                      "pays to zero every month looks identical to a "
                      "genuinely idle account if you only check the ending "
                      "balance. The system instead looks at AVERAGE and "
                      "PEAK utilization over 12 months, actual spend "
                      "relative to the limit (a full-pay customer can cycle "
                      "well over 100% of their limit in annual spend while "
                      "showing 0% ending balance), how many of the last 12 "
                      "months they behaved as a transactor vs. sat "
                      "inactive, and how long the account has been open "
                      "(a line isn't touched before 12 months of history "
                      "exists to judge it by). This produces five distinct "
                      "outcomes, not one: DECREASE (genuinely idle), ENGAGE "
                      "(dormant - a reactivation candidate, never a cut "
                      "candidate), DEEPEN RELATIONSHIP (an active, valuable "
                      "pay-in-full customer - explicitly NOT touched), "
                      "INCREASE (genuinely stretched, good standing), and "
                      "HOLD FOR RISK REVIEW (stretched, but a below-cost "
                      "customer whose dominant cost is credit loss - never "
                      "given more room; the limit is held and the account "
                      "reviewed).",
        "sizing": "Priced, low / base / high. Decreases: expected credit loss avoided"
                  " on the limit cut (lifetime PD annualised over the card's life) "
                  "plus the liquidity (LCR) and, under the SLR, leverage capital the "
                  "unused line no longer carries - measured, scaled by the share of "
                  "decreases implemented. Risk-based capital relief is $0 by design "
                  "(0% CCF on cancellable lines). Increases: interest on the share of"
                  " new headroom customers are assumed to use, less funding, credit "
                  "loss and SLR cost. Reactivation: an assumed success rate, less "
                  "campaign cost. Increase and reactivation are assumption-based "
                  "(pilot required).",
        "gate_detail": "A decrease legally requires sending the customer an "
                       "adverse action notice (Reg B) explaining why. "
                       "Increases require no notice.",
        "analog": "Standard line management is universal in card issuing; "
                 "the multi-signal 'don't just look at one month' "
                 "discipline here matches how a mature risk/marketing team "
                 "would actually build this internally.",
    },
    {
        "code": "L6", "icon": "🧭", "name": "Acquisition channel review",
        "speed": "Fast", "gate": "None",
        "problem": "Not every acquisition channel brings in equally valuable "
                  "customers - a channel can look cheap per account and "
                  "still be expensive per dollar of value delivered.",
        "population": "Ranks acquisition channels (branch, digital, "
                      "aggregator, partner, direct mail) by the average "
                      "customer value they've actually produced, net of "
                      "what it cost to acquire them - then flags accounts "
                      "acquired through the weakest-performing channels for "
                      "a spend-reallocation review.",
        "sizing": "Priced, low / base / high, assumption-based (pilot required), at "
                  "CHANNEL level. A budget-neutral shift of part of the worst "
                  "channel's annual acquisition spend (by NEP per acquisition dollar)"
                  " to the best channel - only FUTURE acquisitions change, never the "
                  "existing book. The best channel is assumed to cost more at the "
                  "margin and bring somewhat weaker customers; a multi-year build and"
                  " a break-even quality are shown. Backward-looking and "
                  "correlational, not a promise.",
        "gate_detail": "None - this is a media/sourcing budget decision, "
                       "not something any individual customer experiences.",
        "analog": "Marketing attribution and channel-quality analysis is "
                 "standard practice in acquisition marketing; tying it to "
                 "fully-costed customer value (not just volume or CAC "
                 "alone) is the upgrade most teams haven't made yet.",
    },
    {
        "code": "L1", "icon": "🎁", "name": "Rewards and promotions review",
        "speed": "Slow", "gate": "Reg Z: 45 days notice + right to reject",
        "problem": "Some customers take out more reward value every year "
                  "than the relationship earns back - and the strongest "
                  "fix is usually not cutting the rewards program, it's "
                  "charging a fee that matches the value already being "
                  "delivered.",
        "population": "Customers routed here because reward cost is their "
                      "dominant loss driver, plus a separate and arguably "
                      "more important group: profitable customers taking "
                      "meaningful reward value every year while paying no "
                      "annual fee at all - an opportunity, not a loss.",
        "sizing": "Priced, low / base / high, assumption-based (pilot required). "
                  "Profitable, fee-free customers whose reward cost covers a proposed"
                  " fee by a set multiple are offered it: an assumed share accept and"
                  " pay, some downgrade to a cheaper reward tier, some close and take"
                  " their card profit with them. Routed reward-driven loss-makers get"
                  " a programme-level reward cost reduction. A closure-risk view "
                  "shows the result if closers leave the bank entirely.",
        "gate_detail": "Reg Z requires 45 days' written notice before "
                       "introducing or increasing a fee, and gives the "
                       "customer the right to reject it (usually by closing "
                       "the account under the old terms).",
        "analog": "Card issuers already do this - premium travel cards are "
                 "explicitly funded by a mix of annual fee, interest, and "
                 "interchange BECAUSE rewards alone don't pay for "
                 "themselves; measuring rewards against interchange alone "
                 "makes a healthy premium program look broken.",
    },
    {
        "code": "L5", "icon": "🛟", "name": "Retention targeting",
        "speed": "Pilot required",
        "gate": "None to flag risk; a pilot before acting on it",
        "problem": "Retention budget is a scarce resource and should go to "
                  "the customers actually worth keeping - not by balance or "
                  "tenure, but by real economic value.",
        "population": "High-value customers (Valued/Premier band) showing "
                      "at least one OBSERVABLE warning sign: a recent "
                      "closure-request contact, a meaningful spend decline, "
                      "or a price position well above what similar-risk "
                      "peers are charged. Deliberately built from signals "
                      "the bank can actually see - never a hidden trait the "
                      "system has no legitimate way to know.",
        "sizing": "Unpriced - never in a portfolio total. VALUE AT RISK (what these "
                  "customers are worth today) is a fact; on top of it a CONDITIONAL "
                  "estimate shows what outreach would keep under assumed leave and "
                  "keep rates, net of contact and offer costs, and the break-even "
                  "keep rate the programme needs. Historical leave rates are shown "
                  "next to the assumption for comparison.",
        "gate_detail": "No regulatory gate - the caution here is purely "
                       "about honesty in what can be claimed, not "
                       "compliance.",
        "analog": "Every retention/loyalty team in banking runs some "
                 "version of a save desk; the discipline here is refusing "
                 "to claim a save rate until a real champion/challenger "
                 "test has actually measured one.",
    },
    {
        "code": "L3", "icon": "💲", "name": "Value-based pricing",
        "speed": "Slowest",
        "gate": "CARD Act (no year-1 increase, new-transactions-only, 45 "
               "days notice) + fair lending review + a pilot",
        "problem": "A customer's risk drifts after the account is opened, "
                  "but the interest rate they were given at origination "
                  "usually doesn't - so pricing gradually falls out of line "
                  "with the actual cost of serving that customer.",
        "population": "Any account priced meaningfully below its own "
                      "current-risk peer group - customers of similar score "
                      "and product tier who are being charged a "
                      "meaningfully higher rate today - not only the ones "
                      "already showing a loss.",
        "sizing": "Priced, low / base / high, assumption-based (pilot required). Only"
                  " REVOLVING balance earns the gap, and the CARD Act lets a new rate"
                  " apply to new transactions only, so year 1 counts just the share "
                  "of balance repriced within the year, net of leavers (who take "
                  "their card profit) and stayers who pay down; each account costs a "
                  "notice. Pay-in-full customers are flagged but not targeted; first-"
                  "year accounts are excluded. A steady-state figure shows the value "
                  "once all balances turn over.",
        "gate_detail": "The most regulated strategy here: CARD Act bars any "
                       "rate increase in a customer's first year, requires "
                       "45 days' notice, applies only to future charges "
                       "(never the existing balance), and needs a fair "
                       "lending review of who gets selected before rollout.",
        "analog": "Risk-based repricing is standard in principle across "
                 "lending; the reason it's slow in practice everywhere, not "
                 "just here, is this exact stack of CARD Act protections.",
    },
]

for lever in LEVERS:
    with st.expander(f"{lever['icon']}  **{lever['name']}**  "
                     f"·  {lever['speed']}", expanded=False):
        st.markdown(f"**The problem it solves:** {lever['problem']}")
        st.markdown(f"**Who ends up in scope:** {lever['population']}")
        st.markdown(f"**How it's sized:** {lever['sizing']}")
        st.markdown(f"**Compliance gate:** {lever['gate_detail']}")
        st.markdown(f"**Where this shows up in real banking:** {lever['analog']}")

st.divider()
st.caption("For this quarter's actual numbers against these definitions, see "
          "**Strategies** and each strategy's own page. This page is the "
          "reference; those pages are the report.")
