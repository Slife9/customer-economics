"""Overview: the design mock-up's first page (Rewards_Dashboard_Mockup.pdf)."""
import sys
from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewards_app.lib import state as S, theme as T  # noqa: E402
from engine.rewards.assumptions import SCENARIOS  # noqa: E402

S.require()
meta = st.session_state["meta"]
t = S.frame()
s = t[t["screened"]]
customers = meta.get("customers") or t["customer"].nunique()

T.heading("Rewards profitability", "What reward programmes cost this portfolio, who drives the loss, and what the "
          "reward strategies recover.", legend="below")
S.edited_badge()


def reward_share(sm, when: str):
    """Reward cost incl. sign-up bonuses as a share of revenue, per row of a summary."""
    return (sm[f"{when}_reward_cost"] + sm[f"{when}_signup_bonus"]) / sm[f"{when}_revenue"].where(sm[f"{when}_revenue"] != 0)


def ratio_words(r: float) -> str:
    """2.0 -> 'twice', 2.17 -> 'about twice', 3.4 -> '3.4 times'."""
    if abs(r - 2) <= 0.25:
        return "twice" if abs(r - 2) <= 0.05 else "about twice"
    return f"{r:.1f} times"


# The revenue and cost lines of the "Why they lose money" waterfall below. The
# "Today" card's reward-only loss is read from the same columns, so they agree.
lines = [("Interchange", "interchange", 1), ("Net interest", "net_interest", 1), ("Annual fees", "annual_fee", 1),
         ("Other fees", "other_fee", 1), ("Rewards", "reward", -1), ("Sign-up bonuses", "signup_bonus", -1),
         ("Credit losses", "credit_loss", -1), ("Operating cost", "variable_opex", -1), ("Capital", "capital", -1),
         ("Fixed cost", "fixed_cost", -1)]

# ---------------------------------------------------- today (measured)
n, N = len(s), len(t)
loss = s["fully_loaded_profit"].sum()
# What these accounts would lose if rewards and sign-up bonuses were their only cost.
reward_only = sum(sign * s[col].sum() for _, col, sign in lines if col in
                  ("interchange", "net_interest", "annual_fee", "other_fee", "reward", "signup_bonus"))
share_incl = s["reward_cost_incl_bonus"].sum() / s["revenue"].sum() if n else float("nan")
T.html(T.band("Today", "measured", "From the portfolio's own data, trailing 12 months"))
T.kpis([
    ("Customers in the portfolio", f"{customers:,}",
     f"{N:,} card accounts analysed, {meta['cycles']} months of history", T.NAVY),
    ("Unprofitable reward accounts", f"{n:,}", f"{n / N:.1%} of card accounts", T.ORANGE),
    ("Annual card loss on these accounts", f"{T.short(loss)} / {T.short(reward_only, plus=reward_only >= 0)}",
     f"{T.whole(loss / n) if n else ''} per account per year", T.BURNT, "neg" if loss < 0 else "",
     {"caption": "Total card loss / loss from rewards and bonuses alone", "size": 24,
      "title": "Total card loss: what these cards lose after all costs. Loss from rewards and bonuses alone: what "
               "they would lose if rewards and sign-up bonuses were their only cost. The difference comes from "
               "credit losses, servicing, capital and fixed costs."}),
    ("Reward cost as % of revenue", T.pct(share_incl),
     "Rewards and sign-up bonuses paid for every $1 of card revenue", T.ORANGE),
])

# ---------------------------------------------------- with the strategies (expected)
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    T.html(T.band("With the reward strategies", "recommendation", "Expected change per year"), width="content")
    scn = T.scenario_control("overview", SCENARIOS, S.scenario())

runs = {sc: S.run(sc, t=t) for sc in SCENARIOS}
tot = {sc: runs[sc][2].loc["total"] for sc in SCENARIOS}
sm = runs[scn][2]
x = tot[scn]
stress = S.run(scn, multiplier=1.5, t=t)[2].loc["total"].change_fully_loaded_profit
gain = x.change_fully_loaded_profit
year1 = S.lever_values(scn, t=t)[1].values.sum()
before, after = x.baseline_fully_loaded_profit, x.post_fully_loaded_profit
moves = (f"Card loss goes from {T.short(before)} to {T.short(after, k=0)} a year" if after < 0 else
         f"Card loss of {T.short(before)} turns into a profit of {T.short(after, k=0)} a year")
