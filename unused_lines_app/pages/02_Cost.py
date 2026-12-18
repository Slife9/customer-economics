"""Where the cost sits: the design mock-up's second page - how unused credit
costs money (the worked example) and which customer groups carry the cost (each group name opens the group in plain
English, Dec 2026).
The detail and analyst expanders, the "More detail" footer and the page
footer were removed at the user's request (Dec 2026; Home.py skips both
footers on this page)."""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, results as R, group_detail as GD  # noqa: E402
from engine.unused_lines import exposure as X  # noqa: E402

S.header("Where the cost sits", "What unused credit costs the bank, and which customers carry that cost.")
cfg = S.cfg()
f = S.frame()
pb = R.problem(f)
cap, liq = cfg["capital"], cfg["liquidity"]
ex = cfg["presentation"]["worked_example"]
rw = cap[f"risk_weight_{ex['risk_weight_basis']}"]
leq = cfg["drawdown_risk"]["leq_by_segment"][ex["segment"]]
w = X.worked_example(ex["limit_usd"], ex["average_balance_usd"], rw, cfg, ex["chance_of_default"],
                     ex["loss_if_default"], leq)
usd, cents = S.usd, T.cents


def rate(v: float) -> str:
    """10% / 10.5% / 0.75%: as few decimals as the value needs."""
    return f"{v * 100:.2f}".rstrip("0").rstrip(".") + "%"


# ---------------------------------------------------- how unused credit costs money
T.section("How unused credit costs money")
T.headline("Unused credit costs the bank in three ways: capital held aside, liquid assets kept ready, and losses when "
           f"the line is drawn before default. For an illustrative card with {usd(w['ucl'])} unused that adds up to "
           f"<b>{cents(w['total_unused_line_cost'])}</b> a year, <b>{cents(w['drawdown_el'])}</b> of it drawdown risk.")
desc = ex["description"][0].lower() + ex["description"][1:]
T.html(f'<div style="font-size:13px;color:{T.MUTED}"><b style="color:{T.INK}">Worked example, illustrative account:'
       f'</b> {escape(desc)}. Limit {usd(ex["limit_usd"])}, average balance {usd(ex["average_balance_usd"])}, unused '
       f'line {usd(w["ucl"])}. Not a real customer.</div>')
flows = (
    T.flow("1. Capital", "money held aside", [
        ("box", usd(w["ucl"]), "unused line"), ("op", f"× {rate(cap['ccf_unused_card_lines'])}", ""),
        ("box", usd(w["exposure_unused"]), "exposure counted"), ("op", f"× {rate(rw)}", ""),
        ("box", usd(w["rwa_unused"]), "risk-weighted assets"), ("op", f"× {rate(cap['capital_ratio'])}", ""),
        ("box", cents(w["capital_required_unused"]), "capital held"), ("op", f"× {rate(cap['cost_of_equity'])}", ""),
        ("total", cents(w["capital_cost_unused"]), "cost a year")])
    + T.flow("2. Liquidity", "cash kept ready", [
        ("box", usd(w["ucl"]), "unused line"), ("op", f"× {rate(liq['lcr_outflow_unused_card_lines'])}", ""),
        ("box", usd(w["hqla"]), "liquid assets held"), ("op", f"× {rate(liq['negative_carry'])}", ""),
        ("total", cents(w["liquidity_cost"]), "cost a year")])
    + T.flow("3. Drawdown risk", "line used before default", [
        ("box", usd(w["ucl"]), "unused line"),
        ("op", f"× {rate(ex['chance_of_default'])} chance of default a year", ""),
        ("op", f"× {rate(ex['loss_if_default'])} loss if default", ""),
        ("op", f"× {rate(leq)} drawn before default", ""),
        ("total", cents(w["drawdown_el"]), "expected loss a year")]))
per_year = (f'<div class="pi-peryear"><div class="l">Per year</div><div class="v">{cents(w["total_unused_line_cost"])}'
            f'</div><div class="r"><span>Capital</span><span>{cents(w["capital_cost_unused"])}</span></div>'
            f'<div class="r"><span>Liquidity</span><span>{cents(w["liquidity_cost"])}</span></div>'
            f'<div class="r b"><span>Carrying cost</span><span>{cents(w["carrying_cost"])}</span></div>'
            f'<div class="r dd"><span>Drawdown risk</span><span>{cents(w["drawdown_el"])}</span></div></div>')
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,1015fr) minmax(0,324fr);gap:21px;align-items:start">'
       f'<div style="display:flex;flex-direction:column;gap:12px">{flows}</div>{per_year}</div>')
