"""The "Who we change and how" table on Strategies and assumptions: the six
groups in plain sentences for the executive committee.

The wording is the copy agreed for this table. Every figure comes from the
loaded portfolio and the assumptions in use: thresholds, the Base plan's
strategy settings and each group's Base result (model.summary, never
recomputed). The offer designs in the text (2.0% and 1.5% everyday rates,
3% categories, $1,500 a quarter, $25 minimum, the bonus rules) are
illustrative examples, not model inputs.

Pure functions of (account frame, summary, Base levers, thresholds), so the
audit can check them without Streamlit.
"""
from __future__ import annotations
from html import escape

import pandas as pd

ORDER = ["relationship", "quasi_cash", "bonus_chasers", "optimizers", "low_spend", "unassigned"]
NAMES = {"relationship": "Relationship customers", "quasi_cash": "Quasi-cash users",
         "bonus_chasers": "Sign-up bonus chasers", "optimizers": "Optimizers: big spenders who pay in full",
         "low_spend": "Low-spend loyalists", "unassigned": "Unassigned"}
NUMBERS = dict(zip(ORDER, "①②③④⑤⑥"))
# badge text, background, text colour
BADGES = {"relationship": ("Protect", "#487ec6", "#fff"), "quasi_cash": ("Fix", "#f1803f", "#fff"),
          "bonus_chasers": ("Fix", "#f1803f", "#fff"), "optimizers": ("Strongest changes", "#c9611f", "#fff"),
          "low_spend": ("Fix gently", "#f7b78f", "#1b2540"), "unassigned": ("Not a reward problem", "#808084", "#fff")}
FEW_LEAVE = 0.05        # below this leave rate the sentence says "Only about 1 in N"
BREAK_EVEN = 0.05       # |after| under this share of |before| reads "roughly break-even"
UNASSIGNED_LIMIT = 0.1  # above this share of screened cards, the group rules need adjusting
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
FRACTIONS = {0.25: "a quarter", 0.5: "half", 0.75: "three quarters", 1 / 3: "a third", 2 / 3: "two thirds", 1.0: "all"}


# ---------- formats ----------

def money(v: float) -> str:
    """$3.20M, $236K, $512 (sign dropped: the sentence says losing or making)."""
    a = abs(float(v))
    if a >= 1e6 or round(a / 1e3) >= 1000:
        return f"${a / 1e6:,.2f}M"
    if a >= 1e3:
        return f"${a / 1e3:,.0f}K"
    return f"${a:,.0f}"


def dollars(v: float) -> str:
    """$25,000; −$487,299."""
    return ("−" if round(v) < 0 else "") + f"${abs(v):,.0f}"


def one_in(rate: float) -> str:
    """0.12 -> '1 in 8'; under 1% -> 'fewer than 1 in 100'."""
    if rate < 0.01:
        return "fewer than 1 in 100"
    return f"1 in {round(1 / rate)}"


def fraction(share: float) -> str:
    for v, word in FRACTIONS.items():
        if abs(share - v) < 1e-9:
            return word
    return f"{share:.0%}"


def number_word(n: float) -> str:
    return WORDS.get(int(n), f"{n:,.0f}") if float(n).is_integer() else f"{n:g}"