T.kpis([
    (f"Profit improvement, {scn.capitalize()}", T.short(gain, plus=True),
     f"{moves};<br>{T.short(year1, plus=True)} in year 1 as the strategies phase in", T.NAVY),
    ("Accounts expected to leave", f"{x.accounts_lost:,.0f}", f"{x.attrition_rate:.1%} of the unprofitable accounts",
     T.ORANGE),
    ("Reward cost as % of revenue, after", T.pct(reward_share(sm, "post")["total"]),
     f"Down from {T.pct(reward_share(sm, 'baseline')['total'])} today", T.BLUE),
    ("If customers react 1.5× more strongly", T.short(stress, plus=True),
     "Still improves profit" if stress > 0 else "No longer improves profit", T.NAVY,
     "" if stress > 0 else "neg"),
])

# ---------------------------------------------------- key takeaways
order = S.seg_order(s)
segs = [k for k in order if k != "unassigned"]
mix = s["segment"].value_counts()
seg_loss = s.groupby("segment")["fully_loaded_profit"].sum()
lab = S.seg_label
gains = sm.loc[[k for k in segs if k in sm.index], "change_fully_loaded_profit"]
points = [f"<b>{n:,}</b> of {N:,} card accounts ({n / N:.1%}) lose money once rewards are paid, "
          f"<b>{T.short(loss)}</b> a year in total."]
if segs:
    top_mix = max(segs, key=lambda k: mix.get(k, 0))
    top_loss = segs[0]
    if top_mix == top_loss:
        points.append(f"<b>{escape(lab(top_mix))}</b> are the largest group ({mix[top_mix]:,} accounts, "
                      f"{mix[top_mix] / n:.0%}) and carry the largest loss (<b>{T.short(seg_loss[top_loss])}</b>).")
    else:
        points.append(f"<b>{escape(lab(top_mix))}</b> are the largest group ({mix[top_mix]:,} accounts, "
                      f"{mix[top_mix] / n:.0%}); <b>{escape(lab(top_loss))}</b> carry the largest loss "
                      f"(<b>{T.short(seg_loss[top_loss])}</b>).")
if loss < 0:
    points.append(f"The <b>{scn.capitalize()}</b> scenario recovers <b>{T.short(gain)}</b> a year "
                  f"({gain / -loss:.0%} of today's loss) while about <b>{x.accounts_lost:,.0f}</b> accounts "
                  f"({x.attrition_rate:.1%}) are expected to leave.")
if len(gains) and gains.sum() > 0:
    top_gain = gains.idxmax()
    points.append(f"<b>{escape(lab(top_gain))}</b> deliver {gains[top_gain] / gains.sum():.0%} of the improvement.")
u = int(mix.get("unassigned", 0))
if u:
    points.append(f"<b>{u:,}</b> accounts ({u / n:.0%}) are Unassigned: unprofitable, but not a rewards problem "
                  f"alone, so no reward strategy applies.")
T.html('<div class="pi-takeaways"><div class="pi-card-title" style="font-size:18px">Key takeaways</div><ul>'
       + "".join(f"<li>{p}</li>" for p in points) + '</ul><div class="pi-note" style="margin-top:14px">Post-change '
       "figures are expected values under illustrative assumptions; customer responses have not been measured on "
       "this portfolio. Pilot as champion and challenger before acting.</div></div>")


def label_text(values, fmt):
    return [f"<b>{fmt(v)}</b>" for v in values]


def step_for(span: float) -> float:
    for st_ in (1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6, 2e6, 5e6, 1e7, 2e7, 5e7):
        if span / st_ <= 8:
            return st_
    return 1e8


# ---------------------------------------------------- profit by scenario | gained vs lost
labels = [sc.capitalize() for sc in SCENARIOS]
c1, c2 = st.columns(2, gap="small")
with T.card("profit", c1):
    T.html(T.card_head("Annual card profit of the unprofitable accounts", "diagnostic",
                       "Today versus each scenario, a year"))
    vals = [tot["base"].baseline_fully_loaded_profit] + [tot[sc].post_fully_loaded_profit for sc in SCENARIOS]
    lo, hi = min(min(vals), 0), max(max(vals), 0)
    stp = step_for(hi - lo)
    fig = go.Figure(go.Bar(x=["Today"] + labels, y=vals, marker_color=[T.BURNT] + [T.SCENARIO_COLOURS[sc] for sc in SCENARIOS],
                           text=label_text(vals, T.short), textposition="outside", cliponaxis=False,
                           textfont=dict(size=T.fs(12), color=T.INK),
                           hovertemplate="%{x}: %{text}<extra></extra>"))
    T.plotly_layout(fig, 330, bargap=0.32, top=22)
    fig.update_yaxes(**T.money_axis(lo - stp * 0.6, hi + stp * 0.6, stp))
    T.chart(fig)

