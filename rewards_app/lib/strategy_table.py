"""The table of the nine reward strategies on Strategies and assumptions: each
strategy in plain sentences for the executive committee.

The wording is the copy agreed for this table. Every figure comes from the
loaded portfolio and the assumptions in use: each strategy's Base value per
group (model.lever_values, never recomputed), the Base plan's strategy
settings, the other plans' fee settings and the timing assumptions. The offer
designs in the text (1.5% everyday rate, 3% categories, $1,500 a quarter, the
$95 fee, the 700+ credit score, the bonus rules) are illustrative examples,
not model inputs.

Pure functions of (values, levers, timing), so the audit can check them
without Streamlit.
"""
from __future__ import annotations
from html import escape

import pandas as pd

from rewards_app.lib.group_story import dollars, money, number_word, one_in, rate

LEVERS = ["earn_rate_reduction_pp", "excluded_spend_share", "bonus_category_cap_cut", "redemption_steering_cut",
          "annual_fee_increase_usd", "merchant_funded_share", "product_change_share", "revolving_balance_uplift",
          "signup_bonus_cost_cut"]
NAMES = dict(zip(LEVERS, ["Lower the reward rate", "Stop points on cash-like payments", "Cap the bonus categories",
                          "Make redeeming points cheaper", "Annual fee", "Offers paid for by shops",
                          "Move to a simpler card", "Balance transfer and instalment offers",
                          "Tighter sign-up bonus rules"]))
# How each strategy is named in the "biggest items" and "slow to build" sentences of the total row.
PHRASES = dict(zip(LEVERS, ["the lower reward rate", "cash-like exclusions", "the category cap", "cheaper redemptions",
                            "the fee", "offers paid for by shops", "simpler cards", "the balance offers",
                            "the bonus rules"]))
GROUPS = ["optimizers", "quasi_cash", "relationship", "bonus_chasers", "low_spend"]  # order when no value is shown
FULL = {"optimizers": "Optimizers", "quasi_cash": "Quasi-cash users", "relationship": "Relationship customers",
        "bonus_chasers": "Bonus chasers", "low_spend": "Low-spend loyalists"}
SHORT = {"optimizers": "Optimizers", "quasi_cash": "Quasi-cash", "relationship": "Relationship",
         "bonus_chasers": "Bonus chasers", "low_spend": "Low-spend"}
SHARES = {0.5: "half", 0.25: "a quarter", 1 / 3: "a third"}
SMALL = 5_000  # a strategy worth under this in every group gets one "under $5K" sentence
BIGGEST = 5    # strategies named in the total row
SLOW = 0.5     # a year-1 share under this makes a strategy "slow to build" in the total row

