"""Safeguards and evidence: the design mock-up's fourth page - how customers
are protected, where fairness needs a review, and the evidence behind one
account."""
import sys
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, guide as G, results as R  # noqa: E402
from engine.unused_lines import segments as SG, exposure as X, strategies as ST  # noqa: E402
from engine.governance import fairness as FAIR  # noqa: E402  (read only: the system's four-fifths threshold)

S.header("Safeguards and evidence", "How customers are protected, where fairness needs a review, and the evidence "
         "behind one account.", legend="below")
cfg = S.cfg()
f = S.frame()
stv = S.stress("base")
fa = S.fairness()
fs = fa["summary"]["module_decreases_and_closures"]
tr = S.treatment()
st_ = S.run("base")["strategies"]
defs = cfg["strategies"]["definitions"]

# 1. headline sentence
fail = (f" Cuts and closures fail the four-fifths test in <b>{fs['groups_failing']} of {fs['groups_tested']} areas</b> "
        f"({fs['groups_insufficient']} too small to test)." if fs["groups_failing"] else
        f" Cuts and closures pass the four-fifths test in all <b>{fs['groups_tested']} areas</b> tested "
        f"({fs['groups_insufficient']} too small to test).")
T.headline("Every action carries a recorded reason, cuts are gradual and reversible on request, protected customers "
           "are never touched, and a fair-lending review comes before any customer is contacted." + fail)

# 2. status tiles
T.tiles([R.fairness_tile(fa), R.robustness_tile(stv), R.rules_tile()])

# 3. customer safeguards
guards = "".join(f"<div><b>{escape(a)}:</b> {escape(b)}.</div>" for a, b in G.safeguards(cfg))
T.html(f'<div class="pi-box"><div class="pi-card-title big">Customer safeguards</div>'
       f'<div class="pi-guards">{guards}</div></div>')

# 4. fairness by area
d = fa["module_decreases_and_closures"]
tested = d[d["status"] != "insufficient sample"].sort_values("ratio_to_population")
t = tested.head(15)
line = FAIR.FOUR_FIFTHS_THRESHOLD
top = max(1.0, float(t["ratio_to_population"].max()) if len(t) else 1.0)
rows = "".join(
    f'<div class="lab">{escape(str(r.group))}</div><div class="plot"><div class="bar" style="width:'
    f'{r.ratio_to_population / top * 100:.2f}%;background:{T.BURNT if r.status == "fail" else T.NAVY}"></div>'
    f'<div class="line" style="left:{line / top * 100:.2f}%"></div></div><div class="val" style="color:'
    f'{T.BURNT if r.status == "fail" else T.NAVY}">{r.ratio_to_population:.2f} '
    f'{"Fails" if r.status == "fail" else "Passes"}</div>' for r in t.itertuples())
axis = "".join(f'<span style="left:{v / top * 100:.2f}%{";color:" + T.BROWN + ";font-weight:700" if v == line else ""}">'
               f'{label}</span>' for v, label in [(0, "0"), (0.5, "0.5"), (line, f"{line:g} four-fifths line"),
                                                  (1.0, "1.0")])
T.html(f'<div class="pi-box">{T.card_head(f"Fairness: the {len(t)} areas with the lowest selection rate for cuts and closures", "diagnostic", f"Of {len(tested)} areas tested; below the {line:g} line fails the four-fifths test")}'
       f'<div class="pi-fair">{rows}<div></div><div class="ax">{axis}</div><div></div></div>'
       f'<div class="pi-note" style="margin-top:20px">Selection rate for cuts and closures relative to the comparison '
       "rate, by metro area (geography only, as in the system’s fairness module). Areas with fewer than "
       f"{fa['min_selected_per_group']} cards selected are too small to test. A test by geography alone is a warning "
       "sign, not proof; the fair-lending review should decide the method.</div></div>")

# ---------------------------------------------------- customer evidence
T.section("Customer evidence", "One account from the selected group, with the recommendation and how its cost is "
          "calculated")
num_name = {d_["number"]: d_["name"] for d_ in defs.values()}
DECREASES = ("line_decrease", "risk_based_decrease", "dormant_rightsizing", "transactor_rightsizing")


def examples(seg: str) -> dict:
    """Typical (nearest the group's median card profit), borderline (card
    profit nearest $0), limit-cut and warning examples of a group."""
    g = f[f["screened"] & (f["rule_segment"] == seg)]
    if not len(g):
        return {}
    out = {"Typical": (g["card_profit"] - g["card_profit"].median()).abs().idxmin(),
           "Borderline": g["card_profit"].abs().idxmin()}
    cut = tr[(tr["segment"] == seg) & tr["line_action"].eq("decrease")]
    if len(cut):
        out["Limit cut"] = cut["cut"].idxmax()
    w = tr[(tr["segment"] == seg) & tr["warning_required"]]
    if len(w):
        out["90-day warning"] = w.index[0]
    return out


