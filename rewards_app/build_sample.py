"""Build the app's bundled 100,000-customer sample.

    python -m rewards_app.build_sample

Generates the reward_stress profile at 100,000 customers (default seed) into
generator/out/reward_stress_100k unless it is already there, builds the
account frame from the engine's ledger, and writes it to
samples/reward_stress_100k_accounts.parquet. The raw tables are far too large
for the repo (generator/out/ is git-ignored); the account frame is all the
app needs. Takes several minutes.

    python -m rewards_app.build_sample --out <demo 100k portfolio> \
        --sample samples/portfolio_100k_accounts.parquet --profile demo \
        --ce-scope samples/ce_card_scope_100k.parquet

builds the default sample (Dec 2026): the same 100,000 customers as
Customer Economics, with its card scope joined (ce_in_scope, ce_group), so
the screen keeps only cards Customer Economics counts as losing money, in
strategy scope (engine/rewards/segments.py). The scope file is written on
feature/system-hub by tools/export_ce_card_scope.py.
"""
from __future__ import annotations
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.rewards import data as D  # noqa: E402

N = 100_000
SEED = 20260921
OUT = ROOT / "generator" / "out" / "reward_stress_100k"
SAMPLE = ROOT / "samples" / "reward_stress_100k_accounts.parquet"


def generate(out: Path, n: int = N, seed: int = SEED) -> None:
    subprocess.run([sys.executable, "-W", "ignore", "-m", "generator.run", "--profile", "reward_stress",
                    "--n", str(n), "--seed", str(seed), "--out", str(out)], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)


def join_ce_scope(t, scope_path: Path) -> dict:
    """Adds ce_in_scope and ce_group per card account. Refuses a scope file
    from another portfolio: every card's customer must be in it, and each
    customer's card profit must equal the sum of their cards' engine_nep."""
    import json
    import pandas as pd
    import pyarrow.parquet as pq
    s = pd.read_parquet(scope_path).set_index("customer")
    cust = t["customer"].astype(str)
    missing = set(cust) - set(s.index)
    if missing:
        raise SystemExit(f"--ce-scope is from another portfolio: {len(missing):,} card customers are not in it")
    mine = t.groupby(cust)["engine_nep"].sum()
    gap = (mine - s["card_profit_12m"].reindex(mine.index)).abs().max()
    if not gap < 0.01:
        raise SystemExit(f"--ce-scope card profit differs from this portfolio's engine_nep by up to ${gap:,.2f}")
    t["ce_in_scope"] = cust.map(s["in_strategy_scope"]).astype(bool).to_numpy()
    t["ce_group"] = cust.map(s["group"]).fillna("").astype(str).to_numpy()
    return json.loads(pq.read_schema(scope_path).metadata[b"ce_card_scope"])


def build(data_dir: Path, path: Path, n: int = N, seed: int = SEED, profile: str = "reward_stress",
          ce_scope: Path | None = None) -> dict:
    t, meta = D.account_frame(data_dir)
    if ce_scope:
        meta["ce_scope"] = join_ce_scope(t, ce_scope)
    manifest = data_dir / "build_manifest.json"
    meta.update({"data_dir": data_dir.relative_to(ROOT).as_posix() if data_dir.is_relative_to(ROOT) else str(data_dir),
                 "profile": profile, "customers": n, "seed": seed,
                 "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.exists() else None})
    D.save_account_frame(t, meta, path)
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--sample", type=Path, default=SAMPLE)
    ap.add_argument("--regenerate", action="store_true", help="regenerate even if --out already has a build")
    ap.add_argument("--profile", default="reward_stress", help="generator profile of --out")
    ap.add_argument("--ce-scope", type=Path, help="the Customer Economics card scope file of the same portfolio")
    a = ap.parse_args()
    if a.regenerate or not (a.out / "build_manifest.json").exists():
        print(f"Generating reward_stress, {N:,} customers -> {a.out}", flush=True)
        generate(a.out)
    meta = build(a.out, a.sample, profile=a.profile, ce_scope=a.ce_scope)
    print(f"Wrote {a.sample} - {meta['accounts']:,} card accounts, {meta['first']} to {meta['last']}, "
          f"{a.sample.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
