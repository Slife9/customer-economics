"""The six customer groups on Where the cost sits: the groups table, drawn as a
small st.components.v2 component so each group name is a link, and the
pop-up a click opens - the group in plain English for a reader with no
banking background: who they are, how a card gets into the group (the
selection tests, the group's rule, the order the groups are checked in),
what the words in the rule mean, a typical card, what the group costs and how
that is worked out (on a real card from the group, with its own numbers), why
it matters and what the strategies do.

Every figure comes from the dataset in use and the assumptions; the cost lines
are the engine's own per-card figures (engine/unused_lines/exposure.py:
capital = unused x CCF x risk weight x capital ratio x cost of equity;
liquidity = unused x LCR outflow x negative carry; drawdown = unused x chance
of default x loss if default x share drawn before default).
"""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from unused_lines_app.lib import customer_table as CT, group_story as GS, guide as G, results as R, state as S
from unused_lines_app.lib import theme as T

# A sentence a reader with no banking background can start from.
PLAIN = {"deteriorating": "Customers whose finances look like they are getting worse, but who still have a lot of "
                          "credit on their card that they are not using.",
         "relationship": "Customers who matter to the bank for more than their card: they also save, borrow or "
                         "bank with it in other ways.",
         "dormant": "Cards sitting in a drawer: nobody uses them, but the credit on them is still there.",
         "sock_drawer": "Cards that are used now and then, for small amounts.",
         "transactors": "Customers who use the card regularly and pay it off every month, using only a small part "
                        "of their limit.",
         "unassigned": "Cards that lose money and pass the selection tests, but fit none of the five groups above."}
# What each condition in a group's rule means, in plain words.
TERMS = {"deteriorating.pd": "The chance of default is the bank's estimate of how likely the customer is to stop "
                             "paying within the next 12 months. 4% means about 4 in every 100 customers like this "
                             "would stop paying.",
         "deteriorating.score_drop": "A credit score is the credit bureau's rating of how reliably someone repays. A "
                                     "fall of 40 points or more in 6 months is an early warning sign.",
         "relationship.noncard_profit": "What the bank earns a year from the customer's other accounts, such as "
                                        "savings, loans or a mortgage.",
         "relationship.deposits": "Money the customer keeps with the bank (investments are not in the data, so this "
                                  "counts deposits only).",
         "relationship.premium": "The bank's top customer tiers, who get a dedicated service.",
         "dormant.inactive": "No purchase and no cash withdrawal with the card.",
         "dormant.zero_balance": "Nothing owed on the card at any statement during the year.",
         "sock_drawer.active": "An active month is a month with at least one transaction on the card.",
         "sock_drawer.spend": "Everything bought with the card in the last 12 months.",
         "transactors.paid": "Paying in full means clearing the whole statement balance by the due date, so no "
                             "interest is charged. Months with nothing owed count too.",
         "transactors.peak": "The highest share of the limit shown on any statement in the year.",
         "transactors.spend": "Everything bought with the card in the last 12 months."}
# The figures that describe a typical card in each group (column, label, format).
TYPICAL = {"deteriorating": ("pd_used", "Chance of default, next year", "pct"),
           "relationship": ("noncard_profit", "Profit from other products a year", "usd"),
           "dormant": ("months_since_last_transaction", "Months since last used", "n"),
           "sock_drawer": ("active_months_12m", "Active months a year", "n"),
           "transactors": ("peak_statement_utilisation_12m", "Busiest month, share of limit used", "pct"),
           "unassigned": ("pd_used", "Chance of default, next year", "pct")}