def recommendation(a: pd.Series, t_: pd.Series | None):
    """(strategies as (number, name, status), rows as (field, value)), or a
    sentence when there is no action."""
    if a.get("protected", False):
        return (f"No action: protected customer ({a['suppression_reason']}). Protected customers are excluded from "
                "every action.")
    if t_ is None:
        return "No action: outside scope. The card does not lose money with a large unused line."
    levers = [] if t_["recommended_levers"] == "none" else t_["recommended_levers"].split("; ")
    if not levers:
        return "No action this time: the card is in scope but not selected in the Base plan."
    rb, rc = cfg["treatment"]["reason_by_lever"], cfg["treatment"]["reason_codes"]
    heads, rows = {}, []
    for lv in levers:
        key = ST.strategy_of(cfg, lv, a["rule_segment"])
        status = (ST.step_status(cfg, defs[key[0]], next(s for s in defs[key[0]]["steps"] if s["key"] == key[1]))
                  if key else "")
        if key:
            heads.setdefault(defs[key[0]]["number"], status)
        if lv in DECREASES:
            what = f"Reduce the limit from {S.usd(a['limit_current'])} to {S.usd(t_['new_line'])}"
        elif lv == "dormant_closure":
            what = "Close the card if it stays unused after the invite and the warning"
        elif lv == "engagement_campaign":
            what = "Invite: reactivation offer" if a["rule_segment"] == "dormant" else "Engagement offer"
        elif lv == "suppress_automatic_increases":
            what = "Stop automatic limit increases"
        else:
            what = "Do not reissue the card when it expires"
        code = rb[lv]
        rows.append(("Action", f"{what} ({ST.STATUS_LABELS[status].lower()})" if status else what))
        rows.append(("Reason code", f"{code} ({G.REASON_PLAIN[code]})"))
        rows.append(("Notice required", "Adverse-action notice within 30 days" if rc[code]["adverse_action_notice"]
                     else "No adverse-action notice"))
    if t_["warning_required"]:
        rows.append(("90-day warning", f"Required before any change: {cfg['warning']['notice_days']} days' notice with "
                                       "a choice (keep using the card, keep a lower limit, or close it); never a fee. "
                                       "Not yet sent."))
    if t_["fee_restriction_45_days"]:
        rows.append(("After the cut", "No over-limit fee or penalty rate based on the lower limit for "
                                      f"{cfg['treatment']['fee_restriction_days_after_decrease']} days"))
    return [(n, num_name[n], s) for n, s in sorted(heads.items())], rows


segs = [k for k in cfg["segments"]["order"] if (f["screened"] & (f["rule_segment"] == k)).any()]
with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
    with st.container(width=T.fs(279)):
        seg = st.selectbox("Group (cards in scope)", segs + ["not screened"],
                           format_func=lambda k: "Not in scope" if k == "not screened" else S.seg_label(k))
    ex = examples(seg) if seg != "not screened" else {}
    options = list(ex) + ["Choose an account"]
    with st.container(key="pick_ex", width="content"):
        pick = st.segmented_control("Example", options, default=options[0], key=f"pickw_{seg}") or options[0]
    if pick == "Choose an account":
        pool = f.index[f["screened"] & (f["rule_segment"] == seg)] if seg != "not screened" else f.index[~f["screened"]]
        with st.container(width=T.fs(300)):
            acct = st.selectbox("Account (masked ID)", list(pool[:2000]))
    else:
        acct = ex[pick]
a = f.loc[acct]
t_ = tr.loc[acct] if acct in tr.index else None
group = S.seg_label(a["rule_segment"]) + ("" if a["screened"] else " (rule group only, not in scope)")
about = f"{group}, {pick.lower()} example" if pick != "Choose an account" else group

rec = recommendation(a, t_)
if isinstance(rec, str):
    left = f'<p style="font-size:15px;color:{T.INK};margin:16px 0 0">{escape(rec)}</p>'
else:
    heads, rows = rec
    left = "".join(f'<div class="pi-card-head" style="margin-top:16px"><span class="pi-card-title" style="font-size:15px">'
                   f'{n}. {escape(name)}</span>{T.status_pill(s, ST.STATUS_LABELS[s]) if s else ""}</div>'
                   for n, name, s in heads)
    left += '<div style="margin-top:14px">' + T.table_html([("", "l"), ("Recommendation", "l")], [list(r) for r in rows],
                                                          widths=["170px", "auto"], wrap=True) + "</div>"
