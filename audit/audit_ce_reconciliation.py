"""Unused Credit Line system vs Customer Economics: do the figures reconcile?

    python -m audit.audit_ce_reconciliation [--dataset portfolio]

On the shared 100,000-customer portfolio (samples/unused_lines/portfolio,
built with --ce-scope), with the default assumptions:
1. every screened card belongs to a customer Customer Economics counts as
   losing money on the card, in strategy scope;
2. no protected, charged-off, 90+ days past due or card-closed customer is
   screened;
3. each screened customer's card profit here equals the Customer Economics
   card profit, to the cent;
4. screened cards <= Customer Economics card-loss customers, and the screened
   card loss <= the Customer Economics card loss.
Exits 1 if any check fails.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.unused_lines import assumptions as A, data as D, segments as SG  # noqa: E402

C = "Masked Customer Number"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="portfolio")
    a = ap.parse_args()
    d = ROOT / "samples" / "unused_lines" / a.dataset
    acc, meta = D.load_account_frame(d / "accounts.parquet")
    ev = pd.read_parquet(d / "engine_view.parquet").set_index(C)
    if "ce_card_profit" not in ev:
        print(f"{a.dataset}: not built with --ce-scope; nothing to reconcile")
        return 1
    cfg, _ = A.load()
    acc = acc.copy()
    acc["protected"] = acc["customer"].map(ev["protected"]).fillna(False).astype(bool)
    acc["suppression_reason"] = acc["customer"].map(ev["suppression_reason"]).fillna("")
    f = SG.build(acc, meta, cfg)
    sc = f.loc[f["screened"]]
    ce_loss = ~ev["protected"] & (ev["ce_card_profit"] < 0)
    rows = []

    def record(name, ok, detail=""):
        rows.append((name, bool(ok), detail))

    record("every screened card's customer loses money on the card in Customer Economics, in strategy scope",
           sc["customer"].map(ce_loss).fillna(False).all(),
           f"{len(sc):,} screened cards")
    record("no customer outside Customer Economics strategy scope is screened", not sc["protected"].any(),
           f"{int(ev['protected'].sum()):,} customers out of scope")
    mine = sc.groupby("customer")["card_profit"].sum()
    gap = float((mine - ev["ce_card_profit"].reindex(mine.index)).abs().max()) if len(mine) else 0.0
    record("screened customers' card profit = Customer Economics card profit, to the cent", gap < 0.01,
           f"largest gap ${gap:,.4f}")
    n_ce, usd_ce = int(ce_loss.sum()), float(ev.loc[ce_loss, "ce_card_profit"].sum())
    record("screened cards <= Customer Economics card-loss customers", sc["customer"].nunique() <= n_ce,
           f"{sc['customer'].nunique():,} customers vs {n_ce:,}")
    usd = float(sc["card_profit"].sum())
    record("screened card loss <= Customer Economics card loss", usd >= usd_ce - 0.01,
           f"${usd:,.0f} vs ${usd_ce:,.0f}")
    for name, ok, detail in rows:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))
    out = {"dataset": a.dataset, "screened_cards": int(len(sc)), "screened_customers": int(sc["customer"].nunique()),
           "screened_card_profit": usd, "ce_card_loss_customers": n_ce, "ce_card_loss_usd": usd_ce,
           "all_pass": all(r[1] for r in rows)}
    print(json.dumps(out, indent=1))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