PROBLEM = dict(zip(LEVERS, [
    "On some cards the bank pays more in rewards per dollar spent than it earns from the shop fee.",
    "Customers earn points on rent, tax, wallet top-ups, money transfers and gift cards, which earn the bank almost "
    "no shop fee.",
    "The card pays 3% on grocery, gas and dining but earns about 2% from the shop, so heavy spenders lose the bank "
    "money on every purchase.",
    "Some ways of using points (merchandise, small redemptions) cost the bank more per point.",
    "The card has no fee income to help pay for rewards.",
    "The bank pays the full cost of rewards itself.",
    "Some customers barely use the rewards, yet the bank still pays reward and bonus costs on their card.",
    "Customers who pay in full pay no interest, so the card earns only the shop fee.",
    "The welcome bonus goes to people who leave or stop using the card soon after.",
]))
CHANGE = dict(zip(LEVERS, [
    'Future purchases earn slightly less: "From [date], purchases earn {new}% instead of 1.5%. Rewards already '
    'earned are not affected."',
    "No points on wallet top-ups, money transfers, cash-like purchases, tax or gambling. A reduced 0.5% on rent and "
    "utilities paid through a processor.",
    '"3% on grocery, gas and dining on up to $1,500 a quarter, then 1%." Most customers never reach the cap.',
    "Cash and statement credit stay at full value. Merchandise is repriced to 0.7–0.8 cents a point. A $25 minimum "
    "for cash, and automatic statement credit by default.",
    '"$95 a year, with a $50 dining credit and an anniversary points bonus. Waived in year 1 if you spend $25,000 '
    'or more."',
    'Offers switched on automatically in the app, such as "10% back, up to $15, at [shop]", at 20+ shops a month. '
    "Nothing is taken away from the customer.",
    'A no-fee "Everyday" card: 1% on everything, an interest rate 2 points lower, the same account number, limit '
    "and history, and points turned into cash at full value.",
    'A balance transfer at 3.99% for 12 months with a 3% fee (credit scores of 700+), or "Plan It" instalments on '
    "purchases of $250+.",
    "$200 after spending $4,000 in 6 months. One bonus per card family every 4 years. No bonus for anyone who opened "
    "5+ cards in 2 years. The bonus is taken back if the card closes within 12 months.",
]))
RULES = dict(zip(LEVERS, [
    "Never reduce points already earned (UDAAP). The 45 days' notice is our own policy.",
    "The excluded payment types must be listed clearly in the card terms.",
    "The cap must be disclosed clearly.",
    "Show redemption values openly, and don't make redeeming deliberately hard (UDAAP).",
    "45 days' notice and the right to say no (Reg Z). First-year fee limit for new cards (25% of the limit).",
    "Agreements with the shops and clear offer terms. The lowest-risk strategy for customers.",
    "Notice of the new card terms, and fair treatment of points already earned.",
    "Promotional-rate disclosures. Don't encourage borrowing by customers whose credit is weakening.",
    "Terms shown at application, and the same rules for everyone (fair lending).",
]))
WHEN = dict(zip(LEVERS, [
    "45 days' notice, so savings start in month {start} and are at full value by month {full}. About {y1} arrives "
    "in year 1.",
    "Month {start}, with full value by month {full}. About {y1} arrives in year 1.",
    "Month {start}. Full value by month {full}, because the cap resets each quarter. About {y1} arrives in year 1.",
    "Starts in month {start}, but only saves money as people redeem, so full value comes around month {full}. "
    "About {y1} arrives in year 1.",
    "Charged only on each card's anniversary, so it builds over a full year (full value around month {full}).",
    "Month {start}, because the platform and shops need setting up. Full value by month {full}. About {y1} arrives "
    "in year 1.",
    "Month {start}, with full value by month {full}. About {y1} arrives in year 1.",
    "Balances build slowly, so full value comes around month {full}. About {y1} arrives in year 1.",
    "Only affects new sign-ups, so it builds slowly: full value around month {full}, with about {y1} in year 1.",
]))


# ---------- formats ----------

def join(parts: list[str]) -> str:
    """'A', 'A and B', 'A, B and C'."""
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def about(share: float, words: dict = SHARES) -> str:
    for v, word in words.items():
        if abs(share - v) < 1e-9:
            return word
    return f"{share:.0%}"


def points(cut: float) -> str:
    return f"{cut * 100:.2f}"


# ---------- rows ----------

