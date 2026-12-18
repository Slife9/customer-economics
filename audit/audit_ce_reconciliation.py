"""Rewards system vs Customer Economics: do the figures reconcile?

    python -m audit.audit_ce_reconciliation [--sample samples/portfolio_100k_accounts.parquet]
                                            [--scope samples/ce_card_scope_100k.parquet]

On the shared 100,000-customer portfolio, with the default assumptions:
1. every screened card belongs to a customer Customer Economics counts as
   losing money on the card, in strategy scope;
2. no protected, charged-off, 90+ days past due or card-closed customer is
   screened;
3. each screened card's profit test uses the Customer Economics card profit,
   to the cent;
4. screened cards <= Customer Economics card-loss customers, and their card
   loss (Customer Economics basis) <= the Customer Economics card loss.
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

from engine.rewards import assumptions as A, data as D, segments as SG  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=Path, default=ROOT / "samples" / "portfolio_100k_accounts.parquet")
    ap.add_argument("--scope", type=Path, default=ROOT / "samples" / "ce_card_scope_100k.parquet")
    a = ap.parse_args()
    t, meta = D.load_account_frame(a.sample)
    if not SG.ce_scoped(t):
        print(f"{a.sample.name}: not built with --ce-scope; nothing to reconcile")
        return 1
    cfg, _ = A.load()
    t = SG.assign(t, cfg)
    s = pd.read_parquet(a.scope).set_index("customer")
    sc = t.loc[t["screened"]]
    cust = sc["customer"].astype(str)
    rows = []

    def record(name, ok, detail=""):
        rows.append((name, bool(ok), detail))

    record("every screened card's customer loses money on the card in Customer Economics, in strategy scope",
           cust.map(s["card_loss"]).fillna(False).all(), f"{len(sc):,} screened cards")
    record("no customer outside Customer Economics strategy scope is screened",
           cust.map(s["in_strategy_scope"]).fillna(False).all(),
           f"{int((~s['in_strategy_scope']).sum()):,} customers out of scope")
    mine = sc.groupby(cust)["engine_nep"].sum()
    gap = float((mine - s["card_profit_12m"].reindex(mine.index)).abs().max()) if len(mine) else 0.0
    record("screened customers' card profit = Customer Economics card profit, to the cent", gap < 0.01,
           f"largest gap ${gap:,.4f}")
    n_ce = int(s["card_loss"].sum())
    usd_ce = float(s.loc[s["card_loss"], "card_profit_12m"].sum())
    record("screened cards <= Customer Economics card-loss customers", cust.nunique() <= n_ce,
           f"{cust.nunique():,} customers vs {n_ce:,}")
    usd = float(sc["engine_nep"].sum())
    record("screened card loss (Customer Economics basis) <= Customer Economics card loss", usd >= usd_ce - 0.01,
           f"${usd:,.0f} vs ${usd_ce:,.0f}")
    for name, ok, detail in rows:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))
    out = {"screened_cards": int(len(sc)), "screened_customers": int(cust.nunique()),
           "screened_card_profit_ce_basis": usd,
           "screened_fully_loaded_profit_incl_signup_bonus": float(sc["fully_loaded_profit"].sum()),
           "screened_signup_bonus": float(sc["signup_bonus"].sum()),
           "ce_card_loss_customers": n_ce, "ce_card_loss_usd": usd_ce, "all_pass": all(r[1] for r in rows)}
    print(json.dumps(out, indent=1))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