facts = T.kpi_html([
    ("Unused credit today", S.usd(a["now_ucl"]), f"Of a {S.usd(a['limit_current'])} limit", T.BLUE),
    ("Annual cost of the unused line", T.cents(a["total_unused_line_cost"]),
     f"{T.cents(a['carrying_cost'])} to hold + {T.cents(a['drawdown_el'])} expected drawdown loss (12-month average)",
     T.ORANGE)])

cap, liq = cfg["capital"], cfg["liquidity"]
basis = {"midpoint": "average of the statement and after-payment balance", "after_payment": "after the month's payment"}[
    cfg["balance_basis"]["cost"]]
lgd = a["lgd"] if pd.notna(a["lgd"]) else cfg["workbook"]["portfolio"]["lgd"]
trace = [
    ("Unused credit (12-month average)", f"Limit − balance ({basis}) = {S.usd(a['ucl'])}"),
    ("Risk-weighted assets on the unused credit", f"{cap['ccf_unused_card_lines']:.0%} × {S.usd(a['ucl'])} × "
     f"{a['rw']:.0%} = {S.usd(a['rwa_unused'])}"),
    ("Capital cost", f"× {cap['capital_ratio']:.1%} capital × {cap['cost_of_equity']:.0%} cost of equity = "
     f"{T.cents(a['capital_cost_unused'])}"),
    ("Liquidity cost", f"{S.usd(a['ucl'])} × {liq['lcr_outflow_unused_card_lines'] if a['hqla'] else 0:.0%} × "
     f"{liq['negative_carry']:.2%} = {T.cents(a['liquidity_cost'])}"),
    ("Cost to hold", f"Capital cost + liquidity cost = {T.cents(a['carrying_cost'])}"),
    ("Chance of default in a year", "The account’s own" + (" (its group’s average: none on file)"
                                                           if a["pd_imputed"] else "") + f": {a['pd_used']:.2%}"),
    ("Loss if default", f"The account’s own (portfolio average if missing): {lgd:.0%}"),
    ("Share of the line drawn before default", ("The reference model’s estimate for the group"
                                                if "workbook" in a["leq_source"] else "The account’s measured behaviour")
     + f": {a['leq']:.0%}"),
]
T.html(f'<div class="pi-box"><div class="pi-card-head"><span class="pi-card-title big">Account {escape(str(acct))}'
       f'</span><span style="font-size:14px;color:{T.MUTED}">{escape(about)}</span>{T.pill("measured")}</div>'
       f'<div style="display:grid;grid-template-columns:minmax(0,751fr) minmax(0,537fr);gap:21px;align-items:start">'
       f'<div>{left}</div><div style="margin-top:16px">{facts}</div></div>'
       f'<div class="pi-card-title" style="font-size:15px;margin:24px 0 14px">Full calculation trace</div>'
       + T.table_html([("Item", "l"), ("How it is calculated", "l")], [list(r) for r in trace], first="plain",
                      widths=["506px", "auto"], wrap=True) + "</div>")

# details
with st.expander("Selection tests and group rules, met or not"):
    sc_rows = [(text, "✅" if bool(a[f"met:{k}"]) else "❌") for k, text in G.selection_tests(cfg)]
    st.dataframe(pd.DataFrame(sc_rows, columns=["Selection test", "Met"]), width="stretch", hide_index=True)
    rt = SG.rule_trace(f.loc[[acct]], cfg)
    rows_ = []
    for k, (val, thr, met) in rt.items():
        seg_key = k.split(".")[0]
        v = val.iloc[0]
        rows_.append({"Group": S.seg_label(seg_key), "This account": v if isinstance(v, str) else (
            "n/a" if pd.isna(v) else f"{float(v):,.4g}"), "Threshold": "" if (isinstance(thr, float) and np.isnan(thr))
            else f"{thr:,.4g}", "Met": "✅" if bool(met.iloc[0]) else "❌"}
                     | ({"Rule": SG.RULE_LABELS[k].format(**cfg["segments"]["rules"][seg_key])} if S.analyst() else {}))
    st.dataframe(pd.DataFrame(rows_), width="stretch", hide_index=True)
    S.cap(f"Group rule: {G.group_rule(a['rule_segment'], cfg)}. A card joins the first group whose rule it meets.")
