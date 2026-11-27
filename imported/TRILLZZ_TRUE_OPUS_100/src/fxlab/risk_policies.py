"""Named risk policies. P0 is the unchanged baseline. SLEEVE_C is the owner-approved slow-horizon sleeve (2026-11-26),
sealed in outputs/risk_sleeve_c/RISK_SLEEVE_C_PREREGISTRATION.md (sha in RISK_SLEEVE_C_SEAL_SHA256.txt).

`check_policy_order` wraps fxlab.risk_controller.check_order (which is NOT modified) and adds the sleeve-only rules:
max open positions, minimum reward:risk, minimum holding period. Loading SLEEVE_C verifies the seal and refuses on
mismatch, so the limits cannot drift silently.
"""
import hashlib
import os

from fxlab import risk_controller as rc

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLEEVE_C_PRE = os.path.join(ROOT, "outputs", "risk_sleeve_c", "RISK_SLEEVE_C_PREREGISTRATION.md")
SLEEVE_C_SEAL = os.path.join(ROOT, "outputs", "risk_sleeve_c", "RISK_SLEEVE_C_SEAL_SHA256.txt")

BARS_PER_TRADING_DAY_M15 = 96

P0 = {"name": "P0", "per_trade": 12.50, "aggregate": 25.0, "daily": 50.0, "overall": 150.0, "notional_cap": 1000.0,
      "max_open_positions": None, "min_reward_risk": None, "min_hold_bars": None}

SLEEVE_C = {"name": "SLEEVE_C", "per_trade": 50.0, "aggregate": 150.0, "daily": 100.0, "overall": 300.0,
            "notional_cap": 5000.0, "max_open_positions": 3, "min_reward_risk": 3.0, "default_reward_risk": 4.0,
            "min_hold_bars": 5 * BARS_PER_TRADING_DAY_M15, "lot": 0.01}

REJECT_MAX_POSITIONS = 13
REJECT_REWARD_RISK = 14
REJECT_HOLD_TOO_SHORT = 15
REASONS = dict(rc.REASONS)
REASONS.update({13: "MAX_POSITIONS", 14: "REWARD_RISK_BELOW_MIN", 15: "HOLD_TOO_SHORT_FOR_SLEEVE"})


def verify_sleeve_c_seal():
    h = hashlib.sha256(open(SLEEVE_C_PRE, "rb").read()).hexdigest()
    if h not in open(SLEEVE_C_SEAL, encoding="utf-8").read():
        raise RuntimeError("Sleeve C preregistration hash mismatch: limits may have been edited after sealing")
    return h


def get_policy(name):
    if name == "P0":
        return dict(P0)
    if name == "SLEEVE_C":
        verify_sleeve_c_seal()
        return dict(SLEEVE_C)
    raise KeyError(name)


def check_policy_order(lots, stop_pips, target_pips, max_hold_bars, price, spec, state, policy):
    """state needs the risk_controller keys plus open_positions (int). Returns (reason_code, planned_risk_usd)."""
    if policy.get("max_open_positions") is not None and state.get("open_positions", 0) >= policy["max_open_positions"]:
        return REJECT_MAX_POSITIONS, 0.0
    if policy.get("min_reward_risk") is not None:
        if stop_pips <= 0 or target_pips + rc.EPS < policy["min_reward_risk"] * stop_pips:
            return (rc.REJECT_STOP_MISSING if stop_pips <= 0 else REJECT_REWARD_RISK), 0.0
    if policy.get("min_hold_bars") is not None and max_hold_bars < policy["min_hold_bars"]:
        return REJECT_HOLD_TOO_SHORT, 0.0
    limits = {k: policy[k] for k in ("per_trade", "aggregate", "daily", "overall", "notional_cap")}
    return rc.check_order(lots, stop_pips, price, spec, state, limits)


def default_target_pips(stop_pips, policy):
    return stop_pips * policy.get("default_reward_risk", policy.get("min_reward_risk") or 1.0)