def rows(v: pd.DataFrame, y1: pd.DataFrame, levers: dict, plans: dict, timing: dict) -> list[dict]:
    """The nine strategy rows and the total: {key, name, problem, change,
    when, rules, who, tip, value, year1}. `v` and `y1` are the Base plan's
    annual and year-1 value per strategy x group (model.lever_values,
    model.year_one); `levers` is the Base plan's {strategy: {group: setting}};
    `plans` is every plan's levers, by plan name (for the fee row)."""
    out = []
    for i, k in enumerate(LEVERS, 1):
        L = {g: float(levers[k][g]) for g in GROUPS}
        val = {g: float(v.loc[k, g]) for g in GROUPS}
        tm = timing[k]
        name = NAMES[k]
        if k == "annual_fee_increase_usd" and not any(L.values()):
            name += " (not used in the Base plan)"
        change = CHANGE[k].format(new=rate(1.5 - max(L.values()) * 100)) if k == "earn_rate_reduction_pp" else CHANGE[k]
        out.append({"key": k, "name": f"{i}. {name}", "problem": PROBLEM[k], "change": change,
                    "when": WHEN[k].format(start=f"{tm['months_to_start']:g}", full=f"{tm['months_to_full_value']:g}",
                                           y1=f"{tm['year1_share']:.0%}"),
                    "rules": RULES[k], "who": WHO[k](L, val, plans), "tip": _tip(val, float(y1.loc[k].sum())),
                    "value": sum(val.values()), "year1": float(y1.loc[k].sum())})
    total, total_y1 = float(v.loc[LEVERS, GROUPS].values.sum()), float(y1.loc[LEVERS].values.sum())
    used = [r for r in out if abs(r["value"]) >= 0.5]
    slow = [PHRASES[r["key"]] for r in used if timing[r["key"]]["year1_share"] < SLOW]
    top = sorted(used, key=lambda r: -r["value"])[:BIGGEST]
    out.append({"key": "total", "name": f"All {number_word(len(LEVERS))} together", "problem": "", "change": "",
                "when": f"About {money(total_y1)} in year 1"
                        + (f", because {join(slow)} take a long time to build." if slow else "."),
                "rules": "Every change: 45 days' notice, and points already earned are never taken away.",
                "who": f"About {money(total)} a year once everything is in place. Biggest items: "
                       + join([f"{PHRASES[r['key']]} ({money(r['value'])})" for r in top]) + ".",
                "tip": f"Base plan: {dollars(total)} a year, {dollars(total_y1)} in year 1.",
                "value": total, "year1": total_y1})
    return out


def _tip(val: dict, y1: float) -> str:
    used = [g for g in GROUPS if abs(val[g]) >= 0.5]
    if not used:
        return "Not used in the Base plan."
    return ("Base plan, a year: " + "; ".join(f"{SHORT[g]} {dollars(val[g])}" for g in used)
            + f". Year 1: {dollars(y1)}.")


def _tiers(L: dict, val: dict, by_value: bool = True) -> tuple[list[tuple[float, list[str]]], list[str]]:
    """Groups that share a setting, highest setting first; inside a tier,
    highest value first (or the fixed order). Plus the groups set to 0."""
    tiers = {}
    for g in GROUPS:
        if L[g]:
            tiers.setdefault(L[g], []).append(g)
    order = (lambda gs: sorted(gs, key=lambda g: -val[g])) if by_value else (lambda gs: gs)
    return [(s, order(gs)) for s, gs in sorted(tiers.items(), key=lambda x: -x[0])], [g for g in GROUPS if not L[g]]


def _names(gs: list[str], short: bool = False) -> str:
    return join([(SHORT if short else FULL)[g] for g in gs])


def _worth(gs: list[str], val: dict) -> str:
    return join([money(val[g]) for g in gs])


def _total(val: dict) -> str:
    return f"Total about {money(sum(val.values()))}."


def _earn_rate(L, val, plans):
    tiers, none = _tiers(L, val)
    s = []
    for i, (cut, gs) in enumerate(tiers):
        if i == 0:
            s.append(f"{_names(gs)} get the biggest cut: 1.5% down to {rate(1.5 - cut * 100)}% on all purchases "
                     f"(−{points(cut)} points), worth {_worth(gs, val)}.")
        else:
            s.append(f"{_names(gs)} get only a small cut (−{points(cut)} points, e.g. 2.0% to "
                     f"{rate(2.0 - cut * 100)}%), worth {_worth(gs, val)}.")
    if none:
        why = ", because they're loyal and their rewards aren't the main problem" if none == ["low_spend"] else ""
        s.append(f"{_names(none)} get no cut{why}.")
    return " ".join(s + [_total(val)])


def _cash_like(L, val, plans):
    tiers, none = _tiers(L, val)
    s = ["The same rule applies to everyone, but how much it bites depends on how much of each group's spending is "
         "cash-like."]
    hardest = None
    for i, (share, gs) in enumerate(tiers):
        if i == 0 and len(gs) == 1:
            hardest = gs[0]
            s.append(f"{FULL[hardest]} are hit hardest: about {about(share)} of their rewarded spending stops "
                     f"earning, worth {money(val[hardest])}.")
        elif len(gs) == 1 and hardest and val[gs[0]] > val[hardest]:
            s.append(f"{FULL[gs[0]]} lose points on only about {about(share)} of their spending, but they spend so "
                     f"much that it's worth {money(val[gs[0]])}.")
        else:
            s.append(f"{_names(gs)} lose points on about {about(share)} of their spending, worth {_worth(gs, val)}.")
    if none:
        s.append(f"{_names(none)} keep points on all their spending.")
    return " ".join(s + [_total(val)])