with st.expander("Risk weight: the payment record, month by month"):
    m = S.monthly_for(S.dataset(), acct)
    if len(m):
        zero = m["Statement Balance"] <= 0.005
        paid = m["Paid In Full Indicator"].astype(bool) & ~zero
        promo = (m["Promotional Balance"] > 0) | (m["Plan Balance"] > 0)
        m["Result"] = np.where(promo, "not paid in full: plan or promotional balance",
                               np.where(zero, "nothing due", np.where(paid, "paid in full", "not paid in full")))
        st.dataframe(m[["Cycle Month", "Credit Limit", "Statement Balance", "Payment Made", "Ending Balance", "Result"]],
                     width="stretch", hide_index=True)
    S.md(f"**Result:** {X.RW_BASIS_LABELS.get(a['rw_basis'], a['rw_basis'])} → **{a['rw']:.0%}** risk weight. "
         f"Expected drawdown loss {T.cents(a['drawdown_el'])} a year; card profit {S.signed(a['card_profit'])} a year.")
with st.expander("Rules that apply"):
    st.dataframe(pd.DataFrame(G.RULES, columns=["Action", "Requirement", "Reference"]), width="stretch",
                 hide_index=True)
    S.cap(G.COMPLIANCE_NOTE)
with st.expander("The main risks and how we manage them"):
    s2 = st_["strategies"]["re_engage"]["headline_value"]
    st.dataframe(pd.DataFrame(G.risks(R.fairness_text(fa), R.signed_short(s2)),
                              columns=["Risk", "Why it matters", "How it is managed"]), width="stretch", hide_index=True)
with st.expander("Pending corrections that may move the figures"):
    fixed = float(f.loc[f["screened"], "fixed_cost_engine"].mean()) if f["screened"].any() else 0.0
    st.dataframe(pd.DataFrame(G.pending_corrections(cfg, fixed), columns=["Correction", "In the system", "What may still change"]),
                 width="stretch", hide_index=True)
with st.expander("Notices by reason"):
    nt = R.notices(tr, cfg)
    st.dataframe(pd.DataFrame({"Reason": nt["code"].map(G.REASON_PLAIN), "Actions": nt["actions"].map(lambda v: f"{v:,}"),
                               "Adverse-action notice": nt["adverse_action_notice"].map({True: "required",
                                                                                         False: "not required"})}),
                 width="stretch", hide_index=True)
    S.cap(f"{cfg['treatment']['fee_restriction_text']}. Never an inactivity fee; the 90-day warning is never a fee.")
with st.expander("Fairness by area, every area"):
    st.dataframe(pd.DataFrame({"Area": d["group"], "Cards": d["n"].map(lambda v: f"{v:,}"),
                               "Selected": d["selected"].map(lambda v: f"{v:,}"), "Result": d["status"]}),
                 width="stretch", hide_index=True)
    S.cap(f"{fa['proxy_method']}. The system's test flags an area selected less often than the comparison rate; for "
          "cuts and closures the usual concern is an area selected more often, so the fair-lending review should decide "
          "the method. Only the module's own cuts and closures are tested.")
if S.analyst():
    with st.expander("Analyst: notice rules by reason code, fairness detail"):
        st.dataframe(nt, width="stretch", hide_index=True)
        st.dataframe(d, width="stretch", hide_index=True)
    reviews = st.session_state.setdefault("reviews", {})
    with st.expander("Analyst: review notes, other worklists, downloads", expanded=False):
        r1, r2 = st.columns([2, 3])
        prev = reviews.get(acct, {})
        for k, v in [(f"review_{acct}", prev.get("review")), (f"note_{acct}", prev.get("note", ""))]:
            if k not in st.session_state and v is not None:
                st.session_state[k] = v
        choice = r1.radio("Your review of this recommendation", ["Agree", "Disagree", "Need more information"],
                          horizontal=True, key=f"review_{acct}", index=None)
        note = r2.text_input("Note (optional)", key=f"note_{acct}")
        if choice:
            reviews[acct] = {"review": choice, "note": note}
        if t_ is not None:
            S.md(f"- Other worklists: {t_['review_together'] or 'none of L1, L3, L5'}\n- Pilot cell: {t_['pilot_cell']}\n"
                 f"- Compliance flags: {t_['compliance_flags'] or 'none'}\n- Levers: {t_['recommended_levers']}")
        lines = rec[1] if not isinstance(rec, str) else [("Recommendation", rec)]
        text = "\n".join(["# Review notes (not an approval record)", "", f"Account {acct}", ""]
                         + [f"- {k}: {v}" for k, v in lines]
                         + [f"- Review: {reviews.get(acct, {}).get('review', 'not reviewed')}", "", S.LABEL])
        st.download_button("Download review notes for this account", text.encode("utf-8"),
                           file_name=f"review_notes_{acct}.md", mime="text/markdown")