def years(months: float) -> str:
    if months % 12 == 0:
        y = int(months // 12)
        return f"{y} year{'s' if y != 1 else ''}"
    return f"{months:g} months"


def rate(pp: float) -> str:
    """An earn rate in percent: 2.0, 1.9, 1.25."""
    s = f"{pp:.2f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def joined(parts: list[str]) -> str:
    if len(parts) < 3:
        return " and ".join(parts)
    return ", ".join(parts[:-1]) + ", and " + parts[-1]


def sentence(parts: list[str]) -> str:
    s = joined(parts)
    return s[0].upper() + s[1:] + "."


def after_phrase(before: float, after: float) -> str:
    if abs(after) < BREAK_EVEN * abs(before):
        return "roughly break-even"
    return f"making {money(after)}" if after > 0 else f"losing {money(after)}"


def goes(before: float, after: float) -> str:
    start = f"losing {money(before)}" if before < 0 else f"making {money(before)}"
    return f"Goes from {start} to {after_phrase(before, after)}"


def leave_sentence(rate_: float) -> str:
    if rate_ <= 0:
        return "No one is expected to leave"
    return f"{'Only about' if rate_ < FEW_LEAVE else 'About'} {one_in(rate_)} may leave"


# ---------- figures ----------

def figures(t: pd.DataFrame, sm: pd.DataFrame) -> dict:
    """Per group and total: cards, before, after, change, leaving, leave
    rate, average bonus paid and the shop fee per dollar spent, read from the
    segmented frame and model.summary's Base rows."""
    s = t[t["screened"]]
    out = {}
    for g in ORDER + ["total"]:
        r = sm.loc[g]
        x = s if g == "total" else s[s["segment"] == g]
        paid = x.loc[x["bonus_paid"] > 0, "bonus_paid"]
        out[g] = {"cards": float(r.accounts), "before": float(r.baseline_fully_loaded_profit),
                  "after": float(r.post_fully_loaded_profit), "change": float(r.change_fully_loaded_profit),
                  "leaving": float(r.accounts_lost), "leave_rate": float(r.attrition_rate),
                  "avg_bonus": float(paid.mean()) if len(paid) else 0.0,
                  "shop_fee": float(x["interchange"].sum() / x["spend"].sum()) if x["spend"].sum() > 0 else 0.0}
    return out


# ---------- table ----------

COLUMNS = [("Group", "15%"), ("Who they are", "20%"), ("Why they lose money", "18%"), ("What we'll do", "27%"),
           ("What happens", "20%")]


def table_html(story: list[dict]) -> str:
    """The rows as the page's wrapped table; hovering on a group name shows
    the exact figures. Every piece of text is escaped."""
    cols = "".join(f'<col style="width:{w}">' for _, w in COLUMNS)
    head = "".join(f"<th>{escape(h)}</th>" for h, _ in COLUMNS)
    body = []
    for r in story:
        badge = ""
        if r["badge"]:
            text, bg, fg = r["badge"]
            badge = f'<span class="pi-badge" style="background:{bg};color:{fg}">{escape(text)}</span>'
        group = f'<span class="g" title="{escape(r["tip"])}">{escape(r["name"])}</span>{badge}'
        cells = [group] + [escape(r[k]) for k in ("who", "why", "do", "happens")]
        tr = ' class="total"' if r["key"] == "total" else ""
        body.append(f"<tr{tr}>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f'<div class="pi-tw"><table class="pi-table wrap pi-story"><colgroup>{cols}</colgroup>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


# ---------- text ----------

def rows(t: pd.DataFrame, sm: pd.DataFrame, levers: dict, th: dict) -> list[dict]:
    """The six group rows and the total: {key, name, badge, who, why, do,
    happens, tip}. `levers` is the Base plan's {lever: {segment: value}}."""
    f = figures(t, sm)
    L = lambda lever, g: float(levers[lever][g])
    best = max((g for g in ORDER[:-1] if f[g]["cards"]), key=lambda g: f[g]["change"], default=None)
    out = []
    for g in ORDER:
        x = f[g]
        who, why, do, happens = _copy(g, x, L, th, best, f["total"]["cards"])
        if not x["cards"] and g != "unassigned":
            happens = "No cards in this group in this portfolio."
        out.append({"key": g, "name": f"{NUMBERS[g]} {NAMES[g]}", "badge": BADGES[g], "who": who, "why": why,
                    "do": do, "happens": happens, "tip": _tip(x), **x})
    x = f["total"]
    out.append({"key": "total", "name": "All groups together", "badge": None, "who": "", "why": "", "do": "",
                "happens": f"{goes(x['before'], x['after'])}. {leave_sentence(x['leave_rate'])}.",
                "tip": _tip(x), **x})
    return out


def _tip(x: dict) -> str:
    return (f"{x['cards']:,.0f} cards. Card profit a year: {dollars(x['before'])} today, "
            f"{dollars(x['after'])} with the Base plan. Expected to leave: {x['leaving']:,.1f} cards.")


def _copy(g: str, x: dict, L, th: dict, best: str | None, total_cards: float) -> tuple[str, str, str, str]:
    std = f"{goes(x['before'], x['after'])}. {leave_sentence(x['leave_rate'])}."
    if g == "relationship":
        who = (f"Their card loses money on its own, but they're valuable to the bank. They make at least "
               f"{dollars(th['relationship_min_noncard_profit_usd'])} a year of profit from savings or loans, or keep "
               f"{dollars(th['relationship_min_deposit_balance_usd'])} or more in deposits.")
        why = ("Their rewards cost more than the card earns, but the rest of their banking more than makes up for "
               "it. If they leave, the bank loses their deposits and loans too.")
        cut = L("earn_rate_reduction_pp", g)
        parts = []
        if cut > 0:
            parts.append(f"a tiny cut to everyday rewards (for example 2.0% to {rate(2.0 - cut * 100)}%)")
        if L("bonus_category_cap_cut", g) > 0:
            parts.append("a modest cap on bonus categories")
        if L("merchant_funded_share", g) > 0:
            parts.append("offers paid for by shops")
        if L("revolving_balance_uplift", g) > 0:
            parts.append("a small balance-transfer offer")
        if cut > 0 or L("bonus_category_cap_cut", g) > 0:
            do = "Only very gentle changes. " + sentence(parts)
        else:
            do = "No cuts to their rewards. We only add offers paid for by shops."
        if L("annual_fee_increase_usd", g) == 0 and L("product_change_share", g) == 0:
            do += " No fee and no change of card."
        return who, why, do, std

    if g == "quasi_cash":
        who = ("Customers who pay rent, tax, utilities, wallet top-ups, money transfers or gift cards with the card. "
               f"Either {fraction(th['quasi_cash_min_spend_share'])} or more of their spending is this kind of "
               f"payment, or the bank earns {th['quasi_cash_max_effective_interchange'] * 100:g} cents or less per "
               "dollar they spend.")
        why = ("The bank pays 1.5 to 2 cents in rewards on payments that earn it almost nothing, so every such "
               "payment loses money.")
        do = []
        if L("excluded_spend_share", g) > 0:
            do.append("Stop paying points on cash-like payments (wallet top-ups, money transfers, tax, gambling) and "
                      "on gift cards of $200 or more. Pay a reduced 0.5% on rent and utilities paid through a "
                      f"processor. About {fraction(L('excluded_spend_share', g))} of their rewarded spending stops "
                      "earning points.")
        extra = [p for p, k in [("a small cut to everyday rewards", "earn_rate_reduction_pp"),
                                ("tighter welcome-bonus rules", "signup_bonus_cost_cut")] if L(k, g) > 0]
        if extra:
            do.append(f"Also {joined(extra)}.")
        happens = f"{goes(x['before'], x['after'])}. {leave_sentence(x['leave_rate'])}"
        happens += (", mostly those who only used the card to earn points on rent or tax." if x["leave_rate"] > 0
                    else ".")
        return who, why, " ".join(do), happens

    if g == "bonus_chasers":
        who = (f"Customers who opened the card within the last {th['bonus_chaser_max_tenure_months']:g} months, got "
               f"the welcome bonus, then cut their spending by {th['bonus_chaser_min_spend_drop']:.0%} or more or "
               f"stopped using it. Many have opened {number_word(th['bonus_chaser_min_inquiries_12m'])} or more "
               "other cards in a year.")
        bonus = round(x["avg_bonus"], -1)
        why = (f"The welcome bonus (around {dollars(bonus)}) costs more than the card will ever earn from them."
               if bonus else "The welcome bonus costs more than the card will ever earn from them.")
        do = []
        if L("signup_bonus_cost_cut", g) > 0:
            do.append("Tighter welcome-bonus rules: one bonus per card family every 4 years; no bonus for anyone who "
                      "opened 5 or more cards in 2 years; a higher spending target ($4,000 in 6 months instead of "
                      "$3,000 in 3); and the bonus is taken back if the card closes within a year.")
        if L("product_change_share", g) > 0:
            do.append(f"{one_in(L('product_change_share', g)).capitalize()} are moved to a no-fee card without "
                      "rewards.")
        extra = [p for p, k in [("a small cut to everyday rewards", "earn_rate_reduction_pp"),
                                ("a balance offer", "revolving_balance_uplift")] if L(k, g) > 0]
        if extra:
            do.append(f"Also {joined(extra)}.")
        happens = std
        if x["after"] < 0 and after_phrase(x["before"], x["after"]) != "roughly break-even":
            happens += (" It still loses money because bonuses already paid can't be taken back; the new rules "
                        "mainly protect against future sign-ups.")
        return who, why, " ".join(do), happens

    if g == "optimizers":
        who = (f"Customers who spend over {dollars(th['optimizer_min_annual_spend_usd'])} a year, pay in full almost "
               "every month, and put most of their spending on grocery, gas and dining, where the card pays the "
               "richest rewards.")
        why = ("They never pay interest, so the bank earns only the shop fee, about "
               f"{round(x['shop_fee'] * 100):g} cents per dollar. But on their favourite categories the card pays "
               "them 3 cents. The more they spend, the more the bank loses.")
        do = []
        cut = L("earn_rate_reduction_pp", g)
        if cut > 0:
            do.append(f"Lower the everyday reward from 1.5% to {rate(1.5 - cut * 100)}%.")
        if L("bonus_category_cap_cut", g) > 0:
            do.append("Keep 3% on grocery, gas and dining, but only up to $1,500 of spending a quarter; above that "
                      "it drops to 1%.")
        extra = [p for p, k in [("add offers paid for by shops", "merchant_funded_share"),
                                ("offer a balance transfer or instalment plan so some start paying interest",
                                 "revolving_balance_uplift")] if L(k, g) > 0]
        if extra:
            do.append(sentence(extra).replace(" and offer", ", and offer"))
        happens = f"{goes(x['before'], x['after'])}"
        happens += ", the biggest improvement of any group." if best == g else "."
        happens += f" {leave_sentence(x['leave_rate'])}"
        happens += ", because these customers shop around for the best card." if x["leave_rate"] > 0 else "."
        return who, why, " ".join(do), happens

    if g == "low_spend":
        who = (f"Long-standing customers ({years(th['low_spend_min_tenure_months'])} or more) who use the card most "
               f"months ({th['low_spend_min_active_months']:g} or more of 12) but spend under "
               f"{dollars(th['low_spend_max_annual_spend_usd'])} a year.")
        why = ("Their spending is too small to cover the card's running costs plus rewards. They also tend to "
               "redeem small amounts in costly ways, such as merchandise.")
        do = []
        no_cut = L("earn_rate_reduction_pp", g) == 0
        if no_cut:
            do.append("No cut to their rewards, because they're loyal.")
        if L("redemption_steering_cut", g) > 0:
            do.append(f"{'Instead, make' if no_cut else 'Make'} redemptions cheaper: a $25 minimum for cash, "
                      "merchandise repriced, and automatic statement credit by default.")
        if L("product_change_share", g) > 0:
            do.append(f"Offer {one_in(L('product_change_share', g))} a no-fee \"Everyday\" card: 1% on everything, "
                      "an interest rate 2 points lower, the same account and limit, and their points turned into "
                      "cash at full value.")
        return who, why, " ".join(do), std

    # unassigned
    who = "Cards that lose money but don't fit any of the groups above."
    why = "The loss most likely comes from bad debt, fraud or servicing costs, not rewards."
    do = "No reward changes. These cards are passed to the credit and operations teams."
    share = x["cards"] / total_cards if total_cards else 0.0
    happens = f"{x['cards']:,.0f} cards losing {money(x['before'])} a year. No change from the reward plan."
    if share > UNASSIGNED_LIMIT:
        happens += (f" This group is already about {one_in(share)} cards, more than "
                    f"{one_in(UNASSIGNED_LIMIT)}, so the group rules need adjusting.")
    else:
        happens += f" If this group grows above about {one_in(UNASSIGNED_LIMIT)} cards, the group rules need adjusting."
    return who, why, do, happens
