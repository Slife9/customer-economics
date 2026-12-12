# ProfitInsight Customer Economics System — App

A Streamlit front end over `engine/`. Upload a zipped portfolio, it runs the
full pipeline (data contract → ledger → customer view → suppression →
routing → six strategies → governance), and shows the result as an executive
summary, a per-strategy section, a per-customer drill-down, and the
governance/negative-control gate.

## Run it in VS Code

1. Open this repo as the VS Code workspace root.
2. Install dependencies (once):
   ```bash
   pip install -r app/requirements.txt
   ```
3. Either press **F5** (uses `.vscode/launch.json`, already configured), or
   from an integrated terminal:
   ```bash
   streamlit run app/Home.py
   ```
4. It opens at `http://localhost:8501` on the bundled **100,000-customer**
   sample: `samples/demo_portfolio_100k_bundle.zip.part*`, a pre-computed
   results bundle stored in parts (GitHub refuses single files over 100 MB),
   joined and loaded once per server (`app/lib/sample.py`; see
   ARCHITECTURE.md §8a). To analyse another portfolio, open **Strategies** →
   **Load another portfolio** and upload a zip —
   `samples/demo_portfolio.zip` is ready to go. Neither the sample nor the
   5k upload currently demos the negative-control gate; to see
   that, run `python -m engine.run --compare-to <control_dir>` or export a
   bundle with `--compare-to` and load it (`samples/negative_control_portfolio.zip`
   is the matching control for the raw `demo_portfolio.zip`).

The **ML second opinion** tab of the Credit line management page needs a trained model bundle to populate -
`engine/ml/artifacts/credit_limit_model_bundle.joblib` is already committed,
so no extra step is needed to try it. To retrain (e.g. after a feature
change), run `python -m engine.ml.train_credit_limit_model` - see
`engine/ml/MODEL_CARD.md`.

For a portfolio too large to upload or re-run here (see ARCHITECTURE.md
§8a), use **Load pre-computed results** on the same page instead — it
loads a bundle exported locally with
`python -m engine.export_bundle`, with no re-analysis needed.

## What to upload

A zip of a portfolio folder as produced by `generator/run.py` — i.e. the
contents of `generator/out/demo/` (or any folder with `Table1_Customer.csv`,
`Table2_Card_Account.csv`, etc. at its root, or one level deep inside the
zip). The `_ground_truth/` folder can be included or left out — the app
never reads it either way; it only uses it, if present, to check the
negative control gate's "zero planted defects" assertion.

## Pages

The look follows the design mock-up `Customer_Economics_Dashboard_Mockup.pdf`
(Dec 2026): a navy header with the page links, a "Data loaded" strip with the
buttons to the other systems, and no sidebar. Colours, type sizes, cards,
the Measured / Diagnostic / Recommendation pills, number formats and the
footer are in `app/lib/theme.py`. `app/Home.py` is the entrypoint: it loads
the 100k sample when nothing else is loaded, draws the header and strip, and
runs the (hidden) navigation from `app/lib/nav.py`.

Everything inside the pages is drawn at `SCALE` (1.25) times the mock-up's
sizes (`app/lib/theme.py`: text, cards, bar lists, chart heights and fonts,
table rows, pop-ups); the header bar and "Data loaded" strip keep the
mock-up's sizes. Streamlit's own controls follow through `baseFontSize = 20`
in `.streamlit/config.toml` (16 x SCALE). Change both together.

**Header pages**
- **Executive summary** (`pages/00_Landing.py`, mock-up page 1) — five KPI
  cards, the customers not in any strategy (each group name opens
  **Customers not in any strategy**, `pages/03_Not_In_Strategy.py`, filtered
  to that group: the customer economics table's layout with the reason in place
  of the routed strategy, and the same customer pop-up, protected customers
  included; `app/lib/excluded_table.py`), the card economics waterfall, customers by value
  band, card-only loss vs. full relationship, below-cost loss by strategy, and
  "Where to look next" built from this run's findings.