# ------------------------------------------------------------ the groups table
ROW_PX, HEAD_PX = 38, 37
CSS = T.scale_px(f"""
.gt {{ font-family: {T.FONT}; color: {T.INK}; background: #fff; border: 1px solid {T.LINE}; border-radius: 6px;
  overflow: hidden; }}
.gt-row {{ display: grid; grid-template-columns: 64px 335px 126px 110px minmax(0, 1fr); align-items: center;
  height: {ROW_PX}px; border-bottom: 1px solid {T.LINE}; font-size: 14px; box-sizing: border-box; }}
.gt-row:last-child {{ border-bottom: 0; }}
.gt-row > div {{ padding: 0 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.gt-head {{ height: {HEAD_PX}px; background: {T.TINT}; color: {T.NAVY}; font-size: 12px; font-weight: 700; }}
.gt .c {{ text-align: center; }}
.gt .r {{ text-align: right; }}
.gt a {{ color: {T.NAVY}; font-weight: 700; text-decoration: underline; text-decoration-color: {T.BLUE_LIGHT};
  text-underline-offset: 3px; cursor: pointer; }}
.gt a:hover {{ color: {T.ORANGE}; text-decoration-color: {T.ORANGE}; }}
""")
JS = """
export default function (component) {
  const { data, setTriggerValue, parentElement } = component;
  let root = parentElement.querySelector('.gt');
  if (!root) {
    root = document.createElement('div');
    root.className = 'gt';
    parentElement.appendChild(root);
  }
  root.onclick = (e) => {
    const a = e.target.closest('a[data-g]');
    if (!a) return;
    e.preventDefault();
    setTriggerValue('open', a.dataset.g);
  };
  root.innerHTML = data.html;
}
"""
_TABLE = st.components.v2.component("pi_unused_groups", css=CSS, js=JS)


def table(gt: pd.DataFrame, cfg: dict) -> str | None:
    """The groups with their cards, share and rule; returns the group key a
    click opened on the run it triggered, else None."""
    rows = ['<div class="gt-row gt-head"><div class="c">#</div><div>Group</div><div class="r">Cards</div>'
            '<div class="r">Share</div><div>Rule a card must meet</div></div>']
    for i, k in enumerate(cfg["segments"]["order"], 1):
        rule = G.group_rule(k, cfg)
        rows.append(f'<div class="gt-row"><div class="c">{i}</div><div><a href="#" data-g="{k}" title="What this group '
                    f'is, how cards get into it and what it costs">{escape(S.seg_label(k))}</a></div>'
                    f'<div class="r">{int(gt.loc[k, "cards"]):,}</div><div class="r">{gt.loc[k, "share"]:.0%}</div>'
                    f'<div title="{escape(rule)}">{escape(rule)}</div></div>')
    height = T.fs(HEAD_PX) + T.fs(ROW_PX) * len(cfg["segments"]["order"]) + 2
    result = _TABLE(key="groups_table", data={"html": "".join(rows)}, height=height, on_open_change=lambda: None)
    return result.get("open") if result is not None else None


# ------------------------------------------------------------ the pop-up
def _title(text: str) -> None:
    T.html(f'<div class="pi-card-title" style="margin-top:18px">{escape(text)}</div>')


def _para(markup: str) -> None:
    T.html(f'<div style="font-size:14px;line-height:22px;color:{T.INK};margin-top:6px">{markup}</div>')


def _fmt(v: float, kind: str) -> str:
    return f"{v:.0%}" if kind == "pct" else T.whole(v) if kind == "usd" else f"{v:.0f}"


def _rule_counts(f: pd.DataFrame, key: str) -> tuple[list[tuple[str, int]], int, int]:
    """Each condition and how many selected cards meet it; how many meet the
    whole rule; how many of those an earlier group took first."""
    sc = f[f["screened"]]
    tests, how = CT.GROUP_TESTS[key]
    met = [sc[f"met:{key}.{t}"].astype(bool) for t in tests]
    rule = pd.concat(met, axis=1).any(axis=1) if how == "any" else pd.concat(met, axis=1).all(axis=1)
    order = list(GS.ORDER)
    earlier = sc["rule_segment"].map(lambda g: order.index(g) < order.index(key) if g in order else False)
    return [(t, int(m.sum())) for t, m in zip(tests, met)], int(rule.sum()), int((rule & earlier).sum())


