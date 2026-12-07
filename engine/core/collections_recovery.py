"""Collections and recovery: customers already in default, set aside before
routing so that no strategy acts on them.

A customer 90+ days past due is in collections - the line is normally
blocked and the account belongs to the collections team. A customer 180+
days past due, or with a charge-off recorded in the trailing 12 months, is
charged off - the loss is final and only recoveries remain. Neither is a
profitability problem a strategy can fix: cutting the line, repricing it or
moving the customer to a cheaper channel recovers nothing.

Their losses are NOT removed. They stay in trailing-12-month NEP and in the
portfolio total, because the money was really lost. Routing gives the
below-cost ones the route "COLLECTIONS" instead of a strategy, so the
headline "annual loss to route" counts only losses a strategy can act on,
and every lever's population() drops them (see levers/base.py).

Unlike suppression (hardship, accommodation, SCRA), these customers are not
removed from the customer view: they are flagged, so their losses remain in
every portfolio total and in the routing summary on a line of their own.

Thresholds come from engine/config/collections_policy.json (defaults 90 and
180 days past due).
"""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "config" / "collections_policy.json"
CHARGE_OFF_TABLE = "Table8b_Charge_Off_And_Recovery.csv"

CHARGED_OFF = "CHARGED_OFF"
IN_COLLECTIONS = "IN_COLLECTIONS"
ROUTE = "COLLECTIONS"


class CollectionsPolicyViolation(Exception):
    """collections_policy.json is missing a threshold or the thresholds are
    out of order."""


def load_policy(path: Path = DEFAULT_POLICY_PATH) -> dict:
    policy = json.loads(path.read_text(encoding="utf-8"))
    for key in ("in_collections_days_past_due", "charge_off_days_past_due"):
        if not isinstance(policy.get(key), (int, float)) or policy[key] <= 0:
            raise CollectionsPolicyViolation(f"{path.name}: '{key}' must be a positive number of days")
    if policy["charge_off_days_past_due"] < policy["in_collections_days_past_due"]:
        raise CollectionsPolicyViolation(
            f"{path.name}: charge_off_days_past_due ({policy['charge_off_days_past_due']}) is below "
            f"in_collections_days_past_due ({policy['in_collections_days_past_due']})")
    return policy


def _charge_off_amounts(portfolio) -> pd.DataFrame | None:
    """Gross charge-off and recoveries recorded per customer, over every cycle
    the table covers. None when the bank did not supply the table."""
    co = portfolio.get(CHARGE_OFF_TABLE)
    if co is None:
        return None
    acct_to_cust = portfolio["Table2_Card_Account.csv"].set_index(
        "Masked Account Number")["Masked Customer Number"]
    co = co.assign(**{"Masked Customer Number": co["Masked Account Number"].map(acct_to_cust)})
    return (co.groupby("Masked Customer Number")
            .agg(gross_charge_off_usd=("Gross Charge Off Amount", "sum"),
                 recoveries_usd=("Recovery Amount", "sum"))
            .reset_index())


def flag(cv: pd.DataFrame, portfolio, policy: dict | None = None) -> pd.DataFrame:
    """Adds collections_status (CHARGED_OFF / IN_COLLECTIONS / ""),
    in_collections_recovery, and the customer's recorded gross charge-off
    and recoveries (NaN when the charge-off table was not supplied)."""
    policy = policy or load_policy()
    dpd = cv["latest_days_past_due"].fillna(0)
    charged_off = (cv["any_charged_off"].eq(True)
                   | (dpd >= policy["charge_off_days_past_due"]))
    in_collections = ~charged_off & (dpd >= policy["in_collections_days_past_due"])
    cv = cv.copy()
    cv["collections_status"] = np.select([charged_off, in_collections],
                                         [CHARGED_OFF, IN_COLLECTIONS], default="")
    cv["in_collections_recovery"] = charged_off | in_collections

    amounts = _charge_off_amounts(portfolio)
    if amounts is None:
        cv["gross_charge_off_usd"] = np.nan
        cv["recoveries_usd"] = np.nan
    else:
        cv = cv.merge(amounts, on="Masked Customer Number", how="left")
        cv[["gross_charge_off_usd", "recoveries_usd"]] = cv[
            ["gross_charge_off_usd", "recoveries_usd"]].fillna(0.0)
    return cv


def summary(cv: pd.DataFrame) -> dict:
    """The figures the executive summary reports on the collections line."""
    if "in_collections_recovery" not in cv.columns:
        return {"customers": 0, "charged_off": 0, "in_collections": 0, "nep_usd": 0.0,
                "below_cost": 0, "below_cost_loss_usd": 0.0, "gross_charge_off_usd": None, "recoveries_usd": None}
    c = cv[cv["in_collections_recovery"].fillna(False).astype(bool)]
    has_amounts = c["gross_charge_off_usd"].notna().any() if len(c) else False
    return {
        "customers": int(len(c)),
        "charged_off": int((c["collections_status"] == CHARGED_OFF).sum()),
        "in_collections": int((c["collections_status"] == IN_COLLECTIONS).sum()),
        "nep_usd": float(c["trailing_12m_net_economic_profit"].sum()),
        "below_cost": int(c["is_below_cost"].sum()),
        "below_cost_loss_usd": float(-c.loc[c["is_below_cost"], "trailing_12m_net_economic_profit"].sum()),
        "gross_charge_off_usd": float(c["gross_charge_off_usd"].sum()) if has_amounts else None,
        "recoveries_usd": float(c["recoveries_usd"].sum()) if has_amounts else None,
    }
