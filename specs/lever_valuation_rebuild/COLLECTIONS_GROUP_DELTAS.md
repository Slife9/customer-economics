# Collections and recovery group (Dec 2026)

Customers 90 or more days past due (in collections) or charged off (180 or more
days past due, or a charge-off in the trailing 12 cycles) are dropped from every
lever's population (`Lever.strategy_pool`). Below-cost ones route to
`COLLECTIONS`, not to a lever. Their losses stay in portfolio NEP.

All lever expectations recomputed with the reference implementation
(`audit/update_collections_expectations.py`).

### 5k demo (Tier 1 regime)

Collections and recovery: 76 customers (63 charged off, 13 in collections), 50 of them below cost, 12-month NEP -31,013.14.

| Lever | Customers | Base before | Base after | Change |
|---|---:|---:|---:|---:|
| L1 | 827 | 52,111.28 | 51,932.78 | -178.50 |
| L2 | 2,834 | 34,701.62 | 34,296.45 | -405.17 |
| L3 | 173 | 2,107.65 | 994.79 | -1,112.86 |
| L4 | 2,735 | 5,709.82 | 5,628.87 | -80.95 |
| L5 | 362 | -313.45 | -302.03 | +11.42 |
| L6 | 905 | 3,407.09 | 3,407.09 | +0.00 |

### 100k bundle (Case A, SLR)

Collections and recovery: 1,677 customers (1,299 charged off, 378 in collections), 977 of them below cost, 12-month NEP -412,509.10.

| Lever | Customers | Base before | Base after | Change |
|---|---:|---:|---:|---:|
| L1 | 16,299 | 997,814.85 | 996,743.72 | -1,071.13 |
| L2 | 56,167 | 669,045.41 | 649,098.92 | -19,946.49 |
| L3 | 3,502 | 20,967.79 | 15,682.68 | -5,285.11 |
| L4 | 56,405 | 114,066.19 | 112,066.79 | -1,999.40 |
| L5 | 7,775 | 8,345.63 | 8,271.67 | -73.96 |
| L6 | 18,646 | 63,686.35 | 63,686.35 | +0.00 |

