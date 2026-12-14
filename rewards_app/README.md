# Rewards Profitability System (standalone app)

```bash
streamlit run rewards_app/Home.py --server.maxUploadSize 4000
```

Install with `pip install -r app/requirements.txt` (`rewards_app/requirements.txt`
is the same list, for Streamlit Community Cloud, which reads the file next to
the main file; deploy `rewards_app/Home.py`). The app opens on port
8501, or 8503 through the `profitinsight-rewards` launch config.
- `--server.maxUploadSize 4000` (MB) lets large portfolios be uploaded. The
  shared `.streamlit/config.toml` allows 500 MB.

**What it does.** It finds the reward accounts that lose money, sorts them
into the segments of the *Reward Profitability Scenario Model v2*, and
values that workbook's nine reward strategies (the workbook calls them
levers) on a portfolio's own data, under Conservative, Base and Aggressive.
It covers only the Customer Economics system's *Rewards and promotions
review* strategy; the app in `app/` is separate and unchanged. The model
lives in `engine/rewards/`.

**Look.** The pages follow the design mock-up
`Rewards_Dashboard_Mockup.pdf` (Dec 2026): a navy header with the four main
pages (the mock-up's Scenario dashboard was removed at the user's request), a "Data loaded" strip with links to the other Profit Insight systems
and **Analyse a new portfolio**, cards, bar lists and tables in the mock-up's
colours. `rewards_app/lib/theme.py` holds the colours, sizes and helpers;
page content is drawn 1.25x the mock-up's size (`SCALE`, matched by
`baseFontSize = 20` in `.streamlit/config.toml`). On screen the app says
"strategy", never "lever", and never shows the L1 code.

**Data.** The app opens on the bundled 100,000-customer sample, which loads
in a few seconds. It is `samples/reward_stress_100k_accounts.parquet`: the
per-account frame built from a `reward_stress` generator run (100,000
customers, default seed). The run's raw tables come to about 5 GB, too large
to ship. Rebuild the sample, which takes about 15 minutes:

```bash
python -m rewards_app.build_sample
```

**Your own data.** Use **Analyse a new portfolio** (in the strip under the header on every page).
1. Upload a zip of the portfolio's table CSVs: the engine's data contract,
   plus Table16, and Table25/26 or the generator's `build_manifest.json`.
2. The page checks the zip's contents at once.
3. **Run the analysis** builds each account's P&L. This takes seconds for
   5k customers and a few minutes for 100k.
4. Every page then shows that portfolio.

Save the prepared `.parquet` the page offers. Uploading it later skips the
rebuild. A browser refresh starts a new session on the bundled sample.

The header links the first three pages below (*Strategies and assumptions* also
holds the strategy guide and regulation). *Analyse a new portfolio* opens from the
strip; *Data and calibration* and *Downloads* have no link and open only by their
URL (`/data`, `/downloads`).

| Page | What it shows |
|---|---|
| Overview (landing) | Figure cards (today, measured; with the reward strategies, expected, for the scenario chosen), key takeaways, and charts: who the unprofitable accounts are, where the loss sits, the revenue-to-cost waterfall, the improvement by segment, reward cost % of revenue by segment, and the stress test |
| Strategies and assumptions | First, "Who we change and how": the six groups in plain sentences (who they are, why they lose money, what changes, what happens), always the Base plan, figures from the loaded portfolio (`rewards_app/lib/group_story.py`). Under it, the strategy guide and regulation: the nine strategies in plain sentences (the problem each fixes, what the customer sees, when the money comes in, the rules, and who gets it and what it's worth a year in the Base plan, with a total row; `rewards_app/lib/strategy_table.py`); when each starts earning and reaches full value, its year-1 share, and its annual and year-1 value for a scenario (table, timeline, annual vs year-1 chart); what drives the timing; actions by segment; how the model works; US guardrails. The model's settings are not edited in the app: they live in `engine/rewards/config/reward_model_assumptions.json`, and Downloads offers the ones in use |
| Customer drill-down | Customer table in the Customer Economics System's style (`rewards_app/lib/customer_grid.py`, a `st.components.v2` component): customer ID, reward segment, programme, the group's strategy, card profit and "Recovered, year 1" for the chosen scenario (the account's change times its group's year-1 share; adds up to each group's year-1 value). Filters and CSV. Both pop-ups follow the Unused Credit Line System's layout. A customer ID opens the card (key figures, why it was selected, the group rules in priority order against its own values, what it earns and costs today vs. the plan, and the strategies for this customer); a strategy opens the plan for that customer: the problem, who is in the group and this customer against its rules, what changes for the group, the strategies for this customer with what each means for them and is worth, how to put it in place month by month, a worked example, what happens to the group, the watch-out (`rewards_app/lib/customer_table.py`) |
| Analyse a new portfolio | Upload a zipped portfolio or a prepared .parquet; instant check of the zip's contents; step-by-step run; headline results; save the prepared file; back to the bundled sample. Tables 25-27 are computed if missing and the zip has a build manifest |
| Data and calibration | Where each figure comes from, reconciliation to the engine, limitations |
| Downloads | Account results, segment summary, and the assumptions in use |

**What's measured and what's assumed.**
- **Measured:** each account's trailing-12-month P&L from the engine's card
  ledger, plus a sign-up bonus earned in that window. The bonus comes from
  Table26 and is a reward-model cost, not part of the engine's profit.
- **Assumed:** the strategies, customer response and portfolio rates. These are
  the workbook's illustrative industry averages, kept in
  `engine/rewards/config/reward_model_assumptions.json` with the workbook's
  sha256.
- **Timing (estimated, not from the workbook):** when each strategy starts
  earning, when it reaches full value, and the share of its annual value
  earned in year 1 (`lever_timing` in the same file). Scenario
  figures are full annual values; the Year 1 figures on the Overview
  and Strategies and assumptions split each scenario's change across
  the nine strategies (Shapley values, which add up exactly to the total) and
  apply each one's year-1 share.
- Every post-change figure is an expected value. Pilot before acting.

**Tests:** `python audit/audit_l1_rewards_system.py`. It includes
reproducing the workbook to the cent and checks on the 100k sample. Add
`--scale` to also prove that a fresh 100k generator run rebuilds the sample
identically, which takes about 30 minutes.