def _condition(key: str, cfg: dict) -> str:
    """One condition of a group's rule, with its threshold."""
    r = cfg["segments"]["rules"]
    d, rel, dor, so, tr = r["deteriorating"], r["relationship"], r["dormant"], r["sock_drawer"], r["transactors"]
    return {"deteriorating.pd": f"Chance of default in the next year {d['pd_annual_min']:.0%} or more",
            "deteriorating.score_drop": f"Credit score down {d['score_drop_6m_min']:.0f}+ points in 6 months",
            "relationship.noncard_profit": f"Other products earn ${rel['noncard_profit_min_usd']:,.0f}+ a year",
            "relationship.deposits": f"Deposits of ${rel['deposits_plus_investments_min_usd']:,.0f}+",
            "relationship.premium": " or ".join(rel["premium_segments"]) + " client",
            "dormant.inactive": f"No transaction for {dor['inactive_months_min']:.0f}+ months",
            "dormant.zero_balance": "No balance all year",
            "sock_drawer.active": f"Active {so['active_months_max']:.0f} months a year or less",
            "sock_drawer.spend": f"Spend under ${so['spend_max_usd']:,.0f} a year",
            "transactors.paid": f"Pay in full {tr['paid_in_full_months_min']:.0f}+ months of 12",
            "transactors.peak": f"Busiest month under {tr['peak_utilisation_max']:.0%} of the limit",
            "transactors.spend": f"Spend ${tr['spend_min_usd']:,.0f}+ a year"}[key]


