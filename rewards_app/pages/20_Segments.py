"""Segments: the design mock-up's third page."""
import sys
from html import escape
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T  # noqa: E402

S.require()
t = S.frame()
th = S.cfg()["thresholds"]
T.heading("Segments", "Which customers lose money on rewards, and why.")

# ---------------------------------------------------- screen funnel
elig = t["open_at_last"] & ~t["charged_off"] & (t["tenure_months"] >= th["screen_min_tenure_months"])
loss = elig & (t["fully_loaded_profit"] < th["screen_max_fully_loaded_profit_usd"])
N = len(t)
steps = [("Card accounts", N, T.BLUE_LIGHT, T.INK),
         (f"Open, not charged off, open {th['screen_min_tenure_months']:g} months or more", int(elig.sum()), T.BLUE, "#fff"),
         ("…losing money after all costs", int(loss.sum()), T.NAVY, "#fff"),
         (f"…and reward cost at least {th['screen_min_reward_cost_share_of_revenue']:.0%} of revenue",
          int(t["screened"].sum()), T.ORANGE, T.INK)]
funnel = "".join(
    f'<div class="lab">{escape(lab)}</div><div><div class="bar" style="width:{max(v / max(N, 1) * 100, 8):.1f}%;'
    f'background:{c};color:{ink}"><b>{v:,}</b><span>{v / max(N, 1):.0%} of card accounts</span></div></div>'
    for lab, v, c, ink in steps)
T.html('<div class="pi-box">' + T.card_head("Who gets in: the screen", "measured").replace(
    'class="pi-card-title"', 'class="pi-card-title" style="font-size:20px"')
       + f'<div class="pi-funnel">{funnel}</div><div class="pi-note" style="margin-top:22px">Profit and reward cost '
         "include any sign-up bonus earned in the trailing 12 months, as the reward model does. The Customer "
         "Economics engine's net economic profit leaves this cost out, so the two systems' figures differ by "
         "design.</div></div>")

# ---------------------------------------------------- mix
s = t[t["screened"]]
n = len(s)
order = S.seg_order(s)
lab = S.seg_label
mix = s["segment"].value_counts()
seg_loss = s.groupby("segment")["fully_loaded_profit"].sum()
T.section("Segment mix")
c1, c2 = st.columns(2, gap="small")
with T.card("mix", c1):
    T.html(T.card_head("Unprofitable reward accounts by segment", "measured", f"Accounts and share of the {n:,}")
           + T.bars_html([(lab(k), mix.get(k, 0), f"<b>{mix.get(k, 0):,}</b> {mix.get(k, 0) / max(n, 1):.0%}",
                           T.SEGMENT_COLOURS[k]) for k in order]))
with T.card("loss", c2):
    T.html(T.card_head("Annual card loss by segment", "measured", "A year")
           + T.bars_html([(lab(k), seg_loss.get(k, 0), f"<b>{T.short(seg_loss.get(k, 0))}</b>", T.SEGMENT_COLOURS[k])
                          for k in order]))

# ---------------------------------------------------- profiles
T.section("Segment profiles", "Per account, trailing 12 months")
prof = {}
for k in order:
    g = s[s["segment"] == k]
    spend = g["spend"].sum()
    prof[k] = {"accounts": len(g), "spend": g["spend"].mean() if len(g) else float("nan"),
               "ic": g["ic_tx"].sum() / spend if spend else float("nan"),
               "earn": g["points_value"].sum() / spend if spend else float("nan")}
# The gap between the two rates as shown (rounded), so each row adds up on screen.
pts = lambda p: ("" if T.is_na(p["earn"]) or T.is_na(p["ic"])
                 else f"{round(p['earn'] * 100, 2) - round(p['ic'] * 100, 2):+.2f} pts")
T.html(T.table_html([("Segment", "l"), ("Accounts", "r"), ("Annual spend", "r"), ("Interchange rate", "r"),
                     ("Reward earn rate", "r"), ("Reward cost vs. interchange", "r")],
                    [[lab(k), f"{p['accounts']:,}", "" if T.is_na(p["spend"]) else T.whole(p["spend"]),
                      T.pct(p["ic"], 2), T.pct(p["earn"], 2), pts(p)] for k, p in prof.items()],
                    widths=["23%", "10%", "13%", "15%", "15%", "24%"]))
