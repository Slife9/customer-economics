# Unused Credit Line System: the design mock-up (Dec 2026)

Reference: `Unused_Credit_Line_Dashboard_Mockup.pdf` (4 pages), the same design family as the
Customer Economics and Rewards systems. App only: `engine/unused_lines` and every figure are
unchanged.

## What changed

- **Look:** navy header with the mock-up's four pages, the "Data loaded" strip with the other two
  systems, the mock-up's cards, pills, status tiles, tables and charts, colours and sizes read from the
  PDF (`unused_lines_app/lib/theme.py`, copied from the Rewards theme; content 1.25x the mock-up, as on
  the other systems; `.streamlit/config.toml` palette and `baseFontSize = 20`). `style.py` removed.
- **Pages:** revision E's nine pages merged into the mock-up's four, in the report's order:
  Executive summary (+ the problem), Where the cost sits (worked example + customer groups), The four
  strategies (+ what they are worth + implementation), Safeguards and evidence (+ customer evidence).
  Detail tables kept in expanders under each page.
- **Sidebar removed.** Under every page: links to What-if, Strategy guide, Data and calibration,
  Technical, and the Analyst view switch (adds the analyst detail to every page and the dataset
  choice). The analyst pages are no longer gated; they are reached from these links.
- **Charts** drawn in HTML as in the mock-up: limit usage bar, cost by group (stacked), strategy
  values (signed bars with status pills), implementation timeline, fairness by area with the
  four-fifths line.

## Deliberate differences from the mock-up

| Mock-up | App | Why |
|---|---|---|
| Badge "Lever L2 Credit lines" | "Credit line management" | Strategy wording rule: names, never lever codes |
| Legend "lever or routing output" | "strategy or routing output" | Same rule |
| Calculation trace shows formulas only | Formula plus the account's result ("= $750") | The evidence should show the number |
| Value-type colour tags in the worked example (revision E) | None, as in the mock-up | Follows the mock-up; the analyst view lists value types |
| Executive summary: Status tiles and "What is needed" | Removed (8 Dec 2026) | The user's request; the status tiles stay on Safeguards and evidence |

## Figures

Every mock-up figure matches the stress book: 41,192 cards of 88,232, $573M unused, $2.32M cost
($693K to hold, $1.63M drawdown), approved +$156K, total +$866K, strategies +$195K / −$17K / +$494K /
+$194K, worked example $186.48, groups 1,462 / 5,431 / 15,076 / 6,170 / 6,869 / 6,184, fairness 1 of
70 areas (Albuquerque 0.75), account ACC0009830 $257.24.

## Tests run

- `audit/audit_unused_line_module.py`, section 11 (app) and 12 (guardrails), run on their own: all
  PASS (32 page runs in both views on both datasets, no exceptions; no jargon or value-type badges on
  the four pages; at most four cards in a row; peak 1.05 GB). The suite's app checks were updated to
  the four pages (pages run through Home.py; HTML read from the element tree).
- Not run: the rest of the suite (generates portfolios; no engine change).
- Browser: four pages screenshotted at 1440px and compared with the mock-up; the example buttons,
  "Choose an account", the Analyst view switch and its carry-over between pages checked by hand.
