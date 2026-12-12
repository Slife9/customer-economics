"""Each selected card's value from the four strategies, for the customer table
on The four strategies (unused_lines_app/lib/customer_table.py).

All four strategies count, as if they go ahead (the user's choice, Dec 2026):
the dormant-card actions awaiting decision and Strategy 4 as well as the base
plan. Per account, from one levers.run and strategies.run (the engine's own
per-account effects; nothing in the engine changes):

- each strategy step's stand-alone effect (strategies.run);
- an overlap line for a card that gets both a limit cut and an engagement
  offer: the two valued together (levers.value, as strategies.summary values
  the approved steps together) minus their stand-alone effects;
- year 1: each step's value times its lever's year-1 share (config `timing`);
  the overlap takes the engagement campaign's share.

Summed over the cards, the full yearly values are the strategies summary's
total potential, and each step's column is that step's stand-alone value.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from engine.unused_lines import levers as L, strategies as ST

OVERLAP = "overlap"
CAMPAIGN = "engagement_campaign"


def steps(cfg: dict) -> list[tuple[str, str, dict]]:
    """(strategy key, step key, step definition) in the strategies' order."""
    return [(k, s["key"], s) for k in cfg["strategies"]["order"] for s in cfg["strategies"]["definitions"][k]["steps"]]


def step_id(key: str, step: str) -> str:
    return f"{key}:{step}"


def year1_share(cfg: dict, s: dict) -> float:
    return float(cfg["timing"][s["levers"][0]]["year1_share"])


def compute(f: pd.DataFrame, cfg: dict, scenario: str, multiplier: float = 1.0) -> pd.DataFrame:
    """One row per selected card: per step v: (annual value), cp: (card
    profit change), dd: (lower expected drawdown loss), t: (targeted); the
    overlap line; the line after a cut (new_line, cut); the engagement
    response rate; full (annual) and year1 totals."""
    res = L.run(f, cfg, scenario, multiplier)
    sr = ST.run(res, cfg)
    g, sel, P, scope = res["frame"], res["selection"], res["params"], res["scope"]
    idx = f.index[f["screened"]]
    out = {}
    joint = pd.DataFrame(0.0, index=g.index, columns=["headline_value", "card_profit_change", "drawdown_change"])
    dec = pd.Series(False, index=g.index)
    camp = pd.Series(False, index=g.index)
    full = pd.Series(0.0, index=idx)
    year1 = pd.Series(0.0, index=idx)
    for key, step, s in steps(cfg):
        v = sr["steps"][(key, step)]
        e, t, sid = v["effect"], v["targeted"], step_id(key, step)
        out[f"v:{sid}"] = e["headline_value"].reindex(idx)
        out[f"cp:{sid}"] = e["card_profit_change"].reindex(idx)
        out[f"dd:{sid}"] = -e["drawdown_change"].reindex(idx)
        out[f"t:{sid}"] = t.reindex(idx, fill_value=False)
        full += out[f"v:{sid}"]
        year1 += out[f"v:{sid}"] * year1_share(cfg, s)
        # Valued together, as strategies.summary values the approved steps.
        if s.get("warning") or any(lv in L.EXTRA_LEVERS for lv in s["levers"]):
            continue
        if any(lv in ST.DECREASE_LEVERS for lv in s["levers"]):
            dec |= t
        elif CAMPAIGN in s["levers"]:
            camp |= t
        else:
            continue
        joint += e[joint.columns]
    core = L.value(g, cfg, sel.assign(decrease=sel["decrease"] & dec, campaign=sel["campaign"] & camp,
                                      closure=False), P, {"decrease": True, "campaign": True})
    over = (core[joint.columns].where(scope, 0.0) - joint).reindex(idx)
    out[f"v:{OVERLAP}"] = over["headline_value"]
    out[f"cp:{OVERLAP}"] = over["card_profit_change"]
    out[f"dd:{OVERLAP}"] = -over["drawdown_change"]
    out[f"t:{OVERLAP}"] = (dec & camp).reindex(idx, fill_value=False)
    full += out[f"v:{OVERLAP}"]
    year1 += out[f"v:{OVERLAP}"] * float(cfg["timing"][CAMPAIGN]["year1_share"])
    frame = pd.DataFrame(out, index=idx)
    frame["full"] = full
    frame["year1"] = year1
    frame["new_line"] = sel["new_line"].reindex(idx)
    frame["cut"] = sel["cut"].reindex(idx)
    frame["response"] = P["response"].reindex(idx)
    frame["in_scope"] = scope.reindex(idx, fill_value=False)
    # float32 keeps one scenario at ~7 MB in the shared cache (state.accounts)
    floats = frame.select_dtypes("float64").columns
    frame[floats] = frame[floats].astype("float32")
    return frame


def strategy_values(frame: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Per card and strategy: the sum of its steps (the overlap goes to
    Strategy 2, the engagement offer); NaN where the strategy reaches no step."""
    out = {}
    for key in cfg["strategies"]["order"]:
        ids = [step_id(key, s["key"]) for s in cfg["strategies"]["definitions"][key]["steps"]]
        v = sum(frame[f"v:{i}"] for i in ids)
        hit = frame[[f"t:{i}" for i in ids]].any(axis=1)
        if key == "re_engage":
            v = v + frame[f"v:{OVERLAP}"]
        out[key] = v.where(hit)
    return pd.DataFrame(out)


def main_strategy(frame: pd.DataFrame, cfg: dict) -> pd.Series:
    """The strategy worth the most for each card; "" when none reaches it."""
    sv = strategy_values(frame, cfg)
    return sv.fillna(-np.inf).idxmax(axis=1).where(sv.notna().any(axis=1), "")