- **Portfolio economics** (mock-up page 2) — the three measured rates, product
  mix, products held, product ownership vs. profitability, value by segment,
  average NEP by credit score band and the customer economics table (every
  customer in one scrolling table, 20 rows in view, drawn by a small
  `st.components.v2` component, `app/lib/customer_grid.py`, so the design's
  value-band pills and colours stay and the clickable cells look like links).
  In the table:
  - a **customer ID** opens "Why is this customer profitable or
    unprofitable?" for that customer (`app/lib/customer_detail.py`),
    followed by the strategy pages' Full Economic Workup in full (monthly P&L,
    transaction detail, full ledger; `customer_workup.render_workup_body`);
  - a **routed strategy** opens what that strategy would do for that customer
    (`app/lib/strategy_detail.py`): why it was recommended (the engine's
    routing reason), what makes the customer unprofitable, how the strategy
    fixes it, how to put it in place (with the regulatory safeguards from the
    strategy page), and what it could be worth. The value is the lever module's
    own `customer_contributions()` for that customer under the low, base and
    high assumptions, next to the strategy's whole-book value.
- **Strategies** — one card per strategy with its value and worklist, linking to the
  strategy pages, Governance & fairness, Downloads, the Strategy playbook and Load
  data (upload a portfolio or a results bundle).

**Opened from Strategies**
- **Strategy pages** (Rewards and promotions review, Credit line management, Value-based pricing,
  Lower-cost servicing, Retention targeting, Acquisition channel review) — one page per strategy (what it does, who is in scope,
  what it could be worth, assumptions, what-if explorer, how it's calculated,
  regulation, and a customer drill-down with admin review notes).
  - **Credit line management** also holds what used to be the
    **Liquidity** page (regulatory liquidity cost of unused lines, 12 CFR 249,
    policy inputs in `engine/config/liquidity_policy.json`) and the
    **ML Credit Limit** page (CES's machine-learning second opinion, trained
    offline with `python -m engine.ml.train_credit_limit_model`, plus the
    credit line management vs. ML agreement view). Full ML detail in `engine/ml/MODEL_CARD.md`.
  - **Acquisition channel review** also holds what used to be the
    **Acquisition Cost** page (CAC payback, a lifetime view kept separate from
    CEV; needs `Table23_Acquisition.csv` with `Acquisition Cost USD`).

- **Governance & Fairness** — the negative-control gate chart and table, the
  four-fifths test on score and treatment, the ML treatment fairness check
  (moved here from the ML page), and the suppression breakdown.
- **Downloads** — the five outputs (score file, worklist, leakage register,
  governance pack, ledger) as CSV/JSON, each built when its button is
  clicked. The ledger comes as a zipped CSV.
- **Strategy playbook** — what each strategy is, how it is sized, and its gates.

## Regenerating the sample zips

```bash
cd generator
python run.py --profile demo --out ./out/demo
python run.py --profile negative_control --out ./out/negative_control
cd ..
Compress-Archive -Path generator/out/demo/* -DestinationPath samples/demo_portfolio.zip -Force
Compress-Archive -Path generator/out/negative_control/* -DestinationPath samples/negative_control_portfolio.zip -Force
```

## Other ProfitInsight systems

The "Data loaded" strip under the header on every page links to the other systems, each its own deployed app
(`app/lib/other_systems.py`): the Rewards system (https://profitinsight-l1-rewards.streamlit.app)
and the Unused Credit Line system (https://profitinsight-unused-lines.streamlit.app), both on
100,000-customer books of their own. This combined entry point is deployed from branch
`feature/system-hub` at https://profitinsight-customer-economics.streamlit.app.

To rebuild the 100k sample:

```bash
python -m generator.run --profile demo --n 100000 --out <dir>/demo_100k
python -m engine.export_bundle --data <dir>/demo_100k --out <dir>/demo_portfolio_100k_bundle.zip --leverage-policy case_a_slr_category_iii --label "ProfitInsight 100,000-customer synthetic demo" --data-source synthetic
```

then split it into parts under 95 MB named `samples/demo_portfolio_100k_bundle.zip.part01`, `.part02`, ...
