"""Executive summary: the design mock-up's first page
(Unused_Credit_Line_Dashboard_Mockup.pdf). The opening sentence, its four
figure cards, the four-strategies box, the detail and analyst expanders and
the "More detail" footer were removed at the user's request (Dec 2026; Home.py
skips the footer here); the page opens with the problem."""
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from unused_lines_app.lib import state as S, theme as T, guide as G, results as R  # noqa: E402

S.header("Executive summary", "Which cards hold unused credit that costs more than it earns, and what to do about it.",
         legend="below")
cfg = S.cfg()
f = S.frame()
pb = R.problem(f)

# ---------------------------------------------------- the problem
T.section("The problem")
T.headline(f"{pb['accounts']:,} cards ({pb['share']:.1%} of open cards) lose money while holding large unused limits: "
           f"<b>{R.short(pb['card_profit'])}</b> a year in card losses and <b>{R.short(pb['ucl'])}</b> of unused "
           "credit.")
T.kpis([
    ("Cards selected", f"{pb['accounts']:,}", f"{pb['share']:.1%} of {pb['open']:,} open cards", T.NAVY),
    ("Card profit", R.short(pb["card_profit"]), f"A year ({R.short(pb['per_card'])} per card)", T.BURNT,
     "neg" if pb["card_profit"] < 0 else ""),
    ("Unused credit", R.short(pb["ucl"]), f"{S.usd(pb['ucl_per_card'])} per card that could be drawn at any time",
     T.ORANGE),
    ("Share of the limit used", f"About {pb['used_at_statement']:.0%}",
     "At statement date, before the customer's payment", T.GREY),
])

used = pb["used_at_statement"]
usage = (f'{T.card_head("How much of their limits these cards use", "measured", "Statement date, 12-month average")}'
         f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:14px">'
         f'<span style="font-size:40px;font-weight:700;color:{T.NAVY}">{1 - used:.0%}</span>'
         f'<span style="font-size:14px;color:{T.MUTED}">of the limit unused</span></div>'
         f'<div style="display:flex;height:34px;margin-top:14px"><div style="width:{used * 100:.1f}%;'
         f'background:{T.NAVY}"></div><div style="flex:1;background:{T.BLUE_LIGHT}"></div></div>'
         + T.legend_row([(f"Used (statement balance) {used:.0%}", T.NAVY), (f"Unused {1 - used:.0%}", T.BLUE_LIGHT)])
         + '<p style="font-size:14px;line-height:22px;color:#1b2540;margin:16px 0 0">A credit card is a promise: the '
           "customer can borrow up to the limit at any time, without asking. The unused part is not free. The bank "
           "holds capital and liquid assets against it, and customers in financial trouble often draw it just before "
           f"defaulting. <b>About {pb['no_statement_balance']:.0%} of these cards carried no statement balance all "
           "year.</b></p>")
tests = "".join(f'<div><span class="pi-num solid">{i}</span>{escape(text)}</div>'
                for i, (_, text) in enumerate(G.selection_tests(cfg), 1))
chosen = f'{T.card_head("How the cards were selected", "measured", f"A card must pass all {G.tests_word(cfg)} tests")}' \
         f'<div class="pi-steps">{tests}</div>'
T.html(f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:21px"><div class="pi-box">{usage}</div>'
       f'<div class="pi-box">{chosen}</div></div>')