def _cap(L, val, plans):
    tiers, none = _tiers(L, val)
    s = []
    for i, (cut, gs) in enumerate(tiers):
        if i == 0:
            s.append(f"{_names(gs)} get the tight cap: 3% on grocery, gas and dining up to $1,500 a quarter, then 1%. "
                     f"That removes about {about(cut, {**SHARES, 0.2: 'a fifth'})} of their rewards, worth "
                     f"{_worth(gs, val)}.")
        else:
            s.append(f"{_names(gs)} get a looser cap (2% up to $6,000 a year, then 1%), which removes about "
                     f"{about(cut)} of their rewards, worth {_worth(gs, val)}.")
    if none:
        s.append(f"{_names(none)} get no cap, because they don't spend heavily in bonus categories.")
    return " ".join(s + [_total(val)])


def _redemption(L, val, plans):
    tiers, none = _tiers(L, val)
    s = ["Everyone gets the same redemption options, but the saving depends on how each group redeems."]
    top = max(GROUPS, key=lambda g: val[g])
    for i, (cut, gs) in enumerate(tiers):
        if i == 0 and len(gs) == 1:
            how = ": they make small, expensive redemptions, so" if gs[0] == "low_spend" else ":"
            s.append(f"{FULL[gs[0]]} gain most per point{how} each point gets about {about(cut)} cheaper, worth "
                     f"{money(val[gs[0]])}.")
            continue
        who = "all other groups" if i == len(tiers) - 1 and i > 0 and not none else _names(gs)
        s.append(f"For {who} each point gets about {about(cut)} cheaper: "
                 + ", ".join(f"{SHORT[g]} {money(val[g])}" + (" (they redeem the most points)" if g == top else "")
                             for g in gs) + ".")
    if none:
        s.append(f"{_names(none)}: no change.")
    return " ".join(s + [_total(val)])


def _fee(L, val, plans):
    if any(L.values()):
        tiers, none = _tiers(L, val)
        s = [f"{_names(gs)} pay ${fee:,.0f} a year, worth {_worth(gs, val)}." for fee, gs in tiers]
        if none:
            s.append(f"{_names(none, short=True)}: no fee.")
        return " ".join(s + [_total(val)])
    fees = {p: {g: float(lv["annual_fee_increase_usd"][g]) for g in GROUPS} for p, lv in plans.items()}
    used = [p for p, f in fees.items() if any(f.values())]
    s = ["No group pays a fee in the Base plan."]
    if used:
        f = fees[used[-1]]
        payers = sorted((g for g in GROUPS if f[g]), key=lambda g: -f[g])
        parts = [f"{FULL[payers[0]]} would pay ${f[payers[0]]:,.0f}, with a $50 dining credit and anniversary bonus, "
                 "waived in year 1 for $25,000+ spenders"]
        parts += [f"{'heavy ' if g == 'quasi_cash' else ''}{FULL[g]} would pay ${f[g]:,.0f}" for g in payers[1:]]
        plan = join([p.capitalize() for p in used])
        s.append(f"In the {plan} plan{'s' if len(used) > 1 else ''} only: " + "; ".join(parts) + ".")
        never = [g for g in GROUPS if not any(fees[p][g] for p in used)]
        if never:
            s.append(f"{_names(never, short=True)}: never.")
    return " ".join(s)


def _shops(L, val, plans):
    tiers, none = _tiers(L, val)
    s = ["Every group gets the offers in their app." if not none else
         f"{_names([g for t in tiers for g in t[1]])} get the offers in their app.",
         "What differs is how much of their reward cost the shops end up paying."]
    for i, (share, gs) in enumerate(tiers):
        if len(gs) > 1:
            s.append(f"For {_names(gs)}, about {about(share)}: worth {_worth(gs, val)}.")
        elif gs == ["quasi_cash"] and i == len(tiers) - 1:
            s.append(f"For {FULL['quasi_cash']}, only about {about(share)} ({money(val['quasi_cash'])}), because most "
                     "of their spending is rent and tax, not at shops.")
        else:
            s.append(f"For {FULL[gs[0]]}, about {about(share)} ({money(val[gs[0]])}).")
    return " ".join(s + [_total(val)])


