"""Unused-line module assumptions: the agreed regulatory settings and the
workbook's inputs, editable in session.

config/unused_line_assumptions.json  agreed working assumptions (brief s.2,
                                     OPEN_DECISIONS flags, segment rules)
config/workbook_model.json           the Unused Line RWA Scenario Model's
                                     inputs and Dashboard figures, extracted by
                                     extract_workbook.py (sha256 recorded)

No rate is written in code: every number the module uses comes from these two
files, and load() refuses a configuration that breaks an agreed rule (a 0% CCF
on a card line, a weight outside 0-150%, a missing segment).
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path

CONFIG_DIR = Path(__file__).parent / "config"
ASSUMPTIONS = CONFIG_DIR / "unused_line_assumptions.json"
WORKBOOK = CONFIG_DIR / "workbook_model.json"
WORKBOOK_SEGMENTS = ["dormant", "sock_drawer", "transactors", "deteriorating", "relationship"]
SEGMENTS = ["deteriorating", "relationship", "dormant", "sock_drawer", "transactors", "unassigned"]
SCENARIOS = ["conservative", "base", "aggressive"]
CATEGORY_I_III = "category_I_III"


class AssumptionsError(ValueError):
    pass


def load(path: Path | str | None = None, workbook_path: Path | str | None = None) -> tuple[dict, str]:
    """Returns (config, sha256 of the two files). The workbook model is under
    config["workbook"]."""
    p, w = Path(path) if path else ASSUMPTIONS, Path(workbook_path) if workbook_path else WORKBOOK
    raw, wraw = p.read_bytes(), w.read_bytes()
    cfg = json.loads(raw)
    cfg["workbook"] = json.loads(wraw)
    validate(cfg)
    return cfg, hashlib.sha256(raw + wraw).hexdigest()


def validate(cfg: dict) -> None:
    cap = cfg["capital"]
    if cap["ccf_unused_card_lines"] <= 0 or cap.get("zero_ccf_allowed_for_cards"):
        raise AssumptionsError("a card line may never receive a 0% CCF (brief s.2.1)")
    for k in ["risk_weight_transactor", "risk_weight_non_transactor",
              "risk_weight_dormant_zero_balance", "risk_weight_non_qualifying_retail"]:
        if not 0 < cap[k] <= 1.5:
            raise AssumptionsError(f"capital.{k} = {cap[k]} outside (0, 1.5]")
    for k in ["capital_ratio", "cost_of_equity"]:
        if not 0 < cap[k] < 1:
            raise AssumptionsError(f"capital.{k} = {cap[k]} outside (0, 1)")
    bp = cfg["bank_profile"]
    if bp["apply_to"] not in bp["apply_to_options"]:
        raise AssumptionsError(f"bank_profile.apply_to {bp['apply_to']!r} not in {bp['apply_to_options']}")
    if bp["bank_category"] not in bp["bank_category_options"]:
        raise AssumptionsError(f"bank_profile.bank_category {bp['bank_category']!r} not recognised")
    leq = cfg["drawdown_risk"]["leq_by_segment"]
    missing = [s for s in WORKBOOK_SEGMENTS if s not in leq]
    if missing:
        raise AssumptionsError(f"drawdown_risk.leq_by_segment missing {missing}")
    dr = cfg["drawdown_risk"]
    if dr["pd_basis"] != "annual":
        raise AssumptionsError("drawdown loss uses annual PD only (brief s.2.4)")
    if dr["missing_pd"] != "segment_average":
        raise AssumptionsError("a missing PD is imputed from the segment average; it never means zero risk")
    if dr["leq_source"] not in dr["leq_source_options"]:
        raise AssumptionsError(f"drawdown_risk.leq_source {dr['leq_source']!r} not in {dr['leq_source_options']}")
    co = cfg["costs"]
    if co["fixed_cost_basis"] not in co["fixed_cost_basis_options"]:
        raise AssumptionsError(f"costs.fixed_cost_basis {co['fixed_cost_basis']!r} not in {co['fixed_cost_basis_options']}")
    sc = cfg["screen"]
    if sc.get("profit_basis", "customer_economics") not in sc.get("profit_basis_options", ["customer_economics"]):
        raise AssumptionsError(f"screen.profit_basis {sc.get('profit_basis')!r} not in {sc.get('profit_basis_options')}")
    bb = cfg["balance_basis"]
    for k in ["screen", "cost", "lever_values"]:
        if bb[k] not in bb[f"{k}_options"]:
            raise AssumptionsError(f"balance_basis.{k} {bb[k]!r} not in {bb[f'{k}_options']}")
    wn = cfg["warning"]
    sh = wn["response_shares"]
    if any(v < 0 for v in sh.values()) or sum(sh.values()) > 1:
        raise AssumptionsError(f"warning.response_shares must be >= 0 and add up to at most 1: {sh}")
    if wn["min_use_to_reset"] not in wn["min_use_to_reset_options"]:
        raise AssumptionsError(f"warning.min_use_to_reset {wn['min_use_to_reset']!r} not recognised")
    if any("fee" in k.lower() for k in wn):
        raise AssumptionsError("the warning step can never carry a fee (inactivity fees are prohibited, Reg Z 1026.52(b))")
    st = cfg["strategies"]
    known = set(cfg["levers"]["system_mode"]["lever_by_segment"].values()) | {
        "dormant_closure", "engagement_campaign", "suppress_automatic_increases", "non_reissue_expired_dormant"}
    for key in st["order"]:
        d = st["definitions"][key]
        for s in [d] + d["steps"]:
            if s.get("status", d["status"]) not in st["status_options"]:
                raise AssumptionsError(f"strategies.{key}: status {s.get('status')!r} not in {st['status_options']}")
        for s in d["steps"]:
            if set(s["levers"]) - known or set(s["segments"] or []) - set(SEGMENTS):
                raise AssumptionsError(f"strategies.{key}.{s['key']}: unknown lever or segment")
    rc = cfg["treatment"]["reason_codes"]
    unknown = sorted(set(cfg["treatment"]["reason_by_lever"].values()) - set(rc))
    if unknown:
        raise AssumptionsError(f"treatment.reason_by_lever uses codes without a notice rule: {unknown}")
    if cfg["segments"]["order"] != SEGMENTS:
        raise AssumptionsError(f"segments.order must be {SEGMENTS}")
    wb = cfg["workbook"]
    for scn in SCENARIOS:
        for lever, by_seg in wb["levers"][scn].items():
            if set(by_seg) != set(WORKBOOK_SEGMENTS):
                raise AssumptionsError(f"workbook levers {scn}.{lever} must cover {WORKBOOK_SEGMENTS}")


def liquidity_applies(cfg: dict) -> bool:
    """Brief s.2.3: Category I-III banks by default; every bank under all_banks."""
    bp = cfg["bank_profile"]
    return bp["apply_to"] == "all_banks" or bp["bank_category"] == CATEGORY_I_III


def annual_capital_cost_rate(cfg: dict) -> float:
    """Capital ratio x cost of equity (10.5% x 12% = 1.26% of RWA a year)."""
    return cfg["capital"]["capital_ratio"] * cfg["capital"]["cost_of_equity"]


def label(cfg: dict) -> str:
    return cfg["_label"]


def with_overrides(cfg: dict, overrides: dict) -> dict:
    """A validated copy of `cfg` with nested overrides, e.g.
    {"capital": {"risk_weight_dormant_zero_balance": 0.45}}. Session-only:
    nothing is written back to the config files."""
    out = copy.deepcopy(cfg)

    def merge(dst, src, path):
        for k, v in src.items():
            if k not in dst:
                raise AssumptionsError(f"unknown assumption {'.'.join(path + [k])}")
            if isinstance(v, dict) and isinstance(dst[k], dict):
                merge(dst[k], v, path + [k])
            else:
                dst[k] = v
    merge(out, overrides, [])
    validate(out)
    return out