T.kpis([
    (f"Across all {pb['accounts']:,} cards", R.short(pb["cost"]), "A year in total", T.NAVY),
    ("Carrying cost", R.short(pb["carrying"]), f"Capital about {R.short(pb['capital'])}, liquidity about "
     f"{R.short(pb['liquidity'])}", T.BLUE),
    ("Expected drawdown loss", R.short(pb["drawdown"]),
     f"The {'larger' if pb['drawdown'] >= pb['carrying'] else 'smaller'} part of the cost", T.ORANGE),
    ("Per $1,000 of unused credit", f"${pb['carrying'] / max(pb['ucl'], 1) * 1000:,.2f} + "
     f"${pb['drawdown'] / max(pb['ucl'], 1) * 1000:,.2f}", "To hold, plus expected loss, a year", T.GREY),
])

# ---------------------------------------------------- customers and where the cost sits
gt = R.group_table(f, cfg)
top = gt["total"].idxmax()
T.section("Customers and where the cost sits")
biggest = gt["cards"].idxmax()
risk_top = gt["drawdown"].idxmax()
dd = lambda k: gt.loc[k, "drawdown"] / max(pb["drawdown"], 1)  # noqa: E731
if biggest != top:  # the earlier story: a small group carries the largest cost
    T.headline(f"The biggest group is not where the cost and risk sit: {escape(S.seg_label(top).lower())} are "
               f"<b>{gt.loc[top, 'share']:.0%} of the cards</b> but carry the largest cost, "
               f"<b>{R.short(gt.loc[top, 'total'])} a year</b> and {dd(top):.0%} of all expected drawdown loss.")
else:  # the biggest group also costs the most; name where the risk is most concentrated
    risk = (f" Risk is most concentrated in {escape(S.seg_label(risk_top).lower())}: "
            f"<b>{gt.loc[risk_top, 'share']:.0%} of the cards</b> and {dd(risk_top):.0%} of all expected drawdown "
            "loss." if risk_top != top else "")
    T.headline(f"{escape(S.seg_label(top))} are <b>{gt.loc[top, 'share']:.0%} of the cards</b> and carry the "
               f"largest cost, <b>{R.short(gt.loc[top, 'total'])} a year</b>, mostly from holding their large "
               f"limits.{risk}" if gt.loc[top, "carrying"] >= gt.loc[top, "drawdown"] else
               f"{escape(S.seg_label(top))} are <b>{gt.loc[top, 'share']:.0%} of the cards</b> and carry the "
               f"largest cost, <b>{R.short(gt.loc[top, 'total'])} a year</b>.{risk}")
T.html(f'<div class="pi-note" style="margin-bottom:-12px">The {pb["accounts"]:,} cards fall into six groups. A card '
       "goes into the first group whose rule it meets, in the order below. Click a group for what it is, how cards get "
       "into it and what it costs, in plain English.</div>")
# Each group name opens the group in plain English (unused_lines_app/lib/group_detail.py).
picked = GD.table(gt, cfg)
if picked:
    GD.dialog(picked, f, cfg, S.run("base")["strategies"])

by = gt.sort_values("total", ascending=False)
top_total = float(by["total"].max()) or 1.0
bars = "".join(
    f'<div class="lab">{escape(S.seg_label(k))}</div><div class="bars">'
    f'<div style="width:{r.carrying / top_total * 100:.2f}%;background:{T.BLUE}"></div>'
    f'<div style="width:{r.drawdown / top_total * 100:.2f}%;background:{T.ORANGE}"></div></div>'
    f'<div class="val">{R.short(r.total)}</div>' for k, r in by.iterrows())
chart = (T.card_head("Total cost of unused lines by group", "diagnostic", "A year")
         + T.legend_row([("Cost to hold (capital and liquidity)", T.BLUE), ("Expected drawdown loss", T.ORANGE)])
         + f'<div class="pi-stack">{bars}</div>')
rel, tr, dor = gt.loc["relationship"], gt.loc["transactors"], gt.loc["dormant"]
means = T.list_box("What this means", [
    f"<b>{escape(S.seg_label('deteriorating'))}:</b> a small group and the biggest priority. Their chance of drawing "
    "the line before default is high.",
    f"<b>{escape(S.seg_label('dormant'))}:</b> {dor['ucl'] / max(pb['ucl'], 1):.0%} of the unused credit at modest "
    "risk, so much of their cost is simply holding the lines.",
    f"<b>{escape(S.seg_label('relationship'))}:</b> the biggest card loss ({R.short(rel['card_profit'])}), but not "
    "caused by unused credit. Their other products more than make up for it, so they get a light touch.",
    f"<b>{escape(S.seg_label('transactors'))}:</b> plenty of unused credit at little risk. Cutting it saves little and "
    "risks upsetting good customers."])
T.html(f'<div style="display:grid;grid-template-columns:minmax(0,729fr) minmax(0,610fr);gap:21px">'
       f'<div class="pi-box">{chart}</div>{means}</div>')
