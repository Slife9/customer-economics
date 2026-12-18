# Reconciliation with Customer Economics (18 Dec 2026)

**Request:** Customer Economics is correct. Rewards and Unused Credit Line may only count cards that actually lose money, with the same card profit, and without the customers Customer Economics leaves out of every strategy. Their counts must then sit inside Customer Economics' figures. Customers whose deposits and loans cover the card loss stay in, because these systems work on the card.

## What changed

**Same customers.** The app's default dataset is now `samples/unused_lines/portfolio`. It is the 100,000-customer demo portfolio Customer Economics uses (profile demo, seed 20260921, 36 cycles), generated on this branch. Its customers, cards, deposits and loans match the Rewards branch build byte for byte.

**Same scope.** The sample builder takes `--ce-scope`, the Customer Economics card scope file, written on `feature/system-hub` by `tools/export_ce_card_scope.py`. The engine view now comes from that file. Every customer Customer Economics puts in no strategy is "protected" here: hardship, accommodation plan, SCRA, charged off, 90+ days past due, card closed. The new screen criterion `screen.strategy_scope` keeps them out.

**Same card profit.** With `screen.profit_basis = customer_economics` (the default), the card profit this system screens on and reports is `card_net`. That is the main engine's card net economic profit, the figure Customer Economics uses. The earlier card profit under the assumed capital rules is kept as `card_profit_module`. It still values the strategies, and the Technical page shows the bridge between the two.

**Checks on the data.** The builder refuses a scope file from another portfolio. Every card's customer must be in the file, and each customer's card profit must match `card_net` to the cent.

The other datasets (stress book, 5k demo) remain in the analyst view.

## Figures

| | Before: stress book (own portfolio) | Now: shared portfolio |
|---|---|---|
| Cards selected | 41,192 | 13,902 |
| Card profit of those cards, a year | −$2.51M (capital-rule basis) | −$535K (Customer Economics basis) |
| Unused credit | $573M | $121M |
| Cost to hold + expected drawdown loss | $693K + $1.63M | $152K + $144K |

Customer Economics on the same portfolio:

- 69,394 customers are in strategy scope.
- 30,621 of them lose money on the card, −$1.70M a year.
- 12,485 are still below cost after deposits and loans.

Unused Credit's 13,902 cards are a subset of the 30,621.

The strategy values on the shared portfolio:

| Strategy | Value a year |
|---|---|
| Strategy 1: right-size | $19.0K |
| Strategy 2: re-engage | −$4.1K |
| Strategy 3: actions needing a decision | $82.8K |
| Strategy 4: stop automatic increases | $37.6K |
| Base plan | $10.4K (range $1.6K to $11.4K) |

These are smaller than on the stress book, because this portfolio was not built to stress unused lines.

## Tests run

- `python -m audit.audit_ce_reconciliation`: 5/5 PASS.
  - Every screened card's customer loses money on the card in Customer Economics, in strategy scope.
  - No out-of-scope customer is screened.
  - Card profit matches to the cent (largest gap $0.0000).
  - Counts and dollars are inside Customer Economics'.
- `python -m audit.audit_unused_line_module`: 140/142 on the first run.
  - The 2 failures were the check that the old settings reproduce the earlier figures. The new settings had not yet been added to its list of old settings.
  - After adding `screen.profit_basis = module` and `screen.require_strategy_scope = false` to that list, both checks pass. The stress book reproduces base +$175,388.75 on 40,530 screened, and the demo +$816.66 on 890.
  - Every app page runs in both views without an exception.

## Files

- `engine/unused_lines/exposure.py`: `card_profit_module`, `profit_basis()`.
- `engine/unused_lines/levers.py`: the strategies are valued on `card_profit_module`.
- `engine/unused_lines/segments.py`: `screen.strategy_scope`, and the docstring.
- `engine/unused_lines/assumptions.py`: validates the new setting.
- `engine/unused_lines/config/unused_line_assumptions.json`: `profit_basis`, `require_strategy_scope`.
- `unused_lines_app/build_sample.py`: `--ce-scope`.
- `unused_lines_app/lib/state.py`, `guide.py`, `pages/70_Data.py`, `pages/80_Technical.py`: the default dataset and the wording.
- `samples/unused_lines/portfolio/*`: the new sample.
- `audit/audit_ce_reconciliation.py`: new.
- `audit/audit_unused_line_module.py`: the bridge checks, and the old settings.
