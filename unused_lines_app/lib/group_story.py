"""The "Who we change and how" table on The four strategies: the six customer
groups in plain sentences (who they are, why they cost the bank money, what
we'll do, what happens), as the user worded it.

Every figure comes from the dataset in use and the assumptions: group sizes
and costs (results.group_table / problem), thresholds and lever settings
(cfg), and each strategy's Base value (the strategies summary). Nothing is
recomputed. Offer designs in the text ("5% back on groceries and gas", the
phone-wallet prompt, "30%+ in 3 of 6 months") are illustrative wording, not
model inputs.
"""
from __future__ import annotations
from html import escape

import pandas as pd

from unused_lines_app.lib import results as R

ORDER = ["deteriorating", "relationship", "dormant", "sock_drawer", "transactors", "unassigned"]
NAMES = {"deteriorating": "Rising risk", "relationship": "Relationship customers", "dormant": "Unused cards (dormant)",
         "sock_drawer": "Occasional users", "transactors": "Pay-in-full customers", "unassigned": "Other"}
NUMBERS = dict(zip(ORDER, "①②③④⑤⑥"))
# badge text, background, text colour
BADGES = {"deteriorating": ("Act first", "#c9611f", "#fff"), "relationship": ("Protect", "#487ec6", "#fff"),
          "dormant": ("Use it or lose it", "#f1803f", "#fff"), "sock_drawer": ("Engage, then trim", "#f7b78f", "#1b2540"),
          "transactors": ("Light touch", "#a9c3e6", "#1b2540"), "unassigned": ("Not a limit problem", "#808084", "#fff")}
FEW_LEAVE = 0.05  # under this share of the group leaving reads "Very few leave"
MOSTLY = 0.9      # drawdown reduction at least this share of the value reads "almost all from smaller losses"


def millions(v: float) -> str:
    """A cost in millions, as the table words them: $0.80M, $1.63M; under
    $100K (small datasets) the app's usual $81K / $3,694."""
    return f"${abs(v) / 1e6:,.2f}M" if abs(v) >= 1e5 else R.short(abs(v))


def step(tb: pd.DataFrame, strategy: str, key: str) -> pd.Series | None:
    s = tb[(tb["strategy"] == strategy) & (tb["step"] == key)]
    return s.iloc[0] if len(s) else None


def rows(f: pd.DataFrame, cfg: dict, st_: dict) -> list[dict]:
    """The six group rows and the total: {key, name, badge, who, why, do,
    happens, tip}. `st_` is the Base strategies summary."""
    g = R.group_table(f, cfg)
    pb = R.problem(f)
    tb = st_["table"]
    out = []
    for key in ORDER:
        x = g.loc[key]
        who, why, do, happens = _copy(key, x, cfg, st_, tb, pb, f)
        tip = (f"{x['cards']:,.0f} cards. Unused-limit cost {R.short(x['total'])} a year "
               f"(drawdown risk {R.short(x['drawdown'])}). Card profit {R.short(x['card_profit'])} a year.")
        out.append({"key": key, "name": f"{NUMBERS[key]} {NAMES[key]}", "badge": BADGES[key], "who": who, "why": why,
                    "do": do, "happens": happens, "tip": tip, "cards": float(x["cards"]), "cost": float(x["total"])})
    ap = st_["approved_combined"]
    happens = (f"Base plan {R.signed_short(ap['headline_value'])} a year; "
               f"{R.signed_short(st_['awaiting_decision'])} more if you decide on the unused cards; "
               f"{R.signed_short(st_['proposed'])} from stopping automatic increases; "
               f"{R.short(ap['capital_released'])} of capital freed (one-time); "
               f"about {ap['accounts_leaving']:,.0f} cards may close.")
    out.append({"key": "total", "name": "All groups together", "badge": None, "who": f"{pb['accounts']:,} cards",
                "why": f"{millions(pb['cost'])} a year in unused-limit cost", "do": "", "happens": happens,
                "tip": f"{pb['accounts']:,} cards. Unused-limit cost {R.short(pb['cost'])} a year.",
                "cards": float(pb["accounts"]), "cost": float(pb["cost"])})
    return out


