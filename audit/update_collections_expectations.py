"""Update the lever acceptance expectations after the collections-and-recovery
group (Dec 2026): customers 90+ days past due or charged off are dropped
from every lever's population, so every lever's worklist can shrink.

All six levers' blocks are recomputed with the spec's REFERENCE
implementation (specs/lever_valuation_rebuild/reference_lever_estimates.py)
on the new pipeline outputs, so audit/audit_lever_estimates.py still
compares the engine with an independent calculation.

    python audit/update_collections_expectations.py --bundle-100k <new bundle zip>

Writes:
    specs/lever_valuation_rebuild/expected_values_after_population_fixes.json
    specs/lever_valuation_rebuild/COLLECTIONS_GROUP_DELTAS.md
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
from engine.core import collections_recovery as COLL  # noqa: E402
from app.lib.results_bundle import load_bundle_from_bytes  # noqa: E402
from audit.regenerate_lever_expectations import OUT_JSON, SPEC_DIR, _headline, _reference, _to_expected  # noqa: E402

OUT_MD = SPEC_DIR / "COLLECTIONS_GROUP_DELTAS.md"
LEVERS = ("L1", "L2", "L3", "L4", "L5", "L6")


def _rows(name, before, after, res):
    s = COLL.summary(res["customer_view"])
    lines = [f"### {name}", "",
             f"Collections and recovery: {s['customers']:,} customers ({s['charged_off']:,} charged off, "
             f"{s['in_collections']:,} in collections), {s['below_cost']:,} of them below cost, "
             f"12-month NEP {s['nep_usd']:,.2f}.", "",
             "| Lever | Customers | Base before | Base after | Change |", "|---|---:|---:|---:|---:|"]
    for code in LEVERS:
        b, a = _headline(code, before[code]["base"]), _headline(code, after[code]["base"])
        lines.append(f"| {code} | {len(res['worklists'][code]):,} | {b:,.2f} | {a:,.2f} | {a - b:+,.2f} |")
    return lines + [""]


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

    md = ["# Collections and recovery group (Dec 2026)", "",
          "Customers 90 or more days past due (in collections) or charged off (180 or more",
          "days past due, or a charge-off in the trailing 12 cycles) are dropped from every",
          "lever's population (`Lever.strategy_pool`). Below-cost ones route to",
          "`COLLECTIONS`, not to a lever. Their losses stay in portfolio NEP.", "",
          "All lever expectations recomputed with the reference implementation",
          "(`audit/update_collections_expectations.py`).", ""]
    for key, label, res, cycles in (("fixture_5k_demo", "5k demo (Tier 1 regime)", demo, demo["n_cycles"]),
                                    ("fixture_100k_bundle", "100k bundle (Case A, SLR)", r100, meta.cycles)):
        new = _to_expected(ref.estimate_all(res["customer_view"], res["worklists"], cycles, A))
        md += _rows(label, exp[key], new, res)
        exp[key] = new
    exp["_provenance"]["collections_group"] = ("all lever blocks recomputed by the reference implementation "
                                               "after the collections-and-recovery group (Dec 2026); "
                                               f"100k from {p.name}")
    OUT_JSON.write_text(json.dumps(exp, indent=1))
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"wrote {OUT_JSON}\nwrote {OUT_MD}")


if __name__ == "__main__":
    main()
