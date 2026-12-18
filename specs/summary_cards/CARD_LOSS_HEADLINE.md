# Executive summary and Portfolio economics cards (18 Dec 2026)

Asked for by the user: the Executive summary's loss cards show every customer
who loses money on the card, whatever their deposits and loans; the Portfolio
economics page swaps its three reward rates for whole-relationship figures.
The reward rates move to the Rewards Profitability system's Strategies and
assumptions page (branch feature/l1-rewards-system).

No engine, routing, strategy or bundle change. Every figure comes from the
existing bundle through `app/lib/exclusions.py`.

## Executive summary (100,000-customer sample)

| Card | Before | Now |
|---|---|---|
| Loss-making customers | 12,485 below cost | **30,621** lose money on the card, 44.1% of the 69,394 in strategy scope |
| Annual loss to route, now "Annual card loss" | -$718.87K | **-$1.70M** ($1,697,698), before deposits and loans |

Wording below the cards now says "below-cost customers" where it means the 12,485.

## Portfolio economics

The cards for cost per reward point ($0.0131), breakage (15.7%) and effective
interchange (1.91%) are replaced with:

| Card | Value | Basis |
|---|---|---|
| Below-cost customers | 12,485 | strategy scope, after deposits and loans |
| Annual loss to route | -$718.87K | strategy scope |
| Covered by deposits and loans | 18,176 | strategy scope |
| Card profit, trailing 12 months | $4.55M | all 100,000 customers |
| Deposit and loan profit | $51.81M | all 100,000 customers; with card profit = $56.36M portfolio NEP |

## Checks run

- `audit/audit_executive_pages.py` on the small demo portfolio: all checks pass,
  including a new T-CARD-LOSS check. It recomputes the card-loss count and amount
  from card_net and the covered count, and confirms that card plus deposit and
  loan profit equals portfolio NEP.
- On the 100k bundle: 30,621 / $1,697,698 / 18,176. Card $4,548,512 plus deposits
  and loans $51,810,857 equals $56,359,370 portfolio NEP.
- Both pages were rendered and looked at in the app.
