"""The customer table on The four strategies and its two pop-ups, structured as
the Rewards system's Customer drill-down.

- Every selected card, with its group (the "Who we change and how" names),
  its unused credit, its main strategy (the one of the four worth the most for
  it, unused_lines_app/lib/customer_values.py), card profit and "Recovered,
  year 1" under the chosen scenario, all four strategies counted.
- A customer ID opens the card: the selection tests, the group rules against
  this card's own values, what the unused credit costs and what each strategy
  does to it.
- A strategy opens the plan for that customer: the problem, who is in the
  group, what changes, every strategy step that reaches this card with what it
  means for them and what it is worth, how it is put in place, a worked example
  and the watch-out.

The copy is fixed wording; figures come from the dataset in use and the
assumptions. Offer designs ("$25 credit when you spend $500 in 90 days") are
illustrative, as in unused_lines_app/lib/group_story.py.
"""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from unused_lines_app.lib import customer_values as CV, group_story as GS, guide as G, state as S, theme as T

NO_ACTION = "No action"
PROTECTED = "No action: protected customer"
# How a step is named in the pop-ups.
STEP_LABELS = {"right_size:rising_risk": "Lower the limit early (rising risk)",
               "right_size:occasional": "Trim the limit",
               "right_size:relationship": "A smaller trim",
               "re_engage:campaign": "An offer to use the card more",
               "use_it_or_lose_it:invite": "Invite back",
               "use_it_or_lose_it:rightsize": "Lower the limit after the 90-day warning",
               "use_it_or_lose_it:close": "Close after the 90-day warning",
               "use_it_or_lose_it:non_reissue": "Don't reissue at expiry",
               "stop_auto_increases:suppress": "Stop automatic limit increases",
               CV.OVERLAP: "Both on one card (limit trim and offer together)"}
WATCH = {"deteriorating": "Cut early, but explain why: every cut needs a letter with the specific reasons, and no "
                          "over-limit fee or penalty rate on the lower limit for 45 days.",
         "relationship": "These customers are valuable overall: trim very few, and only lightly, so their deposits "
                         "and loans stay with the bank.",
         "dormant": "The warning must be clear and fair: using the card resets the clock, and inactivity fees are "
                    "never charged.",
         "sock_drawer": "Test the offer on a sample first: at today's offer costs the engagement campaign loses money.",
         "transactors": "Good customers: their limits are not cut; only light-touch offers and no automatic "
                        "increases.",
         "unassigned": "Their losses are not caused by unused credit, so limit changes are not the fix."}
GROUP_TESTS = {"deteriorating": (["pd", "score_drop"], "any"),
               "relationship": (["noncard_profit", "deposits", "premium"], "any"),
               "dormant": (["inactive", "zero_balance"], "all"), "sock_drawer": (["active", "spend"], "all"),
               "transactors": (["paid", "peak", "spend"], "all")}


def label(cfg: dict, key: str) -> str:
    d = cfg["strategies"]["definitions"][key]
    return f"{d['number']}. {d['name']}"


def recovered_header(scn: str) -> str:
    return f"Recovered, year 1 ({scn.capitalize()})"


HEADERS = ["Customer ID", "Group", "Unused credit", "Strategy", "Card profit, 12 months"]


