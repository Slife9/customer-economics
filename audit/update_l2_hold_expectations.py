"""Update the L2 acceptance expectations after the hold-for-risk-review group
(Dec 2026): routed credit-cost losses that pass the stretched test are held
(HOLD_LIMIT_RISK_REVIEW, $0) instead of being given an increase.

Only the L2 blocks of the expectations change. They are recomputed with the
spec's REFERENCE implementation (specs/lever_valuation_rebuild/
reference_lever_estimates.py) on the new pipeline outputs, so
audit/audit_lever_estimates.py still compares the engine with an independent
calculation. Every other lever's expectations are left exactly as they were,
and the audit's comparison of those levers is what shows they did not move.

    python audit/update_l2_hold_expectations.py --bundle-100k <new bundle zip>

Writes:
    specs/lever_valuation_rebuild/expected_values_after_population_fixes.json (L2 only)
    specs/lever_valuation_rebuild/L2_HOLD_GROUP_DELTAS.md
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.run import build_pipeline  # noqa: E402
from engine.core import leverage_capital as LEV  # noqa: E402
from app.lib.results_bundle import load_bundle_from_bytes  # noqa: E402
from audit.regenerate_lever_expectations import OUT_JSON, SPEC_DIR, _reference, _to_expected  # noqa: E402

OUT_MD = SPEC_DIR / "L2_HOLD_GROUP_DELTAS.md"


def _rows(name, before, after, counts):
    lines = [f"### {name}", "",
             "| Scenario | Total before | Total after | Change |", "|---|---:|---:|---:|"]
    for s in ("low", "base", "high"):
        b, a = before[s]["total"], after[s]["total"]
        lines.append(f"| {s} | {b:,.2f} | {a:,.2f} | {a - b:+,.2f} |")
    lines += ["", "Credit line worklist after the change: "
              + ", ".join(f"`{k}` {v:,}" for k, v in counts.items()), ""]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle-100k", default=str(Path(os.environ.get("TEMP", "/tmp"))
                                                 / "bundle_100k_v2.zip"))
    args = ap.parse_args()
    ref = _reference()
    A = json.loads((ROOT / "engine" / "config" / "lever_assumptions.json").read_text())
    exp = json.loads(OUT_JSON.read_text())

    demo = build_pipeline(ROOT / "generator" / "out" / "demo", LEV.DEFAULT_POLICY_NAME)
    p = Path(args.bundle_100k)
    r100, meta, _ = load_bundle_from_bytes(p.read_bytes(), p.name)

    md = ["# Credit line management: hold-for-risk-review group (Dec 2026)", "",
          "Routed credit-cost losses (`routed_lever == \"L2\"`) that pass the stretched test",
          "(peak utilisation >= 75%, 0 days past due, score >= 660) used to fall into",
          "`INCREASE_LIMIT`, because the stretched test ran before the routed test. They now",
          "form their own group, `HOLD_LIMIT_RISK_REVIEW`: no increase, no cut, a credit-risk",
          "review and balance-paydown outreach, worth $0 by construction. The increase",
          "components lose these customers; the decrease, reactivation and every other",
          "lever are unchanged.", "",
          "L2 expectations recomputed with the reference implementation",
          "(`audit/update_l2_hold_expectations.py`); other levers' expectations untouched.", ""]
    for key, label, res, cycles in (("fixture_5k_demo", "5k demo (Tier 1 regime)", demo, demo["n_cycles"]),
                                    ("fixture_100k_bundle", "100k bundle (Case A, SLR)", r100, meta.cycles)):
        new_l2 = _to_expected({"L2": ref.l2(res["customer_view"], res["worklists"]["L2"], A)})["L2"]
        counts = res["worklists"]["L2"]["action"].value_counts().to_dict()
        md += _rows(label, exp[key]["L2"], new_l2, counts)
        exp[key]["L2"] = new_l2
    exp["_provenance"]["L2_hold_group"] = ("L2 blocks recomputed by the reference implementation after "
                                           "the HOLD_LIMIT_RISK_REVIEW group (Dec 2026); "
                                           f"100k from {p.name}")
    OUT_JSON.write_text(json.dumps(exp, indent=1))
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"wrote {OUT_JSON}\nwrote {OUT_MD}")


if __name__ == "__main__":
    main()
