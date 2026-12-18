# Measured reward rates on the Strategies and assumptions page (18 Dec 2026)

Asked for by the user: the three reward rates move off Customer Economics'
Portfolio economics page and onto this system's Strategies and assumptions page,
in a new "Rates measured from the bank's data" section at the top of the page.

- `engine/rewards/data.py`: `account_frame` records `meta["measured"]` from the
  ledger it already builds (`measured_rates`). That covers the blended cost per
  point, matured-vintage breakage, and effective interchange (card interchange
  revenue over transaction amount, all cycles). Uploaded data gets these too.
- `samples/portfolio_100k_accounts.parquet` rebuilt from the same raw portfolio
  with `--profile demo --ce-scope`. The account frame is identical to the previous
  file (`DataFrame.equals`); only `meta["measured"]` was added.
- The bundled stress, demo and 100k sample files were built before this change.
  The page says the rates are not recorded for them.

## Figures on the shared 100,000-customer portfolio

| Rate | Here | Old Customer Economics card |
|---|---|---|
| Blended cost per reward point | $0.0131 | $0.0131 |
| Breakage, matured vintages | 15.7% | 15.7% |
| Effective interchange rate | 1.94% | 1.91% |

The interchange difference: the old card counted interchange from every customer
except the 2,846 protected ones (1.35% of interchange), but divided by every
customer's spending. Here both numerator and denominator cover every customer.

## Checks run

- `audit/audit_l1_rewards_system.py`: 43/43 pass. Every page renders on all four
  data sets.
- The page was rendered and looked at in the app.