def rows(f: pd.DataFrame, acc: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Every selected card for the table, indexed by account, largest loss first."""
    s = f.loc[acc.index]
    main = CV.main_strategy(acc, cfg)
    plan = main.map(lambda k: label(cfg, k) if k else NO_ACTION)
    plan = plan.where(~s["protected"], PROTECTED)
    return pd.DataFrame({
        "customer": s["customer"], "group": s["rule_segment"], "group_name": s["rule_segment"].map(GS.NAMES),
        "unused": s["ucl"], "main": main, "plan": plan, "profit": s["card_profit"],
        "full": acc["full"].astype(float), "recovered": acc["year1"].astype(float),
    }, index=acc.index).sort_values("profit")


# ------------------------------------------------------------ helpers shared by the pop-ups
def _title(text: str) -> None:
    T.html(f'<div class="pi-card-title" style="margin-top:18px">{escape(text)}</div>')


def _para(markup: str) -> None:
    T.html(f'<div style="font-size:14px;line-height:22px;color:{T.INK};margin-top:6px">{markup}</div>')


def _table(columns: list[tuple[str, str]], body: list[list[str]], widths: list[str], total: bool = False) -> str:
    """A wrapped table; cells are HTML built here from escaped text."""
    cols = "".join(f'<col style="width:{w}">' for w in widths)
    head = "".join(f'<th class="{"r" if a == "r" else ""}">{escape(h)}</th>' for h, a in columns)
    trs = []
    for n, row in enumerate(body):
        tr = ' class="total"' if total and n == len(body) - 1 else ""
        trs.append(f"<tr{tr}>" + "".join(f'<td class="{"r" if columns[i][1] == "r" else ""}">{c}</td>'
                                          for i, c in enumerate(row)) + "</tr>")
    return (f'<div class="pi-tw"><table class="pi-table wrap"><colgroup>{cols}</colgroup><thead><tr>{head}</tr>'
            f'</thead><tbody>{"".join(trs)}</tbody></table></div>')


def _money(v: float, plus: bool = True) -> str:
    cls = ' class="pi-neg"' if round(v) < 0 else ""
    return f"<span{cls}>{escape(T.whole(v, plus=plus))}</span>"


def _met(b: bool) -> str:
    return "Met" if b else '<span class="pi-neg">Not met</span>'


def _paid_months(row: pd.Series, tr: dict) -> float:
    """Months paid in full, plus months with nothing owed when the rule counts
    them (as engine/unused_lines/segments.py tests it)."""
    return row["cycles_paid_in_full_12m"] + (row["cycles_zero_statement_12m"] if tr["nothing_due_counts_as_paid"]
                                             else 0)


def _test_text(key: str, row: pd.Series, cfg: dict) -> str:
    """One group rule with this card's own value."""
    r = cfg["segments"]["rules"]
    d, rel, dor, so, tr = r["deteriorating"], r["relationship"], r["dormant"], r["sock_drawer"], r["transactors"]
    return {
        "deteriorating.pd": f"Chance of default in the next year: {row['pd_used']:.1%} (rule: {d['pd_annual_min']:.0%} "
                            "or more)",
        "deteriorating.score_drop": f"Credit score change in 6 months: "
                                    f"{row['bureau_score_change_6m']:+.0f}".replace("-", T.MINUS)
                                    + f" points (rule: down {d['score_drop_6m_min']:.0f}+)",
        "relationship.noncard_profit": f"Other products earn {T.whole(row['noncard_profit'])} a year (rule: "
                                       f"${rel['noncard_profit_min_usd']:,.0f}+)",
        "relationship.deposits": f"Deposits: {T.whole(row['deposit_balance'])} (rule: "
                                 f"${rel['deposits_plus_investments_min_usd']:,.0f}+)",
        "relationship.premium": f"Customer segment: {row['customer_segment']} (rule: "
                                + " or ".join(rel["premium_segments"]) + ")",
        "dormant.inactive": f"Months since the last transaction: {row['months_since_last_transaction']:.0f} (rule: "
                            f"{dor['inactive_months_min']:.0f}+)",
        "dormant.zero_balance": f"Months with a balance in the last 12: {row['months_with_balance_12m']:.0f} (rule: "
                                "none)",
        "sock_drawer.active": f"Active months in the last 12: {row['active_months_12m']:.0f} (rule: "
                              f"{so['active_months_max']:.0f} or fewer)",
        "sock_drawer.spend": f"Spend in the last 12 months: {T.whole(row['spend_12m'])} (rule: under "
                             f"${so['spend_max_usd']:,.0f})",
        "transactors.paid": f"Months paid in full (or nothing owed): {_paid_months(row, tr):.0f} of 12 "
                            f"(rule: {tr['paid_in_full_months_min']:.0f}+)",
        "transactors.peak": f"Busiest month used {row['peak_statement_utilisation_12m']:.0%} of the limit (rule: "
                            f"under {tr['peak_utilisation_max']:.0%})",
        "transactors.spend": f"Spend in the last 12 months: {T.whole(row['spend_12m'])} (rule: "
                             f"${tr['spend_min_usd']:,.0f}+)",
    }[key]


def _group_rules(row: pd.Series, cfg: dict, only: str | None = None) -> str:
    """The group rules in priority order with this card's values; the first
    group whose rule is met is the card's group."""
    body = []
    for g in GS.ORDER[:-1]:
        if only and g != only:
            continue
        tests, how = GROUP_TESTS[g]
        met = [bool(row[f"met:{g}.{t}"]) for t in tests]
        ok = any(met) if how == "any" else all(met)
        name = escape(GS.NAMES[g]) + (" <b>(this card's group)</b>" if row["rule_segment"] == g else "")
        detail = "<br>".join(f"{escape(_test_text(f'{g}.{t}', row, cfg))}: {_met(m)}" for t, m in zip(tests, met))
        body.append([name, escape(G.group_rule(g, cfg)), detail, "Qualifies" if ok else "Does not qualify"])
    return _table([("Group", "l"), ("Rule", "l"), ("This card", "l"), ("Result", "l")], body,
                  ["16%", "30%", "40%", "14%"])


def _step_ids(acc_row: pd.Series, cfg: dict) -> list[tuple[str, str, dict]]:
    """The steps that reach this card, plus the overlap line when it applies."""
    out = [(CV.step_id(k, s), k, d) for k, s, d in CV.steps(cfg) if bool(acc_row[f"t:{CV.step_id(k, s)}"])]
    if bool(acc_row[f"t:{CV.OVERLAP}"]) and abs(float(acc_row[f"v:{CV.OVERLAP}"])) >= 0.5:
        out.append((CV.OVERLAP, "re_engage", {"levers": [CV.CAMPAIGN]}))
    return out


def _share(cfg: dict, d: dict) -> float:
    return float(cfg["timing"][d["levers"][0]]["year1_share"])


def _for_customer(sid: str, row: pd.Series, a: pd.Series, cfg: dict) -> str:
    """What a strategy step means for this card, from its own data."""
    sm = cfg["levers"]["system_mode"]
    dt = sm["decrease_target"]
    most = cfg["levers"]["max_reduction_per_review"] * sm["reviews_in_year_one"]
    incentive = cfg["workbook"]["portfolio"]["incentive_per_responder"]
    seg = row["rule_segment"]
    cut = f"from {T.whole(row['limit_current'])} to about {T.whole(a['new_line'])}"
    if sid == "right_size:rising_risk":
        return (f"Limit lowered {cut}: towards the current balance ({T.whole(row['balance_current'])}) plus "
                f"{dt['deteriorating']['multiple'] - 1:.0%}, by at most {most:.0%} of the limit in the first year, "
                "checked every month. No spending or balance offers. They get a letter giving the specific reasons.")
    if sid in ("right_size:occasional", "right_size:relationship"):
        smaller = " A smaller trim than for other groups, because they are valuable overall." \
            if sid.endswith("relationship") else ""
        return (f"Limit trimmed {cut}: towards {dt[seg]['multiple']:g} times their highest monthly statement balance "
                f"({T.whole(row['peak_statement_balance_12m'])}), by at most {most:.0%} of the limit in the first "
                f"year.{smaller} They can still ask for an increase.")
    if sid in ("re_engage:campaign", "use_it_or_lose_it:invite"):
        wallet = ", with a prompt to add the card to their phone wallet" if sid.endswith("invite") else ""
        return (f'An offer such as "${incentive:,.0f} credit when you spend $500 in 90 days"{wallet}. About '
                f"{a['response']:.0%} of customers like this are expected to respond; the value allows for the "
                "contact cost, the credit paid to those who respond, and the spending and balance they add.")
    if sid == "use_it_or_lose_it:rightsize":
        return (f"Unused for {row['months_since_last_transaction']:.0f} months. After a 90-day warning with a "
                f"one-click \"keep my card\", a card still unused has its limit lowered {cut}. Using the card "
                "resets the clock.")
    if sid == "use_it_or_lose_it:close":
        return (f"Unused for {row['months_since_last_transaction']:.0f} months. After the invite and a 90-day "
                f"warning, a card still unused is closed, removing its {T.whole(row['limit_current'])} limit. No "
                "inactivity fee, ever.")
    if sid == "use_it_or_lose_it:non_reissue":
        return (f"The card expires within 12 months. It is not reissued automatically (a new card is free on "
                f"request), so the card lapses: its {T.whole(row['limit_current'])} limit goes and the reissue cost "
                f"of about {T.whole(row['reissue_cost_mean'])} is saved.")
    if sid == "stop_auto_increases:suppress":
        n = row["automatic_increases_12m"]
        return (f"This card received {n:.0f} automatic limit increase{'s' if n != 1 else ''} worth "
                f"{T.whole(row['automatic_increase_amount_12m'])} in the past year. Automatic increases stop; the "
                "customer can still ask, with the normal ability-to-pay check.")
    return ("This card gets both a limit trim and an offer to use it more. Valued together they are worth a little "
            "more or less than apart (fewer customers leave or respond), and this line is that difference.")


def _rules(d: dict, cfg: dict) -> str:
    tr = cfg["treatment"]
    lever = d["levers"][0]
    text = tr["reason_codes"][tr["reason_by_lever"][lever]]["notice"]
    if lever in ("line_decrease", "risk_based_decrease", "dormant_rightsizing"):
        text += f". {tr['fee_restriction_text']}"
    return text


def _when(d: dict, cfg: dict) -> str:
    tm = cfg["timing"][d["levers"][0]]
    return f"Starts {tm['starts']}; full value {tm['full_value']}; {tm['year1_share']:.0%} in year 1"


def _kpis(row: pd.Series, a: pd.Series, scn: str) -> None:
    T.kpis([
        ("Card profit today, 12 months", T.whole(row["card_profit"]), None, T.BURNT,
         "neg" if row["card_profit"] < 0 else ""),
        ("Unused credit", T.whole(row["ucl"]), f"limit {T.whole(row['limit_current'])}", T.NAVY),
        ("Recovered in year 1", T.whole(float(a["year1"]), plus=True), "first 12 months", T.BLUE),
        (f"Full yearly value, {scn.capitalize()}", T.whole(float(a["full"]), plus=True), "once everything is in place",
         T.ORANGE),
    ])


def _strategies_table(row: pd.Series, a: pd.Series, cfg: dict, scn: str) -> None:
    ids = _step_ids(a, cfg)
    if not ids:
        return
    body = []
    for sid, key, d in sorted(ids, key=lambda x: -float(a[f"v:{x[0]}"])):
        v = float(a[f"v:{sid}"])
        body.append([f"<b>{escape(label(cfg, key))}</b><br>{escape(STEP_LABELS[sid])}",
                     escape(_for_customer(sid, row, a, cfg)),
                     escape(_when(d, cfg)) if sid != CV.OVERLAP else "As the offer",
                     escape(_rules(d, cfg)) if sid != CV.OVERLAP else "",
                     _money(v), _money(v * _share(cfg, d))])
    body.append(["<b>All strategies for this customer</b>", "", "", "", _money(float(a["full"])),
                 _money(float(a["year1"]))])
    _title(f"The strategies for this customer, {scn.capitalize()}")
    T.html(_table([("Strategy", "l"), ("What changes for this customer", "l"), ("When the money comes in", "l"),
                   ("Rules we must follow", "l"), ("Worth a year for this customer", "r"), ("Year 1", "r")],
                  body, ["16%", "30%", "15%", "17%", "11%", "11%"], total=True))
    T.html('<div class="pi-note" style="margin-top:8px">Each value is that strategy step\'s effect on this card a '
           "year: the change in card profit plus the lower expected loss if the customer draws the credit down before "
           "defaulting. Expected values: they allow for the chance the customer responds, leaves or defaults. All "
           "four strategies count, including the unused-card actions that still need your decision.</div>")


# ------------------------------------------------------------ customer pop-up
@st.dialog("This customer's card", width="large")
def customer_dialog(acct: str, f: pd.DataFrame, acc: pd.DataFrame, cfg: dict, scn: str) -> None:
    row, a = f.loc[acct], acc.loc[acct]
    seg = row["rule_segment"]
    T.html(f'<div class="pi-card-title" style="font-size:20px">Customer {escape(str(row["customer"]))} &nbsp;·&nbsp; '
           f'account {escape(acct)}</div>')
    T.kpis([
        ("Group", GS.NAMES.get(seg, seg), None, T.NAVY),
        ("Credit limit", T.whole(row["limit_current"]), f"balance {T.whole(row['balance_current'])}", T.ORANGE),
        ("Unused credit", T.whole(row["ucl"]), "12-month average", T.BLUE),
        ("Card profit, 12 months", T.whole(row["card_profit"]), None, T.BURNT, "neg" if row["card_profit"] < 0 else ""),
    ])
    T.kpis([
        ("Chance of default, next year", f"{row['pd_used']:.1%}", None, T.NAVY),
        ("Months since last used", f"{row['months_since_last_transaction']:.0f}", None, T.ORANGE),
        ("Spend, 12 months", T.whole(row["spend_12m"]), None, T.BLUE),
        ("Unused-line cost a year", T.whole(row["total_unused_line_cost"]), None, T.BURNT),
    ])
    _title("Why this card was selected")
    T.html(_table([("Test", "l"), ("Result", "l")],
                  [[escape(text), _met(bool(row[f"met:{key}"]))] for key, text in G.selection_tests(cfg)],
                  ["80%", "20%"]))
    _title("Group rules, in priority order")
    T.html('<div class="pi-note" style="margin-top:4px">The first group whose rule is met is the card\'s group; cards '
           "that meet none are Other.</div>" + _group_rules(row, cfg))
    _title("What the unused credit costs a year")
    T.html(_table([("Cost", "l"), ("A year", "r")], [
        ["Capital held against the unused credit", _money(row["capital_cost_unused"], plus=False)],
        ["Liquidity held against it", _money(row["liquidity_cost"], plus=False)],
        ["Expected loss if it is drawn down before a default", _money(row["drawdown_el"], plus=False)],
        ["<b>Total unused-line cost</b>", f"<b>{_money(row['total_unused_line_cost'], plus=False)}</b>"],
    ], ["75%", "25%"]))
    if row["protected"]:
        T.html('<div class="pi-callout" style="margin-top:14px">This customer is protected (hardship or SCRA), so no '
               "strategy contacts them or changes their card.</div>")
    elif not _step_ids(a, cfg):
        T.html('<div class="pi-callout" style="margin-top:14px">None of the four strategies reaches this card in the '
               f"{scn.capitalize()} plan.</div>")
    else:
        _strategies_table(row, a, cfg, scn)
    T.html(f'<div class="pi-note" style="margin-top:14px">{escape(S.LABEL)}</div>')


# ------------------------------------------------------------ strategy pop-up
def _plan_steps(keys: list[str], cfg: dict) -> str:
    im = cfg["implementation"]
    ph = {p["name"]: p for p in im["phases"]}
    items = [(ph["Prepare"]["start"], f"Prepare: {ph['Prepare']['what']}.", ph["Prepare"]["end"])]
    for key in keys:
        for s in im["by_strategy"][key]:
            # no approval wording on screen (the user's request, Dec 2026)
            items.append((s["start"], f"{label(cfg, key)}: {s['step'].replace(' (if approved)', '')}.", s["end"]))
    items.append((im["decision_month"], f"Decide: {ph['Decide']['what']}.", im["decision_month"]))
    months = lambda a, b: f"Month {a}" if a == b else f"Months {a}–{b}"  # noqa: E731
    return ('<ol style="margin:8px 0 0 0;padding-left:22px;font-size:14px;line-height:22px">'
            + "".join(f"<li><b>{months(a, b)}:</b> {escape(text)}</li>" for a, text, b in sorted(items, key=lambda x: x[0]))
            + "</ol>")


def _example(row: pd.Series, a: pd.Series, scn: str, acted: bool) -> str:
    p = row["card_profit"]
    plan = (f" With the {scn.capitalize()} plan the strategies above are worth "
            f"<b>{T.whole(float(a['full']), plus=True)}</b> a year once in place, and "
            f"<b>{T.whole(float(a['year1']), plus=True)}</b> in the first 12 months." if acted else "")
    return (f"This card has a limit of <b>{T.whole(row['limit_current'])}</b> and a balance of "
            f"<b>{T.whole(row['balance_current'])}</b>, with about <b>{T.whole(row['ucl'])}</b> of the limit unused on "
            f"average. Holding that unused credit costs the bank <b>{T.whole(row['total_unused_line_cost'])}</b> a "
            f"year: <b>{T.whole(row['carrying_cost'])}</b> of capital and liquidity, and "
            f"<b>{T.whole(row['drawdown_el'])}</b> of expected loss if the customer draws it down before defaulting. "
            f"After every cost the card {'makes' if p >= 0 else 'loses'} <b>{T.whole(abs(p))}</b> a year.{plan}")


@st.dialog("Strategy", width="large")
def strategy_dialog(acct: str, f: pd.DataFrame, acc: pd.DataFrame, cfg: dict, scn: str, st_: dict) -> None:
    row, a = f.loc[acct], acc.loc[acct]
    seg = row["rule_segment"]
    story = {r["key"]: r for r in GS.rows(f, cfg, st_)}[seg]
    main = CV.main_strategy(acc.loc[[acct]], cfg).iloc[0]
    name = PROTECTED if row["protected"] else (label(cfg, main) if main else NO_ACTION)
    T.html(f'<div style="display:flex;align-items:center;gap:12px">{T.pill("recommendation")}'
           f'<b style="font-size:20px;color:{T.NAVY}">{escape(name)}</b></div>'
           f'<div class="pi-note" style="margin-top:6px">For customer {escape(str(row["customer"]))} in '
           f'{escape(GS.NAMES.get(seg, seg))}, {scn.capitalize()} plan.</div>')
    _kpis(row, a, scn)
    _title("The problem")
    _para(escape(story["why"]))
    _title("Who is in this group")
    _para(escape(story["who"]))
    if seg in GROUP_TESTS:
        T.html('<div class="pi-note" style="margin-top:8px">This customer against the group\'s rule:</div>'
               + _group_rules(row, cfg, only=seg))
    _title("What we change for this group")
    _para(escape(story["do"]))

    ids = _step_ids(a, cfg)
    if row["protected"]:
        _title("For this customer")
        _para("This customer is protected (hardship or SCRA), so no strategy contacts them or changes their card.")
    elif not ids:
        _title("For this customer")
        _para(f"None of the four strategies reaches this card in the {scn.capitalize()} plan. Each strategy reaches "
              "only part of a group (for example the cards with the most unused credit first, or a random share for "
              "an offer), and this card was not among them. Nothing is recovered from it.")
    else:
        _strategies_table(row, a, cfg, scn)
        _title("How to put it in place")
        keys = list(dict.fromkeys(k for _, k, _ in ids))
        T.html(_plan_steps([k for k in cfg["strategies"]["order"] if k in keys], cfg))
    _title("Example: this customer")
    _para(_example(row, a, scn, bool(ids) and not row["protected"]))
    _title(f"What happens to the whole group, {scn.capitalize()}")
    _para(escape(story["happens"]))
    T.html(f'<div class="pi-callout" style="margin-top:14px"><b>Watch-out:</b> {escape(WATCH[seg])}</div>')
