# ProfitInsight Customer Economics System — App

A Streamlit front end over `engine/`. Upload a zipped portfolio, it runs the
full pipeline (data contract → ledger → customer view → suppression →
routing → six levers → governance), and shows the result as an executive
summary, a per-lever strategy section, a per-customer drill-down, and the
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
   ARCHITECTURE.md §8a). To analyse another portfolio, switch to the
   **Analyst view** and upload a zip in the sidebar —
   `samples/demo_portfolio.zip` is ready to go. Neither the sample nor the
   5k upload currently demos the negative-control gate; to see
   that, run `python -m engine.run --compare-to <control_dir>` or export a
   bundle with `--compare-to` and load it (`samples/negative_control_portfolio.zip`
   is the matching control for the raw `demo_portfolio.zip`).

The **ML second opinion** tab of the L2 page needs a trained model bundle to populate -
`engine/ml/artifacts/credit_limit_model_bundle.joblib` is already committed,
so no extra step is needed to try it. To retrain (e.g. after a feature
change), run `python -m engine.ml.train_credit_limit_model` - see
`engine/ml/MODEL_CARD.md`.

For a portfolio too large to upload or re-run here (see ARCHITECTURE.md
§8a), use **"Load pre-computed results (.zip)"** in the sidebar instead,
below the normal upload — it loads a bundle exported locally with
`python -m engine.export_bundle`, with no re-analysis needed.

## What to upload

A zip of a portfolio folder as produced by `generator/run.py` — i.e. the
contents of `generator/out/demo/` (or any folder with `Table1_Customer.csv`,
`Table2_Card_Account.csv`, etc. at its root, or one level deep inside the
zip). The `_ground_truth/` folder can be included or left out — the app
never reads it either way; it only uses it, if present, to check the
negative control gate's "zero planted defects" assertion.

## Pages

Two views (sidebar switch). The **Executive view** (default) shows four
pages: Home, Portfolio Economics, Strategy Overview, Governance & Fairness.
The **Analyst view** shows every page below, grouped, and the upload / bundle
controls on Home. `app/Home.py` is the entrypoint: it builds the sidebar
(view switch, links to the other systems), loads the 100k sample when nothing
else is loaded, and runs the navigation from `app/lib/nav.py`:

**Overview**
- **Home** — upload, run, executive summary (KPIs, revenue/cost waterfall,
  CEV band distribution, the card-only-vs-relationship-view finding).
- **Portfolio Economics** — the three measured-not-assumed quantities, cost
  waterfall, product mix, NEP by segment and score band, full customer table.

**Strategies**
- **Strategy Overview** (formerly Levers & Strategy) — all six levers at a
  glance with base value and low–high range, the sequencing roadmap, and a
  customer lookup across every lever.
- **L1–L6 lever pages** — one page per lever (what it does, who is in scope,
  what it could be worth, assumptions, what-if explorer, how it's calculated,
  regulation, and a customer drill-down with admin review notes).
  - **L2 Credit Lines & Unused-Line Cost** also holds what used to be the
    **Liquidity** page (regulatory liquidity cost of unused lines, 12 CFR 249,
    policy inputs in `engine/config/liquidity_policy.json`) and the
    **ML Credit Limit** page (CES's machine-learning second opinion, trained
    offline with `python -m engine.ml.train_credit_limit_model`, plus the
    L2-vs-ML agreement view). Full ML detail in `engine/ml/MODEL_CARD.md`.
  - **L6 Channel Quality Review** also holds what used to be the
    **Acquisition Cost** page (CAC payback, a lifetime view kept separate from
    CEV; needs `Table23_Acquisition.csv` with `Acquisition Cost USD`).

**Governance & Outputs**
- **Governance & Fairness** — the negative-control gate chart and table, the
  four-fifths test on score and treatment, the ML treatment fairness check
  (moved here from the ML page), and the suppression breakdown.
- **Downloads** — the five outputs (score file, worklist, leakage register,
  governance pack, ledger) as CSV/JSON, each built when its button is
  clicked. The ledger comes as a zipped CSV.

**Reference**
- **Lever Playbook** — what each lever is, how it is sized, and its gates.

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

Every page's sidebar, and the Home page, link to the other systems, each its own deployed app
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