def _simpler_card(L, val, plans):
    offered = sorted((g for g in GROUPS if L[g]), key=lambda g: -L[g])
    if not offered:
        return "Not offered to any group in the Base plan."
    n = len(offered)
    s = [f"Offered to only {number_word(n)} group{'s' if n > 1 else ''}." if n < len(GROUPS) else
         "Offered to every group."]
    for i, g in enumerate(offered):
        card = ' to the no-fee "Everyday" card' if i == 0 else ""
        s.append(f"{FULL[g]}: about {one_in(L[g])} move{card}, worth {money(val[g])}.")
    rest = [g for g in GROUPS if not L[g]]
    if rest:
        s.append(f"{_names(rest)} are not offered it, because they use the rewards heavily or are too valuable to "
                 "risk.")
    return " ".join(s + [_total(val)])


def _balances(L, val, plans):
    tiers, none = _tiers(L, val, by_value=False)
    if not tiers:
        return "Not offered to any group in the Base plan."
    who = "Offered in every group" if not none else f"Offered to {_names([g for t in tiers for g in t[1]])} only"
    lift = f"by about {about(tiers[0][0])} for {_names(tiers[0][1])}"
    lift += "".join(f", and by about {about(u)} for {_names(gs)} (a lighter touch)" for u, gs in tiers[1:])
    s = [f"{who}, but only to customers with a credit score of 700+.",
         f"It's expected to raise interest-earning balances {lift}."]
    if all(abs(val[g]) < SMALL for g in GROUPS):
        s.append(f"Worth under {money(SMALL)} in each group, because the low rate gives away most of the interest.")
    else:
        used = [g for t in tiers for g in t[1]]
        s.append(f"Worth {join([f'{money(val[g])} for {FULL[g]}' for g in used])}. {_total(val)}")
    return " ".join(s)


def _bonus_rules(L, val, plans):
    tiers, none = _tiers(L, val, by_value=False)
    s = ["Applies at sign-up, so it shapes new customers who would fall into each group."]
    for i, (cut, gs) in enumerate(tiers):
        lead = "the strongest effect, cutting bonus cost by about" if i == 0 else "about"
        s.append(f"{_names(gs)}: {lead} {about(cut)}, worth {_worth(gs, val)}.")
    nothing = [g for t in tiers for g in t[1] if abs(val[g]) < 0.5]
    if nothing:
        s.append(f"{_names(nothing)} earned almost no sign-up bonuses in the last 12 months, so nothing is saved "
                 "there today.")
    if none:
        s.append(f"{_names(none)}: no change.")
    return " ".join(s + [_total(val)])


WHO = dict(zip(LEVERS, [_earn_rate, _cash_like, _cap, _redemption, _fee, _shops, _simpler_card, _balances,
                        _bonus_rules]))

# ---------- table ----------

COLUMNS = [("Strategy", "13%"), ("The problem it fixes", "14%"), ("What we change (what the customer sees)", "17%"),
           ("When the money comes in", "13%"), ("Rules we must follow", "13%"),
           ("Who gets it, how it's applied, and what it's worth a year", "30%")]


def table_html(table: list[dict]) -> str:
    """The rows as the page's wrapped table; hovering on a strategy name shows
    its exact Base values. Every piece of text is escaped."""
    cols = "".join(f'<col style="width:{w}">' for _, w in COLUMNS)
    head = "".join(f"<th>{escape(h)}</th>" for h, _ in COLUMNS)
    body = []
    for r in table:
        cells = [f'<span class="g" title="{escape(r["tip"])}">{escape(r["name"])}</span>'] + [
            escape(r[k]) for k in ("problem", "change", "when", "rules", "who")]
        tr = ' class="total"' if r["key"] == "total" else ""
        body.append(f"<tr{tr}>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f'<div class="pi-tw"><table class="pi-table wrap pi-story"><colgroup>{cols}</colgroup>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