def _copy(key, x, cfg, st_, tb, pb, f) -> tuple[str, str, str, str]:
    rules = cfg["segments"]["rules"]
    sm = cfg["levers"]["system_mode"]
    wb = cfg["workbook"]["levers"]["base"]
    n = int(x["cards"])
    if key == "deteriorating":
        r = rules["deteriorating"]
        s = step(tb, "right_size", "rising_risk")
        who = (f"{n:,} customers who barely use their card but whose risk of not paying is rising: a "
               f"{r['pd_annual_min']:.0%} or higher chance of default this year, or a credit score down "
               f"{r['score_drop_6m_min']:g}+ points in 6 months.")
        why = ("Their big unused limit is a danger. People in trouble often max out their card just before they stop "
               f"paying. This group alone carries {millions(x['drawdown'])} of the {millions(pb['drawdown'])} "
               "expected drawdown loss.")
        do = (f"Lower the limit early: to their current balance plus "
              f"{sm['decrease_target']['deteriorating']['multiple'] - 1:.0%} (never below "
              f"${sm['floor_minimum_line_usd']:,.0f}), checked every month.")
        if wb["campaign_share"]["deteriorating"] == 0:
            do += " No spending or balance offers."
        do += (" They get a letter giving the specific reasons, and no over-limit fees or penalty rates for "
               f"{cfg['treatment']['fee_restriction_days_after_decrease']} days.")
        if s is None or not s["customers"]:
            return who, why, do, "No change in the base plan."
        happens = f"About {R.signed_short(s['headline_value'])} a year"
        if s["headline_value"] > 0 and s["drawdown_reduction"] >= MOSTLY * s["headline_value"]:
            happens += ", almost all from smaller losses if they default"
        happens += ". " + ("Very few leave." if s["accounts_leaving"] < FEW_LEAVE * n
                           else f"About {s['accounts_leaving']:,.0f} may leave.")
        return who, why, do, happens

    if key == "relationship":
        r = rules["relationship"]
        s = step(tb, "right_size", "relationship")
        who = (f"{n:,} customers whose card loses money but who are valuable overall: at least "
               f"${r['noncard_profit_min_usd']:,.0f} a year of profit from savings or loans, "
               f"${r['deposits_plus_investments_min_usd']:,.0f}+ in deposits, or a premium or private-bank customer.")
        why = (f"The card on its own loses {millions(x['card_profit'])} a year, and their unused limits add "
               f"{millions(x['total'])} of cost. But their other banking more than makes up for it.")
        tail = " They can still ask for an increase at any time. Any offer to use the card more is a small test only."
        keep = "The card loss is accepted in exchange for keeping their deposits and loans."
        if s is None or not s["customers"]:
            return who, why, "No limit cuts." + tail, f"No change in the base plan. {keep}"
        do = (f"No limit cuts for almost all of them: only {int(s['customers']):,} with the most unused credit get "
              f"a smaller trim (about {wb['decrease_cut']['relationship']:.0%})." + tail)
        return who, why, do, f"About {R.signed_short(s['headline_value'])} a year from those few trims. {keep}"

    if key == "dormant":
        r = rules["dormant"]
        wn = cfg["warning"]
        incentive = cfg["workbook"]["portfolio"]["incentive_per_responder"]
        who = (f"{n:,} cards with no purchases, no cash and a ${r['balance_max_usd']:,.0f} balance for "
               f"{r['inactive_months_min']:g} months or more.")
        why = ("They earn nothing, yet the bank still holds capital and cash against them and pays to reissue their "
               f"cards. They cost {millions(x['total'])} a year.")
        do = (f"Three steps: (1) invite them back: \"${incentive:,.0f} credit when you spend $500 in 90 days\", with a "
              f"prompt to add the card to their phone wallet. (2) If there's no response, send a {wn['notice_days']}-day "
              f"warning with a one-click \"keep my card\". (3) After {sm['closure_min_inactive_months']}+ months "
              "without use, close the card or reduce it to a small limit, and don't automatically reissue expiring "
              "cards (a new card is free on request). No inactivity fees; those are banned.")
        parts = [(step(tb, "use_it_or_lose_it", k), label) for k, label in
                 [("close", "closures"), ("non_reissue", "no automatic reissue"), ("rightsize", "smaller limits")]]
        parts = [(s, label) for s, label in parts if s is not None]
        total = sum(s["headline_value"] for s, _ in parts)
        happens = (f"Up to {R.signed_short(total)} a year: "
                   + ", ".join(f"{label} {R.short(s['headline_value'])}" for s, label in parts) + ".")
        if any(s["status"] == "awaiting_decision" for s, _ in parts):
            happens += " This needs your decision, so it's not yet counted in the base plan."
        inv = step(tb, "use_it_or_lose_it", "invite")
        if inv is not None and inv["headline_value"] < 0:
            happens += f" The invite itself costs {R.short(-inv['headline_value'])} a year and is in the base plan."
        return who, why, do, happens

    if key == "sock_drawer":
        r = rules["sock_drawer"]
        s = step(tb, "right_size", "occasional")
        camp = tb[tb["strategy"] == "re_engage"]["headline_value"].sum()
        who = (f"{n:,} customers who use the card {r['active_months_max']:g} months a year or less and spend under "
               f"${r['spend_max_usd']:,.0f}: a \"backup\" card in a drawer.")
        why = f"A large limit carried for very little spending costs {millions(x['total'])} a year."
        do = ("Test an offer first on a sample: \"5% back on groceries and gas for 3 months\" and \"$25 for putting 2 "
              "regular bills on the card\". For those who don't respond, trim the limit by about "
              f"{wb['decrease_cut']['sock_drawer']:.0%}, never below {sm['floor_balance_multiple']:g}× their balance. "
              "The letter includes \"ask for your limit back\" in the app.")
        happens = (f"About {R.signed_short(s['headline_value'])} a year from the trims." if s is not None
                   else "No trims in the base plan.")
        happens += (" The offer loses money so far, so it's rolled out only if the test proves it pays." if camp < 0
                    else f" The offer adds about {R.signed_short(camp)} a year.")
        return who, why, do, happens

    if key == "transactors":
        r = rules["transactors"]
        s = st_["strategies"].get("stop_auto_increases")
        who = (f"{n:,} customers who pay in full almost every month ({r['paid_in_full_months_min']:g}+ of 12), spend "
               f"${r['spend_min_usd']:,.0f}+ a year, but never use more than {r['peak_utilisation_max']:.0%} of their "
               "limit.")
        why = (f"They're good, active customers, but their limit is far higher than they ever need. It costs "
               f"{millions(x['total'])} a year.")
        do = ("No limit cuts. They're the most likely to leave and take their spending elsewhere. Stop automatic limit "
              "increases unless they actually use 30%+ of the limit in 3 of 6 months; they can still request one.")
        happens = ("No change in the base plan." if s is None else
                   f"Stopping automatic increases (across all groups) is worth about {R.signed_short(s['headline_value'])} "
                   "a year. It's shown separately because it isn't in the workbook.")
        return who, why, do, happens

    who = f"{n:,} cards that fit none of the groups above."
    why = (f"Their loss probably comes from rewards, servicing or fraud, not the unused limit. They cost "
           f"{millions(x['total'])} a year.")
    return who, why, "No limit action. These cards are passed to the rewards and operations teams.", "No change."


COLUMNS = [("Group", "14%"), ("Who they are", "20%"), ("Why they cost the bank money", "19%"),
           ("What we'll do", "27%"), ("What happens", "20%")]


def table_html(story: list[dict]) -> str:
    """The rows as a wrapped table; hovering on a group name shows its exact
    figures. Every piece of text is escaped."""
    cols = "".join(f'<col style="width:{w}">' for _, w in COLUMNS)
    head = "".join(f"<th>{escape(h)}</th>" for h, _ in COLUMNS)
    body = []
    for r in story:
        badge = ""
        if r["badge"]:
            text, bg, fg = r["badge"]
            badge = f'<span class="pi-gbadge" style="background:{bg};color:{fg}">{escape(text)}</span>'
        group = f'<span class="g" title="{escape(r["tip"])}">{escape(r["name"])}</span>{badge}'
        cells = [group] + [escape(r[k]) for k in ("who", "why", "do", "happens")]
        tr = ' class="total"' if r["key"] == "total" else ""
        body.append(f"<tr{tr}>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f'<div class="pi-tw"><table class="pi-table wrap pi-story"><colgroup>{cols}</colgroup>'
            f'<thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