with T.card("gained", c2):
    T.html(T.card_head("Profit gained vs. accounts lost", "diagnostic", "By scenario, a year"))
    g = {sc: tot[sc].change_fully_loaded_profit for sc in SCENARIOS}
    lost = {sc: tot[sc].accounts_lost for sc in SCENARIOS}
    gtop, ltop = max(abs(v) for v in g.values()) or 1, max(lost.values()) or 1
    rows = "".join(
        f'<div class="nm">{sc.capitalize()}</div>'
        f'<div><div class="b" style="width:{abs(g[sc]) / gtop * 100:.1f}%;background:{T.SCENARIO_COLOURS[sc]}"></div></div>'
        f'<div class="v">{T.short(g[sc], plus=True)}</div>'
        f'<div><div class="b" style="width:{lost[sc] / ltop * 100:.1f}%;background:{T.ORANGE}"></div></div>'
        f'<div class="v">{lost[sc]:,.0f}</div>' for sc in SCENARIOS)
    con, base, agg = SCENARIOS
    note = ""
    if g[con] > 0 and lost[con] > 0:
        note = (f"Base recovers {ratio_words(g[base] / g[con])} the Conservative profit for "
                f"{ratio_words(lost[base] / lost[con])} the attrition; Aggressive adds "
                f"{T.short(g[agg] - g[base], m=1)} more but loses another {lost[agg] - lost[base]:,.0f} accounts.")
    T.html(f"""<style>
.pi-gl {{ display: grid; grid-template-columns: 124px minmax(0,1fr) 104px minmax(0,1fr) 64px; column-gap: 0;
  align-items: center; margin-top: 22px; }}
.pi-gl > div {{ height: 45px; display: flex; align-items: center; border-bottom: 1px solid {T.LINE}; white-space: nowrap; }}
.pi-gl > div:nth-child(5n+7) {{ padding-left: 20px; }}
.pi-gl > .h:nth-child(3) {{ padding-left: 20px; }}
.pi-gl > div > .b {{ height: 20px; border-radius: 2px; }}
.pi-gl .h {{ height: 34px; font-size: 12px; font-weight: 700; color: {T.MUTED}; }}
.pi-gl .nm {{ font-size: 14px; font-weight: 700; color: {T.INK}; }}
.pi-gl .v {{ font-size: 13px; font-weight: 700; color: {T.INK}; justify-content: flex-end; }}
.pi-gl > div:nth-last-child(-n+5) {{ border-bottom: 0; }}
</style><div class="pi-gl"><div class="h">Scenario</div><div class="h" style="grid-column:span 2">Profit improvement
 a year</div><div class="h" style="grid-column:span 2">Accounts expected to leave</div>{rows}</div>
<div class="pi-note" style="margin-top:20px">{note}</div>""")

# ---------------------------------------------------- who | where the loss sits
c3, c4 = st.columns(2, gap="small")
with T.card("who", c3):
    T.html(T.card_head("Who the unprofitable accounts are", "measured",
                       f"{n:,} accounts by reward behaviour segment")
           + T.bars_html([(lab(k), mix.get(k, 0), f"<b>{mix.get(k, 0):,}</b> {mix.get(k, 0) / n:.0%}",
                           T.SEGMENT_COLOURS[k]) for k in order]))
with T.card("where", c4):
    T.html(T.card_head("Where today's loss sits", "measured", "Annual card profit by segment")
           + T.bars_html([(lab(k), seg_loss.get(k, 0), f"<b>{T.short(seg_loss.get(k, 0))}</b>",
                           T.SEGMENT_COLOURS[k]) for k in order]))

# ---------------------------------------------------- why they lose money
v = [sign * s[col].sum() for _, col, sign in lines]
revenue = sum(a for (_, _, sign), a in zip(lines, v) if sign > 0)
rewards = -v[4]
with T.card("why"):
    T.html(T.card_head("Why they lose money", "measured",
                       "Revenue in, costs out, all unprofitable reward accounts, a year")
           + T.legend_row([("Revenue", T.BLUE), ("Cost", T.ORANGE), ("Card profit (loss)", T.BURNT)]))
    names = [l for l, _, _ in lines]
    fig = go.Figure(go.Waterfall(
        x=names + ["Card profit"], y=v + [loss], measure=["relative"] * len(v) + ["total"],
        text=label_text(v + [loss], lambda a: T.short(a, m=1, plus=True)), textposition="outside",
        textfont=dict(size=T.fs(12), color=T.INK), cliponaxis=False,
        increasing=dict(marker_color=T.BLUE), decreasing=dict(marker_color=T.ORANGE),
        totals=dict(marker_color=T.BURNT), connector=dict(visible=False),
        hovertemplate="%{x}: %{text}<extra></extra>"))
    run_ = [0.0]
    for a in v:
        run_.append(run_[-1] + a)
    lo, hi = min(min(run_), loss, 0), max(max(run_), 0)
    stp = step_for(hi - lo)
    T.plotly_layout(fig, 390, bargap=0.32, top=24)
    fig.update_yaxes(**T.money_axis(lo - stp * 0.1, hi + stp * 0.1, stp))
    fig.update_xaxes(tickvals=names + ["Card profit"],
                     ticktext=names + [f'<span style="color:{T.NAVY}"><b>Card profit</b></span>'])
    T.chart(fig)
    T.html(f'<div class="pi-note">' + (
        f"Rewards alone ({T.short(rewards, m=1)}) exceed all the revenue these accounts generate "
        f"({T.short(revenue, m=1)}) before any other cost is counted." if rewards > revenue else
        f"Rewards ({T.short(rewards, m=1)}) take {rewards / revenue:.0%} of the revenue these accounts generate "
        f"({T.short(revenue, m=1)}).") + "</div>")

