# Reconciliation with Customer Economics (18 Dec 2026)

**Request:** Customer Economics is correct. Rewards and Unused Credit Line may only count cards that actually lose money, with the same card profit, and without the customers Customer Economics leaves out of every strategy. Their counts must then sit inside Customer Economics' figures. Customers whose deposits and loans cover the card loss stay in, because these systems work on the card.

## What changed

**Same customers.** The default sample is now `samples/portfolio_100k_accounts.parquet`. It is the 100,000-customer demo portfolio Customer Economics uses (profile demo, seed 20260921, 36 cycles), generated on this branch. Its customers, cards, deposits and loans match the Unused Credit Line branch build byte for byte. The reward stress book stays selectable.

**Same scope and same card profit.** `rewards_app/build_sample.py --ce-scope samples/ce_card_scope_100k.parquet` joins the Customer Economics card scope, adding `ce_in_scope` and `ce_group` per card. The scope file is written on `feature/system-hub` by `tools/export_ce_card_scope.py`. With the scope, the screen in `engine/rewards/segments.py` changes in two ways:
- The profit test is the card's net economic profit (`engine_nep`), the figure Customer Economics uses. Before, it was fully loaded profit including the reward model's sign-up bonus.
- Customers Customer Economics puts in no strategy are never screened: hardship, accommodation plan, SCRA, charged off, 90+ days past due, card closed. Before, the screen had no hardship, SCRA or collections exclusion.

The 50% reward-cost test and the 6-month tenure test are unchanged. Without the scope (an uploaded portfolio), the earlier screen applies.

**Reported loss.** The Overview's card loss, the loss by group and the waterfall's "Card profit" bar use the Customer Economics figure. The reward model still counts sign-up bonuses, so the waterfall shows them after "Card profit", ending at "After bonuses". The strategies are valued on the reward model's P&L, sign-up bonuses included, as before.

**Checks on the data.** The builder refuses a scope file from another portfolio. Every card's customer must be in the file, and card profit must match to the cent.

## Figures

| | Before: reward stress book | Now: shared portfolio |
|---|---|---|
| Unprofitable reward cards | 19,915 | 8,980 (11.3% of 79,681 card accounts) |
| Their card loss, a year | −$3.20M (incl. sign-up bonuses) | −$492.5K (Customer Economics basis); −$561.5K after $69K of sign-up bonuses |
| Rewards vs revenue on these cards | $10.8M vs $9.2M (123.6% incl. bonuses) | $1.92M vs $2.11M (94.4% incl. bonuses) |
| Base improvement | +$2.97M ($2.04M in year 1) | +$353K ($244K in year 1) |
| Range, Conservative to Aggressive | $1.49M to $4.28M | $96K to $595K |
| Base if customers react 1.5× / 2× more | $2.89M / $2.82M | $346K / $341K |
| Accounts expected to leave, Base | 1,714 | 311 |

Customer Economics on the same portfolio:

- 69,394 customers are in strategy scope.
- 30,621 of them lose money on the card, −$1.70M a year.

The 8,980 Rewards cards are a subset of the 30,621. By group: relationship 5,419, unassigned 1,742, low spend 1,003, quasi-cash 646, optimizers 139, bonus chasers 31.

## Tests run

- `python -m audit.audit_ce_reconciliation`: 5/5 PASS.
  - Every screened card's customer loses money on the card in Customer Economics, in strategy scope.
  - No out-of-scope customer is screened.
  - Card profit matches to the cent (largest gap $0.0000).
  - Counts and dollars are inside Customer Economics'.
- `python audit/audit_l1_rewards_system.py`: 43/43 PASS, including the new "shared 100k portfolio" checks and all 6 app pages on the new default sample.

## Files

- `engine/rewards/segments.py`: `ce_scoped`, `screen_profit`, `card_profit_column`, the screen and the screen trace.
- `rewards_app/build_sample.py`: `--ce-scope`, `--profile`.
- `rewards_app/lib/state.py`: the default sample and `dataset_name()`.
- `rewards_app/pages/05_Overview.py`, `00_Load.py`, `30_Assumptions.py`: the reported loss and the wording.
- `samples/portfolio_100k_accounts.parquet`, `samples/ce_card_scope_100k.parquet`: new.
- `audit/audit_ce_reconciliation.py`: new.
- `audit/audit_l1_rewards_system.py`: covers the shared sample.
