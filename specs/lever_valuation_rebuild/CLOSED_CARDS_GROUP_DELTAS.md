# Closed-card group (Dec 2026)

Customers with no card open at the latest cycle are dropped from every lever's
population (`Lever.strategy_pool`): the strategies act on an open card. Below-cost
ones route to `CARD_CLOSED` (after `COLLECTIONS`), not to a lever. Their card
history, deposits and loans stay in portfolio NEP.

All lever expectations recomputed with the reference implementation
(`audit/update_closed_cards_expectations.py`).

### 5k demo (Tier 1 regime)

Card closed (not in collections): 1,300 customers, 759 still holding a deposit or loan, 66 below cost (loss 3,951.83), 12-month NEP 612,249.64.

| Lever | Customers | Base before | Base after | Change |
|---|---:|---:|---:|---:|
| L1 | 771 | 51,932.78 | 48,969.46 | -2,963.32 |
| L2 | 2,625 | 34,296.45 | 29,159.78 | -5,136.67 |
| L3 | 162 | 994.79 | 760.61 | -234.18 |
| L4 | 2,120 | 5,628.87 | 4,749.87 | -879.00 |
| L5 | 315 | -302.03 | -313.40 | -11.37 |
| L6 | 574 | 3,407.09 | 3,407.09 | +0.00 |

### 100k bundle (Case A, SLR)

Card closed (not in collections): 26,083 customers, 15,309 still holding a deposit or loan, 1,015 below cost (loss 49,252.16), 12-month NEP 12,899,761.94.

| Lever | Customers | Base before | Base after | Change |
|---|---:|---:|---:|---:|
| L1 | 15,183 | 996,743.72 | 938,459.72 | -58,284.00 |
| L2 | 52,128 | 649,098.92 | 560,407.23 | -88,691.69 |
| L3 | 3,274 | 15,682.68 | 12,435.35 | -3,247.33 |
| L4 | 43,676 | 112,066.79 | 94,412.77 | -17,654.02 |
| L5 | 6,790 | 8,271.67 | 6,860.04 | -1,411.63 |
| L6 | 11,748 | 63,686.35 | 63,686.35 | +0.00 |

### What else changed and what did not

- 100k sample rebuilt from a regenerated portfolio (demo profile, seed 20260921, 36 cycles).
  Against the previous sample: the same 97,154 customers and 2,846 protected, every
  customer's 12-month NEP identical (largest difference $0.00), below-cost and collections
  status identical, portfolio NEP $55,263,775 unchanged. Only worklists and routing moved:
  every removed worklist customer is card-closed, none added.
- Routing (100k): 1,015 below-cost customers now route to `CARD_CLOSED` ($49,252 a year);
  L4 8,259 → 7,891, L2 974 → 729, L1 2,937 → 2,789, STRUCTURAL 1,288 → 1,041, L3 42 → 35.
- Executive summary (app): 30,606 customers not in any strategy (protected 2,846, charged
  off 1,299, 90+ days past due 378, card closed 26,083, of whom 15,309 hold a deposit or
  loan); 12,485 loss-making customers; $718.87K annual loss to route.

### Tests run

- `audit/audit_lever_estimates.py --bundle-100k <new bundle>`: 279/279 checks passed.
- `audit/audit_results_bundle.py`: 77/77 passed. `audit/audit_executive_pages.py`: all passed.
- Local app on the new sample: Executive summary, Portfolio economics and Strategies render
  with no exceptions; the card-closed route's dialog text checked on a real customer.
