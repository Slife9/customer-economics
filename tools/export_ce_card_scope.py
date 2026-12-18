"""Export the Customer Economics card scope: one row per customer, for the
Rewards and Unused Credit Line systems.

    python -m tools.export_ce_card_scope --out samples/ce_card_scope_100k.parquet

Reads the bundled 100,000-customer results (app/lib/sample.py) unless --bundle
names another results bundle. Nothing is re-derived: every column is read from
the loaded results, with the same groups the Executive summary counts
(app/lib/exclusions.py).

Columns
    customer               Masked Customer Number
    group                  why the customer is in no strategy (an
                           exclusions.GROUPS key: hardship, accommodation-plan,
                           scra, charged-off, collections, card-closed-other,
                           card-closed), empty when in strategy scope
    in_strategy_scope      True when group is empty
    card_profit_12m        card net economic profit, trailing 12 months
                           (customer view card_only_net_economic_profit)
    relationship_profit_12m  card + deposit + loan, trailing 12 months
    card_loss              in strategy scope and card_profit_12m < 0: the
                           cards the other two systems may work on
    below_cost             in strategy scope and below cost after deposits
                           and loans (the Executive summary's loss-making
                           customers)
    in_L1, in_L3, in_L5    on the rewards, pricing and retention worklists
                           (the Unused Credit Line system flags work it
                           should coordinate with)

The other systems screen only card_loss customers, so every card they count
is one Customer Economics counts as losing money on the card, and protected,
charged-off, 90+ days past due and card-closed customers are never in them.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.lib import exclusions as EX  # noqa: E402
from app.lib import results_bundle as RB  # noqa: E402

C = "Masked Customer Number"


def scope_frame(result: dict) -> pd.DataFrame:
    cv = result["customer_view"]
    cols = [C, "card_net", EX.NEP]
    ex = EX.excluded_customers(result, [C])
    every = EX.all_customers(result, cols)
    out = pd.DataFrame({"customer": every[C].astype(str).to_numpy(),
                        "card_profit_12m": every["card_net"].astype(float).to_numpy(),
                        "relationship_profit_12m": every[EX.NEP].astype(float).to_numpy()})
    grp = ex.set_index(ex[C].astype(str))["group"]
    out["group"] = out["customer"].map(grp).fillna("").astype(str)
    out["in_strategy_scope"] = out["group"].eq("")
    out["card_loss"] = out["in_strategy_scope"] & (out["card_profit_12m"] < 0)
    below = cv.loc[cv["is_below_cost"].astype(bool), C].astype(str)
    out["below_cost"] = out["in_strategy_scope"] & out["customer"].isin(set(below))
    for code in ["L1", "L3", "L5"]:
        wl = result["worklists"].get(code)
        ids = set(wl[C].astype(str)) if wl is not None and len(wl) else set()
        out[f"in_{code}"] = out["customer"].isin(ids)
    if out["customer"].duplicated().any():
        raise ValueError("a customer appears twice in the scope frame")
    return out[["customer", "group", "in_strategy_scope", "card_profit_12m", "relationship_profit_12m",
                "card_loss", "below_cost", "in_L1", "in_L3", "in_L5"]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--bundle", type=Path, nargs="*", help="results bundle file or its numbered parts "
                    "(default: the bundled 100,000-customer sample)")
    a = ap.parse_args()
    if a.bundle:
        parts, name = sorted(a.bundle), a.bundle[0].name.split(".part")[0]
    else:
        from app.lib import sample
        parts, name = sample.parts(), sample.NAME
    result, meta, _ = RB.load_bundle_from_bytes(b"".join(p.read_bytes() for p in parts), name)
    f = scope_frame(result)
    ex = EX.summary(result)
    # The file must agree with the Executive summary before anyone uses it.
    checks = {"customers": (len(f), ex["total"]), "in_scope": (int(f["in_strategy_scope"].sum()), ex["in_scope"]),
              "below_cost": (int(f["below_cost"].sum()), ex["below_cost"])}
    bad = {k: v for k, v in checks.items() if v[0] != v[1]}
    if bad:
        raise SystemExit(f"scope file does not match the Executive summary: {bad}")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    info = {"source_bundle": name, "portfolio": getattr(meta, "portfolio_label", ""),
            "customers": len(f), "in_strategy_scope": int(f["in_strategy_scope"].sum()),
            "card_loss": int(f["card_loss"].sum()),
            "card_loss_usd": float(f.loc[f["card_loss"], "card_profit_12m"].sum()),
            "below_cost": int(f["below_cost"].sum()),
            "groups": {k: int(v) for k, v in f.loc[~f["in_strategy_scope"], "group"].value_counts().items()}}
    import pyarrow as pa
    import pyarrow.parquet as pq
    table = pa.Table.from_pandas(f, preserve_index=False)
    table = table.replace_schema_metadata({**(table.schema.metadata or {}),
                                           b"ce_card_scope": json.dumps(info).encode()})
    pq.write_table(table, a.out, compression="zstd")
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
