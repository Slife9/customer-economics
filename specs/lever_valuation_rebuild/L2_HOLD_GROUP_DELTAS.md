# Credit line management: hold-for-risk-review group (Dec 2026)

Routed credit-cost losses (`routed_lever == "L2"`) that pass the stretched test
(peak utilisation >= 75%, 0 days past due, score >= 660) used to fall into
`INCREASE_LIMIT`, because the stretched test ran before the routed test. They now
form their own group, `HOLD_LIMIT_RISK_REVIEW`: no increase, no cut, a credit-risk
review and balance-paydown outreach, worth $0 by construction. The increase
components lose these customers; the decrease, reactivation and every other
lever are unchanged.

L2 expectations recomputed with the reference implementation
(`audit/update_l2_hold_expectations.py`); other levers' expectations untouched.

### 5k demo (Tier 1 regime)

| Scenario | Total before | Total after | Change |
|---|---:|---:|---:|
| low | 19,081.01 | 18,876.70 | -204.31 |
| base | 34,990.29 | 34,701.62 | -288.67 |
| high | 52,260.06 | 52,142.88 | -117.18 |

Credit line worklist after the change: `REACTIVATION_CAMPAIGN` 1,055, `DEEPEN_RELATIONSHIP_NO_LIMIT_CHANGE` 930, `INCREASE_LIMIT` 447, `DECREASE_LIMIT` 422, `HOLD_LIMIT_RISK_REVIEW` 16

### 100k bundle (Case A, SLR)

| Scenario | Total before | Total after | Change |
|---|---:|---:|---:|
| low | 365,272.81 | 360,166.95 | -5,105.86 |
| base | 676,637.40 | 669,045.41 | -7,591.99 |
| high | 1,016,764.16 | 1,011,964.68 | -4,799.48 |

Credit line worklist after the change: `REACTIVATION_CAMPAIGN` 21,620, `DEEPEN_RELATIONSHIP_NO_LIMIT_CHANGE` 17,962, `INCREASE_LIMIT` 8,776, `DECREASE_LIMIT` 8,240, `HOLD_LIMIT_RISK_REVIEW` 294