ok = [k for k in order if prof[k]["accounts"] > 0]
c3, c4 = st.columns(2, gap="small")
with T.card("earn", c3):
    T.html(T.card_head("Rewards paid vs. interchange earned", "measured",
                       "As % of spend: where the orange bar is longer, rewards cost more than the card earns")
           + T.legend_row([("Rewards paid", T.ORANGE), ("Interchange earned", T.NAVY)])
           + T.pair_bars_html([(lab(k), prof[k]["earn"], prof[k]["ic"]) for k in ok], (T.ORANGE, T.NAVY),
                              lambda v: T.pct(v, 2)))
with T.card("spend", c4):
    T.html(T.card_head("Average annual spend per account", "measured", "Per account, a year")
           + T.bars_html([(lab(k), prof[k]["spend"], f"<b>{T.whole(prof[k]['spend'])}</b>", T.SEGMENT_COLOURS[k])
                          for k in ok]))

# ---------------------------------------------------- rules
T.section("Segment rules", "Priority order: the first rule an account matches decides its segment")
money = lambda v: f"${v:,.0f}"
rules = [
    ("relationship", f"Non-card relationship profit of {money(th['relationship_min_noncard_profit_usd'])} or more a "
                     f"year, or deposits of {money(th['relationship_min_deposit_balance_usd'])} or more"),
    ("quasi_cash", f"Spend in quasi-cash or low-interchange merchant categories of "
                   f"{th['quasi_cash_min_spend_share']:.0%} or more, or effective interchange of "
                   f"{th['quasi_cash_max_effective_interchange']:.2%} or less"),
    ("bonus_chasers", f"Tenure of {th['bonus_chaser_max_tenure_months']:g} months or less, sign-up bonus paid, and "
                      f"spend after the bonus window down {th['bonus_chaser_min_spend_drop']:.0%} or more, or no "
                      f"purchases since the window"),
    ("optimizers", f"Paid in full {th['optimizer_min_paid_in_full_months']:g} or more of 12 months, bonus-category "
                   f"share of {th['optimizer_min_bonus_category_share']:.0%} or more, annual spend of "
                   f"{money(th['optimizer_min_annual_spend_usd'])} or more"),
    ("low_spend", f"Annual spend under {money(th['low_spend_max_annual_spend_usd'])}, tenure of "
                  f"{th['low_spend_min_tenure_months']:g} months or more, active {th['low_spend_min_active_months']:g} "
                  f"or more of 12 months"),
    ("unassigned", "None of the above: not a rewards issue alone, so review"),
]
T.html(T.table_html([("Priority", "r"), ("Segment", "l"), ("Rule", "l")],
                    [[(str(i), "plain"), (lab(k), "plain"), (r, "cut")] for i, (k, r) in enumerate(rules, 1)],
                    first="plain", widths=["8%", "21%", "71%"])
       + f'<div class="pi-note" style="margin-top:14px">Confirming indicator for bonus chasers (shown in the '
         f"drill-down, not required): {th['bonus_chaser_min_inquiries_12m']:g} or more credit inquiries in 12 "
         "months.</div>")

# ---------------------------------------------------- unassigned
u = s[s["segment"] == "unassigned"]
if len(u):
    T.section(f"Why {len(u):,} accounts are Unassigned")
    left, right = st.columns([554, 785], gap="small")
    flat = u[u["program"] == "CORE_CASHBACK_1_5"]
    text = ""
    if len(flat) and flat["spend"].sum() > 0:
        earn = flat["points_value"].sum() / flat["spend"].sum()
        ic = flat["ic_tx"].sum() / flat["spend"].sum()
        text = (f'<div class="pi-callout peach"><b>{len(flat) / len(u):.0%} are on the flat-rate cash-back card.</b> '
                f"Earning 1.5 points worth 1.15 cents each (about {earn:.1%} of spend) against about {ic:.1%} "
                "interchange, a customer who pays in full loses money on every dollar. The Optimizer rule needs "
                "bonus-category spend, so flat-rate transactors match no segment.</div>")
    T.html(text + f'<div class="pi-callout" style="margin-top:12px">{T.pill("recommendation")}&nbsp; Keep '
                  "Unassigned below about 10%, or refine the segment thresholds in the model's assumptions.</div>",
           where=left)
    names = u["program"].map(S.program_label)
    prog = names.value_counts()
    T.html(T.table_html([("Programme", "l"), ("Accounts", "r"), ("Median spend", "r"),
                         ("Paid in full 10+ months", "r")],
                        [[p, f"{c:,}", T.whole(u.loc[names == p, "spend"].median()),
                          T.pct((u.loc[names == p, "paid_in_full_months"] >= 10).mean())] for p, c in prog.items()],
                        widths=["40%", "15%", "19%", "26%"]), where=right)