def _typical_card(g: pd.DataFrame) -> pd.Series:
    """A real card from the group: the one with the middle amount of unused credit."""
    s = g.sort_values("ucl")
    return s.iloc[len(s) // 2]


def _cost_rows(t: pd.Series, cfg: dict) -> list[list[str]]:
    cap, liq = cfg["capital"], cfg["liquidity"]
    u = T.whole(t["ucl"])
    return [
        ["<b>Capital</b>: money the bank must set aside in case the credit is used",
         f"{u} unused × {cap['ccf_unused_card_lines']:.0%} counted as if lent × {t['rw']:.0%} risk weight × "
         f"{cap['capital_ratio']:.1%} capital ratio × {cap['cost_of_equity']:.0%} cost of that capital",
         T.cents(t["capital_cost_unused"])],
        ["<b>Liquidity</b>: cash the bank keeps ready in case the customer draws on the credit",
         f"{u} unused × {liq['lcr_outflow_unused_card_lines']:.0%} kept as cash-like assets × "
         f"{liq['negative_carry']:.2%} they cost to hold", T.cents(t["liquidity_cost"])],
        ["<b>Drawdown risk</b>: the loss expected if the customer uses the credit and then stops paying",
         f"{u} unused × {t['pd_used']:.1%} chance of default × {t['lgd']:.0%} lost if they default × "
         f"{t['leq']:.0%} of the unused credit drawn before default", T.cents(t["drawdown_el"])],
        ["<b>Total cost a year</b>", "", f"<b>{T.cents(t['total_unused_line_cost'])}</b>"],
    ]


@st.dialog("Customer group", width="large")
def dialog(key: str, f: pd.DataFrame, cfg: dict, st_: dict) -> None:
    sc = f[f["screened"]]
    g = sc[sc["rule_segment"] == key]
    n, total = len(g), len(sc)
    story = {r["key"]: r for r in GS.rows(f, cfg, st_)}[key]
    text, bg, fg = GS.BADGES[key]
    T.html(f'<div style="display:flex;align-items:center;gap:12px"><b style="font-size:22px;color:{T.NAVY}">'
           f'{escape(S.seg_label(key))}</b><span class="pi-gbadge" style="background:{bg};color:{fg}">'
           f'{escape(text)}</span></div><div class="pi-note" style="margin-top:6px">{n:,} cards, {n / max(total, 1):.0%} '
           f"of the {total:,} cards selected. {escape(S.DATASET_NAMES[S.dataset()])}.</div>")

    _title("Who they are, in plain English")
    _para(f"<b>{escape(PLAIN[key])}</b> {escape(story['who'])}")

    _title("How a card gets into this group")
    funnel = R.funnel(f, cfg)
    n = G.tests_word(cfg)
    _para(f"<b>Step 1. It passes the {n} selection tests.</b> Every card in any group first passes all {n}. They "
          f"pick out the open cards that lose money and have a lot of unused credit: of "
          f"{R.problem(f)['open']:,} open cards, {total:,} pass.")
    T.html(CT._table([("Test", "l"), ("Cards still in after this test", "r")],
                     [[escape(t), f"{c:,}"] for t, c in funnel], ["78%", "22%"]))
    if key in CT.GROUP_TESTS:
        conds, meets, taken = _rule_counts(f, key)
        how = "any one" if CT.GROUP_TESTS[key][1] == "any" else "all"
        _para(f"<b>Step 2. It meets this group's rule.</b> {escape(G.group_rule(key, cfg))}. A card needs {how} of "
              "these:")
        T.html(CT._table([("Condition", "l"), ("What it means", "l"), ("Selected cards that meet it", "r")],
                         [[escape(_condition(f"{key}.{t}", cfg)),
                           escape(TERMS[f"{key}.{t}"]), f"{c:,}"] for t, c in conds], ["28%", "54%", "18%"]))
        before = ", ".join(escape(S.seg_label(k).lower()) for k in GS.ORDER[:GS.ORDER.index(key)])
        _para(f"<b>Step 3. No earlier group took it first.</b> The groups are checked in order and a card goes into "
              f"the first one whose rule it meets"
              + (f" ({before} come before this group)" if before else " (this group is checked first)")
              + f". {meets:,} selected cards meet this rule"
              + (f"; {taken:,} of them were already placed in an earlier group, so {n:,} are in this one."
                 if taken else f", and all {n:,} are in this group."))
        _para(f"<b>In practice:</b> {escape(R.qualify(f, key, cfg))}")
    else:
        _para(f"<b>Step 2. It fits none of the five groups.</b> {escape(G.group_rule(key, cfg))}. "
              f"{escape(R.qualify(f, key, cfg))}")

    if n:
        t = _typical_card(g)
        col, lab, kind = TYPICAL[key]
        _title("A typical card in this group")
        T.html('<div class="pi-note" style="margin-top:4px">Middle values across the group\'s cards (half are above, '
               "half below).</div>")
        T.kpis([("Credit limit", T.whole(g["limit_current"].median()), None, T.NAVY),
                ("Unused credit", T.whole(g["ucl"].median()), "12-month average", T.BLUE),
                ("Spend in the last 12 months", T.whole(g["spend_12m"].median()), None, T.ORANGE),
                (lab, _fmt(g[col].median(), kind), None, T.GREY)])

        _title("What this group costs the bank, and how it is worked out")
        _para("Unused credit is the part of a card's limit the customer is not using. Even unused, it costs the bank "
              "money in three ways: capital set aside, cash kept ready, and the risk that the customer uses it just "
              "before they stop paying.")
        T.html(CT._table([("Cost a year", "l"), ("This group", "r"), ("Per card, on average", "r")], [
            ["Capital set aside", T.whole(g["capital_cost_unused"].sum()), T.cents(g["capital_cost_unused"].mean())],
            ["Cash kept ready (liquidity)", T.whole(g["liquidity_cost"].sum()), T.cents(g["liquidity_cost"].mean())],
            ["Drawdown risk (expected loss)", T.whole(g["drawdown_el"].sum()), T.cents(g["drawdown_el"].mean())],
            ["<b>Total cost of the unused credit</b>", f"<b>{T.whole(g['total_unused_line_cost'].sum())}</b>",
             f"<b>{T.cents(g['total_unused_line_cost'].mean())}</b>"],
            ["Card profit after every cost", CT._money(g["card_profit"].sum(), plus=False),
             CT._money(g["card_profit"].mean(), plus=False)],
        ], ["52%", "24%", "24%"]))
        _para(f"<b>Worked out on a real card from this group</b> (the one with the middle amount of unused credit: a "
              f"{T.whole(t['limit_current'])} limit with {T.whole(t['ucl'])} unused on average):")
        T.html(CT._table([("Cost", "l"), ("How it is worked out", "l"), ("A year", "r")], _cost_rows(t, cfg),
                         ["30%", "56%", "14%"]))
        _para("The capital and cash rules assume the March 2026 Basel III endgame proposal is adopted. The chance of "
              "default and the loss if they default are the bank's own estimates for each card; the share drawn "
              f"before default is the same for every card in a group ({t['leq']:.0%} here).")

    _title("Why this group matters")
    _para(escape(story["why"]))
    _title("What the strategies do for this group")
    _para(escape(story["do"]) + (f" <b>What happens:</b> {escape(story['happens'])}" if story["happens"] else ""))
    T.html(f'<div class="pi-note" style="margin-top:14px">{escape(S.LABEL)}</div>')
