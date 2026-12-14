# Unused Credit Line System

Standalone Streamlit app over `engine/unused_lines/`: which card accounts carry costly unused lines,
what line management is worth, and what each customer would be offered, under the agreed working
assumptions (March 2026 Basel III endgame proposal treated as adopted; conservative LCR outflow).

```bash
python -m pip install -r unused_lines_app/requirements.txt
```
```bash
python -m streamlit run unused_lines_app/Home.py
```

- **Look:** the design mock-up `Unused_Credit_Line_Dashboard_Mockup.pdf` (Dec 2026), shared with the
  Customer Economics and Rewards systems: navy header with three pages, the "Data loaded" strip
  with the other two systems, the mock-up's cards, pills, tables and charts
  (`unused_lines_app/lib/theme.py`; content drawn 1.25x the mock-up's size, `baseFontSize = 20` in
  `.streamlit/config.toml`). On screen the title badge reads Credit line management, not "Lever L2".
- **Three pages** in the header, the project report's story in its order: Executive summary (with the
  problem), Where the cost sits (how unused credit costs money, the customer groups), The four
  strategies (who we change and how, the customer table, what they are worth, implementation). The
  mock-up's fourth page, Safeguards and evidence, was removed at the user's request (Dec 2026).
- **Customer groups** on Where the cost sits: each group name opens the group in plain English (who they are, the six selection tests with the cards left after each, the group's rule with what each condition means and how many cards meet it, the order the groups are checked in, a typical card, what the group costs and the calculation on a real card from the group; `lib/group_detail.py`).
- **Customer table** on The four strategies, structured as the Rewards system's Customer drill-down:
  every selected card with its group, unused credit, main strategy (the one of the four worth the most
  for it), card profit and "Recovered, year 1" for the chosen scenario, all four strategies counted
  (`lib/customer_values.py`: the engine's per-account step effects, an overlap line for a card with a
  limit trim and an offer, year 1 from config `timing`; the cards add up to the total potential). A
  customer ID opens the card (selection tests, group rules against its own values, unused-line cost,
  its strategies); a strategy opens the plan for that customer (problem, group, what changes for this
  customer with each step's value, rules, month-by-month roll-out, worked example, watch-out;
  `lib/customer_table.py`, table component `lib/customer_grid.py`).
- **Under every page:** links to the analyst pages (What-if, Strategy guide, Data and calibration,
  Technical) and the **Analyst view** switch, which adds formulas, value types, the levers and full
  tables to every page, and the dataset switch (stress book or 5k demo). The default view is always
  the stress book.
- Every page: headline sentences, at most four cards per row, no PD / LGD / LEQ / RWA / LCR outside
  the analyst view (checked by the suite).
- Executives see four **strategies** (`engine/unused_lines/strategies.py`); the levers stay
  underneath, in the analyst view.
- Loads only the committed samples in `samples/unused_lines/` (stress book 100,000 customers,
  synthetic stress data; the 5k demo). Runtime under 2 GB (all pages, both views, both datasets, one
  process; measured by the suite).
- Build a dataset offline from a portfolio folder:
  `python -m unused_lines_app.build_sample --data <dir> --name <name> --label "<label>"`; add the
  revision-E balance columns to an existing sample with `--name <name> --update-balance-basis`.
- Assumptions edited on **What-if** (analyst view) apply to the session only (exploration).
- Streamlit Community Cloud: main file `unused_lines_app/Home.py`; requirements next to it; no
  secrets. Deployed: https://profitinsight-unused-lines.streamlit.app (steps in
  `specs/unused_line_management/EVALUATION_GUIDE.md`).
- The theme is copied from `rewards_app/lib/theme.py` on `feature/l1-rewards-system` (`64a08cf`),
  not merged.

Method: `docs/UNUSED_LINE_METHODOLOGY.md`. Tests: `python audit/audit_unused_line_module.py --regression`.
