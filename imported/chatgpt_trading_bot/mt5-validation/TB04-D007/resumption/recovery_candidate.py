"""Offline receipt validation. The caller supplies an authenticated authority view.

This module has no authority issuer, local witness, submitter, or terminal integration.
Attested means verified by the caller's transport, never a field read from the payload.
"""
import hashlib
import json
import re


class Hold(Exception):
    pass


def need(ok, reason):
    if not ok:
        raise Hold(reason)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:/-]{1,128}", value)


def intent_key(scope, position, episode):
    need(all(identifier(x) for x in (scope, position, episode)), "invalid intent identity")
    return "close:" + digest([scope, position, episode])


def review(view, intent, *, authenticated, challenge, checkpoint, trusted_now_ms, max_age_ms=1000):
    """Return an observation, with new risk fenced in every recovery outcome."""
    need(authenticated is True and isinstance(view, dict) and checkpoint is not None,
         "trusted authority and non-rollback checkpoint required")
    need(isinstance(challenge, str) and bool(challenge) and view.get("challenge") == challenge,
         "response not bound to current request")
    need(all(integer(n) for n in (trusted_now_ms, max_age_ms, view.get("issued_ms"))),
         "invalid authority clock")
    need(0 <= trusted_now_ms - view["issued_ms"] <= max_age_ms, "stale or future authority response")
    needed = ("scope", "position", "episode", "side", "requested_units", "before_units", "created_ms")
    need(isinstance(intent, dict) and all(k in intent for k in needed), "missing recorded intent")
    key = intent_key(intent["scope"], intent["position"], intent["episode"])
    need(view.get("scope") == intent["scope"] and view.get("position") == intent["position"],
         "authority scope or position mismatch")
    need(intent["side"] in ("buy", "sell") and integer(intent["requested_units"], 1)
         and integer(intent["before_units"], intent["requested_units"]) and integer(intent["created_ms"]),
         "bad recorded intent")
    epoch = view.get("epoch")
    seq = view.get("sequence")
    need(isinstance(checkpoint, dict) and identifier(epoch) and epoch == checkpoint.get("epoch")
         and integer(seq) and integer(checkpoint.get("sequence")), "authority lineage unknown")
    need(seq >= checkpoint["sequence"], "authority history rewound")
    body = {k: v for k, v in view.items() if k not in ("challenge", "issued_ms")}
    head = digest(body)
    if seq == checkpoint["sequence"]:
        need(head == checkpoint.get("digest"), "authority history forked")
    else:
        # The authenticated adapter must verify this ancestry proof against
        # the retained checkpoint before setting authenticated=True.
        need(view.get("ancestor") == checkpoint.get("digest") and isinstance(view.get("ancestor"), str),
             "advanced cursor does not attest retained ancestry")
    need(view.get("complete") is True and integer(view.get("through_ms"), intent["created_ms"])
         and view["through_ms"] <= view["issued_ms"], "incomplete or invalid coverage")
    position = view.get("remaining_units")
    need(integer(position), "missing remaining position")
    if position:
        need(view.get("position_side") == ("long" if intent["side"] == "sell" else "short"),
             "residual position direction mismatch")
    record = view.get("record")
    if record is None:
        need(position == intent["before_units"], "position changed with no intent receipt")
        return {"state": "HOLD_MISSING_RECEIPT", "remaining_units": position, "new_risk": False}
    need(isinstance(record, dict) and record.get("intent") == key and record.get("side") == intent["side"]
         and record.get("requested_units") == intent["requested_units"], "receipt does not bind recorded intent")
    need(isinstance(record.get("fills"), list), "invalid fill list")
    deals = {}
    for fill in record["fills"]:
        need(isinstance(fill, dict) and identifier(fill.get("execution")) and integer(fill.get("units"), 1)
             and integer(fill.get("price_points"), 1) and integer(fill.get("fee_cents"))
             and integer(fill.get("ms"), intent["created_ms"]) and fill["ms"] <= view["through_ms"],
             "invalid fill")
        old = deals.setdefault(fill["execution"], fill)
        need(old == fill, "conflicting execution ID")
    filled = sum(fill["units"] for fill in deals.values())
    fees = sum(fill["fee_cents"] for fill in deals.values())
    need(filled <= intent["requested_units"] and position == intent["before_units"] - filled,
         "receipts do not reconcile to remaining exposure")
    status = record.get("status")
    if status == "filled":
        need(filled == intent["requested_units"], "filled status with missing quantity")
        state = "FLAT_CONFIRMED" if position == 0 else "RESIDUAL_REVIEW"
    elif status == "partial":
        need(0 < filled < intent["requested_units"], "partial status with invalid quantity")
        state = "HOLD_PARTIAL"
    elif status in ("accepted", "unknown"):
        need(filled == 0, "unsettled status inconsistent with fills")
        state = "HOLD_UNSETTLED"
    elif status in ("rejected", "canceled"):
        need((status != "rejected" or filled == 0) and filled < intent["requested_units"],
             "terminal status inconsistent with fills")
        state = "RESIDUAL_REVIEW"
    else:
        raise Hold("unknown execution status")
    return {"state": state, "filled_units": filled, "remaining_units": position, "fee_cents": fees, "new_risk": False}