# ---------------------------------------------------- improvement | reward share
c5, c6 = st.columns(2, gap="small")
with T.card("improve", c5):
    gv = sm.loc[[k for k in segs if k in sm.index and sm.loc[k, "accounts"] > 0], "change_fully_loaded_profit"]
    T.html(T.card_head(f"Where the improvement comes from, {scn.capitalize()}", "recommendation",
                       "Change in annual card profit by segment")
           + T.bars_html([(lab(k), a, f"<b>{T.short(a, plus=True)}</b>", T.SEGMENT_COLOURS[k]) for k, a in gv.items()])
           + '<div class="pi-note" style="margin-top:20px">Unassigned accounts receive no reward strategy, so they '
             "add nothing here.</div>")
with T.card("share", c6):
    keep = [k for k in segs if k in sm.index and sm.loc[k, "accounts"] > 0]
    today, post = reward_share(sm, "baseline")[keep], reward_share(sm, "post")[keep]
    rows_ = sorted(((lab(k), today[k], post[k]) for k in keep), key=lambda r: -r[1])
    T.html(T.card_head("Reward cost as % of revenue", "diagnostic", f"Today vs. after the {scn.capitalize()} scenario")
           + T.legend_row([("Today", T.ORANGE), (f"After, {scn.capitalize()}", T.NAVY)])
           + T.pair_bars_html(rows_, (T.ORANGE, T.NAVY), T.pct))

# ---------------------------------------------------- stress test
mults = [1.0, 1.25, 1.5, 1.75, 2.0]
with T.card("stress"):
    T.html(T.card_head("Stress test: customers react more strongly than assumed", "diagnostic",
                       "Profit improvement by scenario as customer response rises")
           + T.legend_row([(sc.capitalize(), T.SCENARIO_COLOURS[sc]) for sc in SCENARIOS]))
    fig = go.Figure()
    ys_all, at2 = [], {}
    for sc in reversed(SCENARIOS):
        ys = [S.run(sc, multiplier=m, t=t)[2].loc["total"].change_fully_loaded_profit for m in mults]
        ys_all += ys
        at2[sc] = ys[-1]
        fig.add_scatter(x=mults, y=ys, mode="lines+markers+text", line=dict(color=T.SCENARIO_COLOURS[sc], width=3),
                        marker=dict(size=9), cliponaxis=False,
                        text=[f"<b>{T.short(a)}</b>" if i in (0, len(mults) - 1) else "" for i, a in enumerate(ys)],
                        textposition=["top right"] + ["top center"] * (len(mults) - 2) + ["top left"],
                        textfont=dict(size=T.fs(12.5), color=T.INK), name=sc.capitalize(),
                        hovertemplate=f"{sc.capitalize()}, %{{x}}×: %{{y:$,.0f}}<extra></extra>")
    hi = max(max(ys_all), 0)
    lo = min(min(ys_all), 0)
    stp = step_for(hi - lo)
    T.plotly_layout(fig, 330, top=10)
    fig.update_yaxes(**T.money_axis(lo, hi + stp * 0.6, stp), tickfont=dict(size=T.fs(12.5)))
    fig.update_xaxes(tickvals=mults, ticktext=[f"{m:g}×" for m in mults], range=[0.97, 2.03],
                     tickfont=dict(size=T.fs(12.5)))
    T.chart(fig)
    fails = [sc.capitalize() for sc in SCENARIOS if at2[sc] <= 0]
    T.html('<div class="pi-note">Customer response relative to the model (1× = as assumed). ' + (
        "Every scenario still improves profit at 2×, so the result does not depend on the response assumption "
        "holding exactly." if not fails else
        f"At 2×, {', '.join(fails)} no longer improve{'s' if len(fails) == 1 else ''} profit: re-check before "
        "approval.") + "</div>")
